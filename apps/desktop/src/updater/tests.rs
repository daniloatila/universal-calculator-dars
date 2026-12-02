use super::*;
use ed25519_dalek::{Signer, SigningKey};
use sha2::{Digest, Sha256};
use std::io::{BufRead, BufReader, Write};
use std::net::{SocketAddr, TcpListener};
use std::sync::{
    Arc,
    atomic::{AtomicBool, Ordering},
};
use std::thread;
use tempfile::TempDir;

fn signing_key() -> SigningKey {
    let mut seed = [0; 32];
    getrandom::fill(&mut seed).unwrap();
    let key = SigningKey::from_bytes(&seed);
    zeroize::Zeroize::zeroize(&mut seed);
    key
}
fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}
fn sign(domain: &str, payload: &str, key: &SigningKey) -> String {
    hex(&key.sign(&message(domain, payload)).to_bytes())
}
fn signed<T: Serialize>(domain: &str, value: &T, key: &SigningKey) -> Signed {
    let payload = serde_json::to_string(value).unwrap();
    let signature = sign(domain, &payload, key);
    Signed { payload, signature }
}
struct Feed {
    root: SigningKey,
    leaf: SigningKey,
    target: Target,
    now: u64,
}
impl Feed {
    fn new() -> Self {
        Self {
            root: signing_key(),
            leaf: signing_key(),
            now: now().unwrap(),
            target: Target {
                platform: "windows".into(),
                arch: "x64".into(),
                package: "nsis".into(),
                channel: "stable".into(),
                installed: Version::new(0, 8, 99),
            },
        }
    }
    fn envelope(&self, bytes: &[u8], edit: impl FnOnce(&mut Release)) -> Envelope {
        let public = self.leaf.verifying_key().to_bytes();
        let key_id = format!("{:x}", Sha256::digest(public));
        let mut release = Release {
            schema: 1,
            product: PRODUCT.into(),
            channel: self.target.channel.clone(),
            epoch: 1,
            key_id: key_id.clone(),
            sequence: 4,
            issued: self.now - 60,
            expires: self.now + 86400,
            version: Version::new(0, 9, 0),
            minimum: Version::new(0, 9, 0),
            complete: true,
            assets: vec![Asset {
                platform: "windows".into(),
                arch: "x64".into(),
                package: "nsis".into(),
                url: format!("{RELEASES}/download/v0.9.0/dars-0.9.0-windows-x64-setup.exe"),
                size: bytes.len() as u64,
                sha256: format!("{:x}", Sha256::digest(bytes)),
                signature: String::new(),
            }],
        };
        edit(&mut release);
        let signatures: Vec<_> = release
            .assets
            .iter()
            .map(|a| sign("artifact", &a.descriptor(&release), &self.leaf))
            .collect();
        for (asset, sig) in release.assets.iter_mut().zip(signatures) {
            asset.signature = sig;
        }
        let delegation = Delegation {
            schema: 1,
            product: PRODUCT.into(),
            channel: self.target.channel.clone(),
            epoch: release.epoch,
            key: hex(&public),
            key_id,
            issued: self.now - 10_000,
            expires: self.now + 180 * 86400,
        };
        Envelope {
            delegation: signed("delegation", &delegation, &self.root),
            release: signed("release", &release, &self.leaf),
        }
    }
    fn verify(&self, e: Envelope) -> Result<Verified> {
        authenticate(&self.root.verifying_key(), &self.target, e, self.now)
    }
}
const SAMPLE: &[u8] = b"an inert signed review fixture";
fn write_asset(store: &Store, asset: &Asset, bytes: &[u8]) -> Result<()> {
    store.init()?;
    let mut file = tempfile::NamedTempFile::new_in(&store.0).unwrap();
    file.write_all(bytes).unwrap();
    store.commit_asset(file, asset)
}

