//! Local state and explicitly requested, authenticated first-party desktop updates.
mod policy;
mod storage;
#[cfg(test)]
mod tests;
mod transport;

use ed25519_dalek::VerifyingKey;
use policy::*;
use semver::Version;
use serde::{Deserialize, Serialize};
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use std::{path::PathBuf, sync::OnceLock};
use storage::{Journal, Receipt, Store};
use tauri::Manager;
use tokio::sync::watch;

#[derive(Default)]
pub struct UpdateManager {
    runtime: Mutex<Runtime>,
    mode_changes: tokio::sync::Mutex<()>,
    data_dir: OnceLock<PathBuf>,
}
#[derive(Default)]
struct Runtime {
    active: Option<Transfer>,
    generation: u64,
    permit: Option<u64>,
    local: Option<LocalState>,
    phase: Option<&'static str>,
    retry: Option<Instant>,
    failures: u8,
}
struct Transfer {
    cancel: watch::Sender<bool>,
    finished: watch::Receiver<bool>,
}
struct ActiveOperation<'a> {
    manager: &'a UpdateManager,
    finished: watch::Sender<bool>,
}
impl Drop for ActiveOperation<'_> {
    fn drop(&mut self) {
        let mut runtime = self
            .manager
            .runtime
            .lock()
            .unwrap_or_else(|p| p.into_inner());
        runtime.active = None;
        runtime.phase = None;
        self.finished.send_replace(true);
    }
}
struct LocalState {
    target: Target,
    root: VerifyingKey,
    journal: Journal,
    status: Snapshot,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
pub enum Action {
    SetMode,
    Status,
    Check,
    Install,
    Cancel,
}
#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct Snapshot {
    state: &'static str,
    blocked: bool,
    installed: String,
    version: Option<String>,
    channel: String,
    platform: String,
    architecture: String,
    package: String,
    reason: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    permit: Option<u64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    epoch: Option<String>,
}
fn now() -> Result<u64> {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .map_err(|_| "clockError")
}
fn root(channel: &str) -> Result<VerifyingKey> {
    #[derive(Deserialize)]
    struct Pins {
        stable: Option<String>,
        experimental: Option<String>,
    }
    let pins: Pins =
        serde_json::from_str(include_str!("updater/trust.json")).map_err(|_| "trustUnavailable")?;
    let item = match channel {
        "stable" => pins.stable,
        "experimental" => pins.experimental,
        _ => None,
    };
    key(&item.ok_or("trustUnavailable")?)
}
fn native_target(installed: Version) -> Target {
    let platform = std::env::consts::OS;
    let arch = match std::env::consts::ARCH {
        "x86_64" => "x64",
        "aarch64" => "arm64",
        s => s,
    };
    let nsis = cfg!(windows)
        && option_env!("DARS_UPDATE_PACKAGE") == Some("nsis")
        && matches!(
            tauri::utils::platform::bundle_type(),
            Some(tauri::utils::config::BundleType::Nsis)
        );
    // Distribution candidates never access a stable release feed.
    let channel = option_env!("DARS_RELEASE_CHANNEL").unwrap_or("experimental");
    Target {
        installed,
        platform: platform.into(),
        arch: arch.into(),
        package: if nsis { "nsis" } else { "external" }.into(),
        channel: channel.into(),
    }
}
fn snapshot(target: &Target, state: &'static str, reason: Option<&'static str>) -> Snapshot {
    Snapshot {
        state,
        reason,
        permit: None,
        epoch: None,
        blocked: false,
        installed: target.installed.to_string(),
        version: None,
        channel: target.channel.clone(),
        platform: target.platform.clone(),
        architecture: target.arch.clone(),
        package: target.package.clone(),
    }
}
fn describe(target: &Target, root: &VerifyingKey, journal: &Journal) -> Result<Snapshot> {
    let mut s = snapshot(target, "current", None);
    let mut epoch = None;
    if let Some(last) = &journal.latest {
        let v = last.verify(root, target)?;
        epoch = Some(v.release.epoch);
        if newer(&v.release.version, &target.installed) {
            s.version = Some(v.release.version.to_string());
            s.state = "available";
        }
    }
    if let Some(floor) = &journal.mandatory {
        let v = floor.verify(root, target)?;
        epoch = epoch.max(Some(v.release.epoch));
        if newer(&v.release.minimum, &target.installed) {
            s.blocked = true;
            s.version.get_or_insert(v.release.version.to_string());
            s.state = "blocked";
        }
    }
    if journal.installing && s.version.is_some() {
        s.state = "recovery";
        s.reason = Some("installNotConfirmed");
    }
    s.epoch = epoch.map(|n| n.to_string());
    Ok(s)
}
fn remember(
    store: &Store,
    journal: &mut Journal,
    target: &Target,
    root: &VerifyingKey,
    verified: &Verified,
    at: u64,
    cancel: &watch::Receiver<bool>,
) -> Result<()> {
    let receipt = Receipt {
        envelope: verified.envelope.clone(),
        accepted: at,
    };
    let old = journal
        .mandatory
        .as_ref()
        .map(|r| r.verify(root, target))
        .transpose()?;
    let recovered = old
        .as_ref()
        .is_some_and(|r| verified.release.epoch > r.release.epoch);
    let _verified_handle;
    if newer(&verified.release.minimum, &target.installed) {
        // Persist the restriction only after authenticated bytes exist on this machine.
        _verified_handle = store.locked_artifact(&verified.asset)?;
        if recovered
            || old
                .as_ref()
                .is_none_or(|r| !newer(&r.release.minimum, &verified.release.minimum))
        {
            journal.mandatory = Some(receipt.clone());
        }
    } else if recovered {
        // The offline root authorized a new key epoch and withdrew the obsolete restriction.
        journal.mandatory = None;
    }
    journal.latest = Some(receipt);
    // Keep revocation and the final atomic commit ordered, even if cancellation
    // arrived while a large package was being hashed.
    let revoked = cancel.borrow();
    if *revoked {
        return Err("cancelled");
    }
    store.save(journal)
}

