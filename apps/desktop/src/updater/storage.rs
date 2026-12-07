use super::policy::*;
use ed25519_dalek::VerifyingKey;
use serde::{Deserialize, Serialize};
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use tempfile::NamedTempFile;

#[derive(Default, PartialEq, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
pub(super) struct Journal {
    pub latest: Option<Receipt>,
    pub mandatory: Option<Receipt>,
    pub installing: bool,
}
#[derive(Clone, PartialEq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Receipt {
    pub envelope: Envelope,
    pub accepted: u64,
}
impl Receipt {
    pub fn verify(&self, root: &VerifyingKey, target: &Target) -> Result<Verified> {
        authenticate(root, target, self.envelope.clone(), self.accepted)
    }
}
pub(super) struct Store(pub PathBuf);
fn unexpected_link(meta: &std::fs::Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        meta.file_attributes() & 0x400 != 0
    }
    #[cfg(not(windows))]
    {
        meta.file_type().is_symlink()
    }
}
fn regular(path: &Path) -> Result<()> {
    let m = fs::symlink_metadata(path).map_err(|_| "storageError")?;
    if !m.is_file() || unexpected_link(&m) {
        return Err("storageError");
    }
    Ok(())
}
impl Store {
    pub fn transaction_active(&self) -> bool {
        let path = self.0.join("transaction.lock");
        if regular(&path).is_err() {
            return false;
        }
        OpenOptions::new()
            .read(true)
            .write(true)
            .open(path)
            .is_ok_and(|f| matches!(f.try_lock(), Err(std::fs::TryLockError::WouldBlock)))
    }
    pub fn init(&self) -> Result<()> {
        fs::create_dir_all(&self.0).map_err(|_| "storageError")?;
        let m = fs::symlink_metadata(&self.0).map_err(|_| "storageError")?;
        if !m.is_dir() || unexpected_link(&m) {
            return Err("storageError");
        }
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(&self.0, fs::Permissions::from_mode(0o700))
                .map_err(|_| "storageError")?;
        }
        Ok(())
    }
    pub fn lock(&self) -> Result<File> {
        self.init()?;
        let path = self.0.join("transaction.lock");
        if fs::symlink_metadata(&path).is_ok() {
            regular(&path)?;
        }
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .open(path)
            .map_err(|_| "storageError")?;
        file.try_lock().map_err(|err| match err {
            std::fs::TryLockError::WouldBlock => "busy",
            std::fs::TryLockError::Error(_) => "storageError",
        })?;
        Ok(file)
    }
    pub fn read(&self) -> Result<Journal> {
        let path = self.0.join("state-v1.json");
        match fs::symlink_metadata(&path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(Journal::default()),
            Ok(m) if m.is_file() && !unexpected_link(&m) && m.len() <= 3 * MAX_METADATA as u64 => {
                let f = File::open(path).map_err(|_| "storageError")?;
                serde_json::from_reader(f.take(3 * MAX_METADATA as u64)).map_err(|_| "storageError")
            }
            _ => Err("storageError"),
        }
    }
    pub fn save(&self, journal: &Journal) -> Result<()> {
        self.init()?;
        let mut temp = NamedTempFile::new_in(&self.0).map_err(|_| "storageError")?;
        serde_json::to_writer(&mut temp, journal).map_err(|_| "storageError")?;
        temp.flush()
            .and_then(|_| temp.as_file().sync_all())
            .map_err(|_| "storageError")?;
        temp.persist(self.0.join("state-v1.json"))
            .map_err(|_| "storageError")?;
        #[cfg(unix)]
        File::open(&self.0)
            .and_then(|f| f.sync_all())
            .map_err(|_| "storageError")?;
        Ok(())
    }
    pub fn path(&self, asset: &Asset) -> Result<PathBuf> {
        hex_bytes::<32>(&asset.sha256)?;
        Ok(self.0.join(format!("package-{}.exe", asset.sha256)))
    }
    pub fn locked_artifact(&self, asset: &Asset) -> Result<File> {
        let path = self.path(asset)?;
        regular(&path)?;
        let mut options = OpenOptions::new();
        options.read(true);
        #[cfg(windows)]
        {
            use std::os::windows::fs::OpenOptionsExt;
            options.share_mode(1);
        }
        let mut f = options.open(&path).map_err(|_| "fileError")?;
        verify_file(&mut f, asset)?;
        f.seek(SeekFrom::Start(0)).map_err(|_| "fileError")?;
        Ok(f)
    }
    pub fn commit_asset(
        &self,
        mut file: NamedTempFile,
        asset: &Asset,
        cancel: &tokio::sync::watch::Receiver<bool>,
    ) -> Result<()> {
        file.flush()
            .and_then(|_| file.as_file().sync_all())
            .map_err(|_| "storageError")?;
        file.as_file_mut()
            .seek(SeekFrom::Start(0))
            .map_err(|_| "fileError")?;
        verify_file(file.as_file_mut(), asset)?;
        let revoked = cancel.borrow();
        if *revoked {
            return Err("cancelled");
        }
        file.persist(self.path(asset)?)
            .map_err(|_| "storageError")?;
        Ok(())
    }
    pub fn prune(&self, keep: &[String]) -> Result<()> {
        for e in fs::read_dir(&self.0).map_err(|_| "storageError")? {
            let e = e.map_err(|_| "storageError")?;
            let name = e.file_name();
            let Some(name) = name.to_str() else { continue };
            // Only our own strict content-addressed files and interrupted private transfer files.
            let stale_asset = name
                .strip_prefix("package-")
                .and_then(|n| n.strip_suffix(".exe"))
                .is_some_and(|hash| {
                    hex_bytes::<32>(hash).is_ok() && !keep.iter().any(|k| k == hash)
                });
            let partial = name.starts_with(".dars-transfer-");
            if (stale_asset || partial) && regular(&e.path()).is_ok() {
                let _ = fs::remove_file(e.path());
            }
        }
        Ok(())
    }
}