#[test]
fn distinct_signatures_and_target_identity() {
    let feed = Feed::new();
    let good = feed.envelope(SAMPLE, |_| {});
    assert!(feed.verify(good.clone()).is_ok());
    let mut altered = good.clone();
    altered.release.payload.push(' ');
    assert_eq!(feed.verify(altered).err(), Some("invalidSignature"));
    let mut untrusted = good.clone();
    untrusted.delegation.signature =
        sign("delegation", &untrusted.delegation.payload, &signing_key());
    assert_eq!(feed.verify(untrusted).err(), Some("invalidSignature"));
    let mut bad_asset = good.clone();
    let mut r: Release = serde_json::from_str(&good.release.payload).unwrap();
    r.assets[0].signature = hex(&[0; 64]);
    bad_asset.release = signed("release", &r, &feed.leaf);
    assert_eq!(feed.verify(bad_asset).err(), Some("invalidSignature"));
    for invalid in [
        feed.envelope(SAMPLE, |r| r.complete = false),
        feed.envelope(SAMPLE, |r| r.assets[0].arch = "sparc".into()),
        feed.envelope(SAMPLE, |r| r.assets[0].package = "msi".into()),
        feed.envelope(SAMPLE, |r| r.assets[0].size = MAX_ARTIFACT + 1),
        feed.envelope(SAMPLE, |r| r.assets[0].url.push_str("?key=xyz")),
        feed.envelope(SAMPLE, |r| r.channel = "experimental".into()),
        feed.envelope(SAMPLE, |r| r.expires = feed.now - 1),
        feed.envelope(SAMPLE, |r| {
            r.version = Version::parse("0.9.0-rc.2").unwrap()
        }),
        feed.envelope(SAMPLE, |r| r.assets.push(r.assets[0].clone())),
    ] {
        assert!(feed.verify(invalid).is_err());
    }
    let arch = Target {
        arch: "arm64".into(),
        ..feed.target.clone()
    };
    assert_eq!(
        authenticate(&feed.root.verifying_key(), &arch, good, feed.now).err(),
        Some("incompatibleTarget")
    );
    assert!(root("stable").is_err() && root("experimental").is_err());
}
#[test]
fn replay_downgrade_rotation_and_revocation() {
    let mut f = Feed::new();
    let a = f.verify(f.envelope(SAMPLE, |_| {})).unwrap();
    let lower = f.verify(f.envelope(SAMPLE, |r| r.sequence = 3)).unwrap();
    let equiv = f.verify(f.envelope(SAMPLE, |r| r.expires -= 1)).unwrap();
    assert!(monotonic(&a, &a).is_ok());
    assert_eq!(monotonic(&lower, &a), Err("replay"));
    assert_eq!(monotonic(&equiv, &a), Err("replay"));
    f.leaf = signing_key();
    let confusing = f.verify(f.envelope(SAMPLE, |_| {})).unwrap();
    assert_eq!(monotonic(&confusing, &a), Err("replay"));
    let rotated = f
        .verify(f.envelope(SAMPLE, |r| {
            r.epoch = 2;
            r.sequence = 1;
        }))
        .unwrap();
    assert!(monotonic(&rotated, &a).is_ok());
    assert_eq!(monotonic(&a, &rotated), Err("replay"));
    assert!(newer(
        &Version::parse("1.10.0").unwrap(),
        &Version::parse("1.9.99").unwrap()
    ));
}
#[test]
fn size_hash_atomic_persistence_and_process_lock() {
    let f = Feed::new();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("DARS 演算"));
    let verified = f.verify(f.envelope(SAMPLE, |_| {})).unwrap();
    let mut journal = Journal::default();
    assert!(
        remember(
            &store,
            &mut journal,
            &f.target,
            &f.root.verifying_key(),
            &verified,
            f.now
        )
        .is_err()
    );
    assert_eq!(
        write_asset(&store, &verified.asset, b"truncated"),
        Err("sizeMismatch")
    );
    assert_eq!(
        write_asset(&store, &verified.asset, &vec![0; SAMPLE.len()]),
        Err("hashMismatch")
    );
    let lock = store.lock().unwrap();
    assert_eq!(store.lock().err(), Some("busy"));
    write_asset(&store, &verified.asset, SAMPLE).unwrap();
    remember(
        &store,
        &mut journal,
        &f.target,
        &f.root.verifying_key(),
        &verified,
        f.now,
    )
    .unwrap();
    drop(lock);
    assert!(
        describe(&f.target, &f.root.verifying_key(), &store.read().unwrap())
            .unwrap()
            .blocked
    );
    let updated = Target {
        installed: Version::new(0, 9, 0),
        ..f.target.clone()
    };
    assert!(
        !describe(&updated, &f.root.verifying_key(), &store.read().unwrap())
            .unwrap()
            .blocked
    );
    let corrupt = store.0.join(".dars-transfer-interrupted");
    std::fs::write(&corrupt, b"half").unwrap();
    let doc = store.0.join("example.mathbook");
    std::fs::write(&doc, SAMPLE).unwrap();
    store
        .prune(std::slice::from_ref(&verified.asset.sha256))
        .unwrap();
    assert!(!corrupt.exists());
    assert_eq!(std::fs::read(doc).unwrap(), SAMPLE);
    assert!(store.locked_artifact(&verified.asset).is_ok());
    let future = f.now + 86401;
    assert!(
        authenticate(
            &f.root.verifying_key(),
            &f.target,
            verified.envelope.clone(),
            future
        )
        .is_err()
    );
    assert!(
        describe(&f.target, &f.root.verifying_key(), &store.read().unwrap())
            .unwrap()
            .blocked
    );
}