impl Runtime {
    fn record(&mut self, ctx: &Context<'_>, journal: Journal, status: &Snapshot) {
        self.local = Some(LocalState {
            target: ctx.target.clone(),
            root: *ctx.root,
            journal,
            status: status.clone(),
        });
    }
    // Read the atomically replaced journal on every local poll. Reuse the authenticated
    // result only for exactly the same contents, target and pin.
    fn read_status(&mut self, ctx: &Context<'_>) -> Result<Snapshot> {
        let journal = ctx.store.read()?;
        let previous = self
            .local
            .as_ref()
            .filter(|old| old.target == *ctx.target && old.root == *ctx.root);
        if let Some(old) = previous
            && old.journal == journal
        {
            return Ok(old.status.clone());
        }
        let status = describe(ctx.target, ctx.root, &journal)?;
        if let Some(old) = previous {
            if let Some(receipt) = &old.journal.latest
                && old.journal.latest != journal.latest
            {
                let next = journal
                    .latest
                    .as_ref()
                    .ok_or("storageError")?
                    .verify(ctx.root, ctx.target)?;
                monotonic(&next, &receipt.verify(ctx.root, ctx.target)?)?;
            }
            if old.status.blocked && !status.blocked {
                // Only an authenticated recovery in a higher key epoch can withdraw the
                // existing floor for this installed version. A missing journal cannot.
                let next = journal
                    .latest
                    .as_ref()
                    .ok_or("storageError")?
                    .verify(ctx.root, ctx.target)?;
                let floor = old
                    .journal
                    .mandatory
                    .as_ref()
                    .ok_or("storageError")?
                    .verify(ctx.root, ctx.target)?;
                if next.release.epoch <= floor.release.epoch {
                    return Err("replay");
                }
            }
        }
        self.record(ctx, journal, &status);
        Ok(status)
    }
    fn local_status(&mut self, ctx: &Context<'_>) -> Snapshot {
        self.read_status(ctx).unwrap_or_else(|reason| {
            let mut status = self
                .local
                .as_ref()
                .filter(|old| old.target == *ctx.target && old.root == *ctx.root)
                .map(|old| old.status.clone())
                .unwrap_or_else(|| snapshot(ctx.target, "current", None));
            status.state = if status.blocked {
                "blocked"
            } else {
                "temporaryFailure"
            };
            status.reason = Some(reason);
            status
        })
    }
}

impl UpdateManager {
    // Every operation and revocation in this process must use the same application store.
    // Cache only successful resolution, so a startup error can still recover on retry.
    fn data_dir(&self, resolve: impl FnOnce() -> Result<PathBuf>) -> Result<&PathBuf> {
        if let Some(path) = self.data_dir.get() {
            return Ok(path);
        }
        match resolve() {
            Ok(path) => Ok(self.data_dir.get_or_init(|| path)),
            Err(error) => self.data_dir.get().ok_or(error),
        }
    }
    fn phase(&self, value: &'static str) {
        self.runtime.lock().unwrap_or_else(|p| p.into_inner()).phase = Some(value);
    }
    async fn run(
        &self,
        ctx: &Context<'_>,
        action: Action,
        at: u64,
        cancel: watch::Receiver<bool>,
        offline: bool,
    ) -> Result<Snapshot> {
        let (target, root, store) = (ctx.target, ctx.root, ctx.store);
        let _lock = store.lock()?;
        let mut journal = store.read()?;
        let old = describe(target, root, &journal)?;
        let mut keep = Vec::new();
        for receipt in [&journal.latest, &journal.mandatory].into_iter().flatten() {
            keep.push(receipt.verify(root, target)?.asset.sha256);
        }
        store.prune(&keep)?;
        if journal.installing && old.version.is_none() {
            journal.installing = false;
            store.save(&journal)?;
        }
        if matches!(action, Action::Install) {
            let receipt = journal.latest.as_ref().ok_or("notPublished")?;
            let release = authenticate(root, target, receipt.envelope.clone(), at)?;
            if !newer(&release.release.version, &target.installed) {
                return Err("downgrade");
            }
            if let Some(lock) = &journal.mandatory
                && newer(
                    &lock.verify(root, target)?.release.minimum,
                    &release.release.version,
                )
            {
                return Err("downgrade");
            }
            self.ensure_asset(ctx, &release, cancel.clone(), offline)
                .await?;
            authenticate(root, target, release.envelope.clone(), now()?)?;
            if *cancel.borrow() {
                return Err("cancelled");
            }
            self.phase("installing");
            let previously_installing = journal.installing;
            journal.installing = true;
            store.save(&journal)?;
            let outcome = launch_verified(store, &release.asset, &cancel);
            match outcome {
                Ok(mut child) => {
                    // Prevent another process from starting a second installer while this one runs.
                    // An interrupted application releases its OS lock; the signed journal survives.
                    std::thread::spawn(move || {
                        let _guard = _lock;
                        let _ = child.wait();
                    });
                    let mut s = describe(target, root, &journal)?;
                    s.state = "restarting";
                    s.reason = None;
                    return Ok(s);
                }
                Err("cancelled") => {
                    journal.installing = previously_installing;
                    store.save(&journal)?;
                    return Err("cancelled");
                }
                Err(e) => return Err(e),
            }
        }
        let (client, url) = ctx.request(&transport::endpoint(&target.channel)?)?;
        let mut metadata = Vec::new();
        transport::copy(
            &client,
            &url,
            &target.channel,
            true,
            MAX_METADATA as u64,
            &mut metadata,
            cancel.clone(),
        )
        .await?;
        self.phase("verifying");
        let envelope = serde_json::from_slice(&metadata).map_err(|_| "invalidMetadata")?;
        let verified = authenticate(root, target, envelope, at)?;
        if let Some(previous) = &journal.latest {
            monotonic(&verified, &previous.verify(root, target)?)?;
        }
        if newer(&target.installed, &verified.release.version) {
            return Err("downgrade");
        }
        if newer(&verified.release.minimum, &target.installed) {
            self.ensure_asset(ctx, &verified, cancel.clone(), offline)
                .await?;
        }
        let accepted = now()?;
        authenticate(root, target, verified.envelope.clone(), accepted)?;
        if *cancel.borrow() {
            return Err("cancelled");
        }
        remember(
            store,
            &mut journal,
            target,
            root,
            &verified,
            accepted,
            &cancel,
        )?;
        let mut s = describe(target, root, &journal)?;
        self.runtime
            .lock()
            .unwrap_or_else(|p| p.into_inner())
            .record(ctx, journal, &s);
        if s.blocked {
            s.state = "mandatory";
        }
        Ok(s)
    }
    async fn ensure_asset(
        &self,
        ctx: &Context<'_>,
        release: &Verified,
        cancel: watch::Receiver<bool>,
        offline: bool,
    ) -> Result<()> {
        if ctx.store.locked_artifact(&release.asset).is_ok() {
            return Ok(());
        }
        if offline {
            return Err("offline");
        }
        self.phase("downloading");
        let mut file = tempfile::Builder::new()
            .prefix(".dars-transfer-")
            .tempfile_in(&ctx.store.0)
            .map_err(|_| "storageError")?;
        let (client, url) = ctx.request(&release.asset.url)?;
        transport::copy(
            &client,
            &url,
            &ctx.target.channel,
            false,
            release.asset.size,
            &mut file,
            cancel.clone(),
        )
        .await
        .map_err(|err| {
            if err == "notPublished" {
                "artifactUnavailable"
            } else {
                err
            }
        })?;
        self.phase("verifying");
        ctx.store.commit_asset(file, &release.asset, &cancel)
    }
    async fn dispatch(
        &self,
        ctx: &Context<'_>,
        action: Action,
        offline: bool,
        permit: Option<u64>,
    ) -> Result<Snapshot> {
        if matches!(action, Action::SetMode | Action::Cancel) {
            // A later grant waits for an earlier revocation to finish draining its sockets.
            let _mode = if matches!(action, Action::SetMode) {
                Some(self.mode_changes.lock().await)
            } else {
                None
            };
            let draining = {
                let mut runtime = self.runtime.lock().unwrap_or_else(|p| p.into_inner());
                if matches!(action, Action::SetMode) {
                    if !offline {
                        if runtime.permit.is_none() {
                            runtime.generation =
                                runtime.generation.checked_add(1).ok_or("invalidPermit")?;
                            runtime.permit = Some(runtime.generation);
                        }
                        let mut s = runtime.local_status(ctx);
                        s.permit = runtime.permit;
                        return Ok(s);
                    }
                    runtime.permit = None;
                }
                runtime.active.as_ref().map(|active| {
                    active.cancel.send_replace(true);
                    active.finished.clone()
                })
            };
            if let Some(mut finished) = draining {
                // Acknowledge revocation only after the request, response, temporary file
                // and transaction guard have been dropped (or the installer already launched).
                let _ = finished.wait_for(|done| *done).await;
            }
            return Ok(self
                .runtime
                .lock()
                .unwrap_or_else(|p| p.into_inner())
                .local_status(ctx));
        }
        let (recv, finished) = {
            let mut runtime = self.runtime.lock().unwrap_or_else(|p| p.into_inner());
            let mut s = runtime.local_status(ctx);
            if s.reason.is_some() && s.state != "recovery" {
                return Ok(s);
            }
            if let Action::Status = action {
                if let Some(phase) = runtime.phase {
                    s.state = phase;
                } else if s.state == "recovery" && ctx.store.transaction_active() {
                    s.state = "installing";
                    s.reason = None;
                }
                return Ok(s);
            }
            if (!offline && (permit.is_none() || permit != runtime.permit))
                || (offline && (!matches!(action, Action::Install) || s.version.is_none()))
            {
                s.state = if s.blocked { "blocked" } else { "offline" };
                s.reason = Some("offline");
                return Ok(s);
            }
            if runtime.active.is_some() {
                s.reason = Some("busy");
                return Ok(s);
            }
            if matches!(action, Action::Check)
                && runtime.retry.is_some_and(|next| next > Instant::now())
            {
                s.reason = Some("backoff");
                s.state = if s.blocked {
                    "blocked"
                } else {
                    "temporaryFailure"
                };
                return Ok(s);
            }
            let (send, recv) = watch::channel(false);
            let (finished, done) = watch::channel(false);
            runtime.active = Some(Transfer {
                cancel: send,
                finished: done,
            });
            runtime.phase = Some("checking");
            (recv, finished)
        };
        let _active = ActiveOperation {
            manager: self,
            finished,
        };
        let result = match now() {
            Ok(at) => self.run(ctx, action, at, recv, offline).await,
            Err(e) => Err(e),
        };
        let mut runtime = self.runtime.lock().unwrap_or_else(|p| p.into_inner());
        // Refresh the verified floor before returning an error or acknowledging revocation.
        let mut s = runtime.local_status(ctx);
        match result {
            Ok(result) => {
                runtime.failures = 0;
                runtime.retry = None;
                Ok(
                    if s.reason.is_some() && s.state != "recovery" || s.blocked && !result.blocked {
                        s
                    } else {
                        result
                    },
                )
            }
            Err(e) => {
                if s.reason.is_some() && s.state != "recovery" {
                    return Ok(s);
                }
                s.reason = Some(e);
                s.state = if s.blocked {
                    "blocked"
                } else if e == "incompatibleTarget" {
                    "incompatible"
                } else if e == "notPublished" {
                    "current"
                } else if e == "offline" {
                    "offline"
                } else {
                    "temporaryFailure"
                };
                if matches!(
                    e,
                    "network" | "timeout" | "interrupted" | "notPublished" | "artifactUnavailable"
                ) {
                    runtime.failures = runtime.failures.saturating_add(1).min(7);
                    runtime.retry =
                        Some(Instant::now() + Duration::from_secs(5u64 << runtime.failures));
                }
                Ok(s)
            }
        }
    }
}
struct Context<'a> {
    target: &'a Target,
    root: &'a VerifyingKey,
    store: &'a Store,
    #[cfg(test)]
    local_fixture: Option<std::net::SocketAddr>,
}
impl Context<'_> {
    fn request(&self, official: &str) -> Result<(reqwest::Client, String)> {
        #[cfg(test)]
        if let Some(addr) = self.local_fixture {
            assert!(addr.ip().is_loopback());
            let path = official.strip_prefix(RELEASES).ok_or("invalidUrl")?;
            let client = transport::client_builder()
                .https_only(false)
                .no_proxy()
                .timeout(Duration::from_millis(1200))
                .build()
                .map_err(|_| "network")?;
            return Ok((client, format!("http://{addr}{path}")));
        }
        Ok((transport::client()?, official.to_owned()))
    }
}