#[derive(Clone)]
enum Reply {
    Bytes(Vec<u8>),
    Truncated(Vec<u8>),
    Missing,
    Stall,
}
struct Fixture {
    addr: SocketAddr,
    stop: Arc<AtomicBool>,
    requests: Arc<Mutex<Vec<String>>>,
    worker: Option<thread::JoinHandle<()>>,
}
impl Fixture {
    fn new(metadata: Reply, asset: Reply) -> Self {
        let l = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let addr = l.local_addr().unwrap();
        l.set_nonblocking(true).unwrap();
        let stop = Arc::new(AtomicBool::new(false));
        let requests = Arc::new(Mutex::new(Vec::new()));
        let halt = stop.clone();
        let req = Arc::clone(&requests);
        let worker = thread::spawn(move || {
            while !halt.load(Ordering::Relaxed) {
                let Ok((mut s, _)) = l.accept() else {
                    thread::sleep(Duration::from_millis(5));
                    continue;
                };
                s.set_nonblocking(false).unwrap();
                s.set_read_timeout(Some(Duration::from_secs(1))).unwrap();
                let mut reader = BufReader::new(&s);
                let mut request = String::new();
                if reader.read_line(&mut request).is_err() {
                    continue;
                }
                let reply = if request.contains("update-v1.json") {
                    &metadata
                } else {
                    &asset
                };
                let mut headers = String::new();
                loop {
                    let mut line = String::new();
                    if reader.read_line(&mut line).unwrap_or(0) == 0 || line == "\r\n" {
                        break;
                    }
                    headers.push_str(&line);
                }
                req.lock().unwrap().push(format!("{request}{headers}"));
                match reply {
                    Reply::Missing => {
                        let _=s.write_all(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
                    }
                    Reply::Bytes(b) | Reply::Truncated(b) => {
                        let _ = write!(
                            s,
                            "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                            b.len()
                        );
                        let end = if matches!(reply, Reply::Truncated(_)) {
                            b.len() / 2
                        } else {
                            b.len()
                        };
                        let _ = s.write_all(&b[..end]);
                    }
                    Reply::Stall => {
                        for _ in 0..180 {
                            if halt.load(Ordering::Relaxed) {
                                break;
                            }
                            thread::sleep(Duration::from_millis(15));
                        }
                    }
                }
            }
        });
        Self {
            addr,
            stop,
            requests,
            worker: Some(worker),
        }
    }
}
impl Drop for Fixture {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Relaxed);
        self.worker.take().unwrap().join().unwrap();
    }
}
fn wire(e: &Envelope) -> Reply {
    Reply::Bytes(serde_json::to_vec(e).unwrap())
}