fn launch_verified(
    store: &Store,
    asset: &Asset,
    cancel: &watch::Receiver<bool>,
) -> Result<std::process::Child> {
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        // Hold the staging directory and verified file against deletion/rename during CreateProcess.
        let _directory = std::fs::OpenOptions::new()
            .read(true)
            .share_mode(3)
            .custom_flags(0x02000000)
            .open(&store.0)
            .map_err(|_| "installFailed")?;
        let _locked = store.locked_artifact(asset)?;
        let mut command = std::process::Command::new(store.path(asset)?);
        #[cfg(all(test, feature = "nsis-review"))]
        tests::configure_review_installer(&mut command, asset)?;
        let revoked = cancel.borrow();
        if *revoked {
            return Err("cancelled");
        }
        command.spawn().map_err(|_| "installFailed")
    }
    #[cfg(not(windows))]
    {
        let _ = (store, asset, cancel);
        Err("incompatibleTarget")
    }
}

#[tauri::command]
pub async fn dars_update(
    app: tauri::AppHandle,
    manager: tauri::State<'_, UpdateManager>,
    action: Action,
    offline: bool,
    permit: Option<u64>,
) -> std::result::Result<Snapshot, &'static str> {
    let target = native_target(app.package_info().version.clone());
    if target.package != "nsis" {
        return Ok(snapshot(&target, "incompatible", Some("externalPackage")));
    }
    let root = match root(&target.channel) {
        Ok(pin) => pin,
        Err(e) => return Ok(snapshot(&target, "incompatible", Some(e))),
    };
    let Ok(data) = manager.data_dir(|| app.path().app_local_data_dir().map_err(|_| "storageError"))
    else {
        return Ok(snapshot(&target, "temporaryFailure", Some("storageError")));
    };
    let path = data
        .join("updates-v1")
        .join(&target.channel)
        .join(&target.arch);
    manager
        .dispatch(
            &Context {
                target: &target,
                root: &root,
                store: &Store(path),
                #[cfg(test)]
                local_fixture: None,
            },
            action,
            offline,
            permit,
        )
        .await
}