#[tokio::test]
async fn signed_check_restart_offline_and_version_confirmation() {
    let f = Feed::new();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("state"));
    let root = f.root.verifying_key();
    let fixture = Fixture::new(
        wire(&f.envelope(SAMPLE, |_| {})),
        Reply::Bytes(SAMPLE.to_vec()),
    );
    let ctx = Context {
        root: &root,
        target: &f.target,
        store: &store,
        local_fixture: Some(fixture.addr),
    };
    let m = UpdateManager::default();
    assert_eq!(
        m.handle(&ctx, Action::Check, true).await.unwrap().state,
        "offline"
    );
    assert!(fixture.requests.lock().unwrap().is_empty());
    let confirmed = m.handle(&ctx, Action::Check, false).await.unwrap();
    assert!(confirmed.blocked);
    assert_eq!(confirmed.state, "mandatory");
    let fresh = UpdateManager::default();
    assert!(
        fresh
            .handle(&ctx, Action::Status, false)
            .await
            .unwrap()
            .blocked
    );
    assert!(
        fresh
            .handle(&ctx, Action::Check, true)
            .await
            .unwrap()
            .blocked
    );
    let requests = fixture.requests.lock().unwrap().clone();
    assert_eq!(requests.len(), 2);
    for req in &requests {
        assert!(req.starts_with("GET "));
        assert!(!req.to_lowercase().contains("authorization:"));
        assert!(!req.to_lowercase().contains("cookie:"));
    }
    let mut journal = store.read().unwrap();
    journal.installing = true;
    store.save(&journal).unwrap();
    assert_eq!(
        fresh
            .handle(&ctx, Action::Status, false)
            .await
            .unwrap()
            .state,
        "recovery"
    );
    let current = Target {
        installed: Version::new(0, 9, 0),
        ..f.target.clone()
    };
    let restart = Context {
        target: &current,
        ..ctx
    };
    let status = fresh.handle(&restart, Action::Status, false).await.unwrap();
    assert_eq!(status.state, "current");
    assert!(!status.blocked);
}
#[tokio::test]
async fn unsuccessful_transfers_never_create_a_block() {
    let f = Feed::new();
    let root = f.root.verifying_key();
    let signed = f.envelope(SAMPLE, |_| {});
    for (metadata, asset, reason) in [
        (Reply::Missing, Reply::Missing, "notPublished"),
        (wire(&signed), Reply::Missing, "notPublished"),
        (
            wire(&signed),
            Reply::Truncated(SAMPLE.to_vec()),
            "interrupted",
        ),
        (
            wire(&signed),
            Reply::Bytes(vec![0; SAMPLE.len()]),
            "hashMismatch",
        ),
        (wire(&signed), Reply::Bytes(vec![0]), "sizeMismatch"),
        (
            Reply::Bytes(b"bad".to_vec()),
            Reply::Missing,
            "invalidMetadata",
        ),
        (Reply::Stall, Reply::Missing, "timeout"),
    ] {
        let dir = TempDir::new().unwrap();
        let store = Store(dir.path().join("state"));
        let fixture = Fixture::new(metadata, asset);
        let ctx = Context {
            root: &root,
            target: &f.target,
            store: &store,
            local_fixture: Some(fixture.addr),
        };
        let m = UpdateManager::default();
        let state = m.handle(&ctx, Action::Check, false).await.unwrap();
        assert!(!state.blocked);
        assert_eq!(state.reason, Some(reason));
        assert!(!store.0.join("state-v1.json").exists());
        if matches!(reason, "timeout" | "notPublished" | "interrupted") {
            assert_eq!(
                m.handle(&ctx, Action::Check, false).await.unwrap().reason,
                Some("backoff")
            );
        }
    }
}
#[tokio::test]
async fn concurrent_cancel_and_refused_connection() {
    let f = Feed::new();
    let root = f.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("state"));
    let fixture = Fixture::new(Reply::Stall, Reply::Missing);
    let addr = fixture.addr;
    let ctx = Context {
        root: &root,
        target: &f.target,
        store: &store,
        local_fixture: Some(addr),
    };
    let m = UpdateManager::default();
    let (waiting, ()) = tokio::join!(m.handle(&ctx, Action::Check, false), async {
        tokio::time::sleep(Duration::from_millis(75)).await;
        assert_eq!(
            m.handle(&ctx, Action::Check, false).await.unwrap().reason,
            Some("busy")
        );
        m.handle(&ctx, Action::Cancel, false).await.unwrap();
    });
    assert_eq!(waiting.unwrap().reason, Some("cancelled"));
    drop(fixture);
    let result = m.handle(&ctx, Action::Check, false).await.unwrap();
    assert!(!result.blocked);
    assert!(matches!(result.reason, Some("network" | "timeout")));
}

#[cfg(all(windows, feature = "nsis-review"))]
fn review_root() -> std::path::PathBuf {
    std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../artifacts/objective-07")
        .canonicalize()
        .unwrap()
}
#[cfg(all(windows, feature = "nsis-review"))]
fn review_session() -> std::path::PathBuf {
    let root = review_root()
        .join("updater-rehearsal")
        .canonicalize()
        .unwrap();
    let stage = std::path::PathBuf::from(
        std::env::var_os("DARS_NSIS_REVIEW_STAGE").expect("Run updater-review-windows.py"),
    );
    let path = stage.canonicalize().unwrap();
    assert_eq!(path.parent(), Some(root.as_path()));
    assert!(
        path.file_name()
            .unwrap()
            .to_str()
            .unwrap()
            .starts_with("run-")
    );
    path
}
#[cfg(all(windows, feature = "nsis-review"))]
pub(super) fn configure_review_installer(
    command: &mut std::process::Command,
    asset: &Asset,
) -> Result<()> {
    use std::os::windows::process::CommandExt;
    let stage = review_session();
    let install = stage.join("DARS revisão 演算");
    if !install.join("uninstall.exe").is_file() {
        return Err("installFailed");
    }
    let input =
        std::fs::read(review_root().join("nsis-upgrade-pair/dars-upgrade-review-0.9.0-setup.exe"))
            .map_err(|_| "storageError")?;
    if format!("{:x}", Sha256::digest(input)) != asset.sha256 {
        return Err("hashMismatch");
    }
    let display = install.to_str().ok_or("storageError")?;
    let display = display.strip_prefix(r"\\?\").unwrap_or(display);
    if display.contains(['"', '\r', '\n']) {
        return Err("storageError");
    }
    // NSIS requires /D to be the last raw argument even when the directory has spaces.
    command.raw_arg(format!("/S /D={display}"));
    Ok(())
}
#[cfg(all(windows, feature = "nsis-review"))]
#[tokio::test]
async fn physical_nsis_signed_upgrade() {
    let dir = review_session();
    let input =
        std::fs::read(review_root().join("nsis-upgrade-pair/dars-upgrade-review-0.9.0-setup.exe"))
            .unwrap();
    let f = Feed::new();
    let root = f.root.verifying_key();
    let store = Store(dir.join("authenticated-state"));
    let fixture = Fixture::new(wire(&f.envelope(&input, |_| {})), Reply::Bytes(input));
    let ctx = Context {
        root: &root,
        target: &f.target,
        store: &store,
        local_fixture: Some(fixture.addr),
    };
    let manager = UpdateManager::default();
    let result = manager.handle(&ctx, Action::Check, false).await.unwrap();
    assert_eq!((result.state, result.blocked), ("mandatory", true));
    let restart = UpdateManager::default();
    let locked = restart.handle(&ctx, Action::Check, true).await.unwrap();
    assert!(locked.blocked);
    // Recreate the on-disk boundary after a process stops between journal commit and launch.
    let mut journal = store.read().unwrap();
    journal.installing = true;
    store.save(&journal).unwrap();
    let prepared = journal
        .latest
        .as_ref()
        .unwrap()
        .verify(&root, &f.target)
        .unwrap();
    std::fs::write(
        store.path(&prepared.asset).unwrap(),
        b"interrupted test staging file",
    )
    .unwrap();
    let resumed = UpdateManager::default();
    let recovery = resumed.handle(&ctx, Action::Status, true).await.unwrap();
    assert_eq!(recovery.state, "recovery");
    assert!(recovery.blocked);
    assert_eq!(
        resumed
            .handle(&ctx, Action::Install, true)
            .await
            .unwrap()
            .state,
        "blocked"
    );
    assert_eq!(
        resumed
            .handle(&ctx, Action::Check, false)
            .await
            .unwrap()
            .state,
        "mandatory"
    );
    let sent = fixture.requests.lock().unwrap().len();
    let actual = restart.handle(&ctx, Action::Install, true).await.unwrap();
    assert_eq!(actual.state, "restarting", "{:?}", actual.reason);
    assert_eq!(fixture.requests.lock().unwrap().len(), sent);
    assert!(store.read().unwrap().installing);
    std::fs::write(dir.join("verified-install.json"),serde_json::to_vec_pretty(&serde_json::json!({
        "authenticated_manifest":true,"authenticated_installer":true,"authenticated_mandatory":result.blocked,
        "persisted_offline_lock":locked.blocked,"offline_install":true,"installer_spawn":actual.state,
        "local_only_http_gets":sent,"recovered_interrupted_staging":true,"production_pin_used":false,"installed_before":f.target.installed,
        "target":actual.version
    })).unwrap()).unwrap();
}
