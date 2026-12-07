use super::*;
use std::fs;
use std::path::Path;

#[tokio::test]
async fn consent_and_revocation_keep_a_single_store_after_resolution() {
    let manager = UpdateManager::default();
    assert_eq!(
        manager.data_dir(|| Err("storageError")).unwrap_err(),
        "storageError"
    );
    let dir = TempDir::new().unwrap();
    assert_eq!(
        manager.data_dir(|| Ok(dir.path().to_owned())).unwrap(),
        dir.path()
    );
    assert_eq!(
        manager
            .data_dir(|| panic!("must not re-resolve during a mode change"))
            .unwrap(),
        dir.path()
    );
    let store = Store(dir.path().join("updater"));
    let feed = Feed::new();
    let pin = feed.root.verifying_key();
    let started = Arc::new(AtomicBool::default());
    let closed = Arc::new(AtomicBool::default());
    let site = Fixture::new(
        Reply::ObserveDisconnect {
            partial_length: None,
            started: started.clone(),
            closed: closed.clone(),
        },
        Reply::Missing,
    );
    let ctx = Context {
        target: &feed.target,
        root: &pin,
        store: &store,
        local_fixture: Some(site.addr),
    };
    let old = grant(&manager, &ctx).await;
    let (check, ()) = tokio::join!(
        manager.dispatch(&ctx, Action::Check, false, Some(old)),
        async {
            wait_for(|| started.load(Ordering::Acquire)).await;
            fs::write(store.0.join("state-v1.json"), b"{").unwrap();
            let status = manager
                .dispatch(&ctx, Action::SetMode, true, None)
                .await
                .unwrap();
            assert_eq!(
                (status.state, status.reason, status.blocked),
                ("temporaryFailure", Some("storageError"), false)
            );
            wait_for(|| closed.load(Ordering::Acquire)).await;
        }
    );
    assert!(!check.unwrap().blocked && !store.transaction_active());
    fs::write(store.0.join("state-v1.json"), b"{}").unwrap();
    assert_eq!(
        manager
            .dispatch(&ctx, Action::Check, false, Some(old))
            .await
            .unwrap()
            .state,
        "offline"
    );
    assert_eq!(site.requests.lock().unwrap().len(), 1);
}

async fn wait_for(mut condition: impl FnMut() -> bool) {
    tokio::time::timeout(Duration::from_secs(12), async {
        while !condition() {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .expect("timed out waiting for the review fixture");
}

async fn grant(manager: &UpdateManager, ctx: &Context<'_>) -> u64 {
    manager
        .dispatch(ctx, Action::SetMode, false, None)
        .await
        .unwrap()
        .permit
        .unwrap()
}

#[tokio::test]
async fn revoke_closes_metadata_and_partial_download_sockets() {
    for partial in [false, true] {
        let f = Feed::new();
        let pin = f.root.verifying_key();
        let dir = TempDir::new().unwrap();
        let store = Store(dir.path().join("updater"));
        let started = Arc::new(AtomicBool::default());
        let closed = Arc::new(AtomicBool::default());
        let paused = Reply::ObserveDisconnect {
            partial_length: partial.then_some(SAMPLE.len()),
            started: started.clone(),
            closed: closed.clone(),
        };
        let fixture = if partial {
            Fixture::new(wire(&f.envelope(SAMPLE, |_| {})), paused)
        } else {
            Fixture::new(paused, Reply::Missing)
        };
        let ctx = Context {
            target: &f.target,
            root: &pin,
            store: &store,
            local_fixture: Some(fixture.addr),
        };
        let manager = UpdateManager::default();
        assert_eq!(
            manager
                .dispatch(&ctx, Action::Status, true, None)
                .await
                .unwrap()
                .state,
            "current"
        );
        assert_eq!(
            manager
                .dispatch(&ctx, Action::Check, false, None)
                .await
                .unwrap()
                .state,
            "offline"
        );
        assert!(fixture.requests.lock().unwrap().is_empty());
        let old = grant(&manager, &ctx).await;
        let (check, ()) = tokio::join!(
            manager.dispatch(&ctx, Action::Check, false, Some(old)),
            async {
                wait_for(|| started.load(Ordering::Acquire)).await;
                if partial {
                    assert!(fs::read_dir(&store.0).unwrap().flatten().any(|entry| {
                        entry
                            .file_name()
                            .to_string_lossy()
                            .starts_with(".dars-transfer-")
                    }));
                }
                assert_eq!(
                    manager
                        .dispatch(&ctx, Action::Check, false, Some(old))
                        .await
                        .unwrap()
                        .reason,
                    Some("busy")
                );
                let revoked = manager
                    .dispatch(&ctx, Action::SetMode, true, None)
                    .await
                    .unwrap();
                assert!(!revoked.blocked && revoked.permit.is_none());
                assert!(!store.transaction_active());
                assert!(!fs::read_dir(&store.0).unwrap().flatten().any(|entry| {
                    entry
                        .file_name()
                        .to_string_lossy()
                        .starts_with(".dars-transfer-")
                }));
                wait_for(|| closed.load(Ordering::Acquire)).await;
            }
        );
        assert_eq!(check.unwrap().reason, Some("cancelled"));
        for action in [Action::Check, Action::Install] {
            assert_eq!(
                manager
                    .dispatch(&ctx, action, false, Some(old))
                    .await
                    .unwrap()
                    .state,
                "offline"
            );
        }
        assert_ne!(grant(&manager, &ctx).await, old);
        assert_eq!(
            manager
                .dispatch(&ctx, Action::Check, false, Some(old))
                .await
                .unwrap()
                .state,
            "offline"
        );
        assert_eq!(
            fixture.requests.lock().unwrap().len(),
            if partial { 2 } else { 1 }
        );
        assert!(!store.0.join("state-v1.json").exists());
    }
}

#[tokio::test]
async fn storage_failure_preserves_only_a_previously_verified_floor() {
    let f = Feed::new();
    let pin = f.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("updater"));
    let site = Fixture::new(
        wire(&f.envelope(SAMPLE, |_| {})),
        Reply::Bytes(SAMPLE.to_vec()),
    );
    let ctx = Context {
        target: &f.target,
        root: &pin,
        store: &store,
        local_fixture: Some(site.addr),
    };
    let manager = UpdateManager::default();
    assert!(
        manager
            .handle(&ctx, Action::Check, false)
            .await
            .unwrap()
            .blocked
    );
    let path = store.0.join("state-v1.json");
    let intact = fs::read(&path).unwrap();
    for invalid in [b"{".as_slice(), b"{}"] {
        fs::write(&path, invalid).unwrap();
        let s = manager
            .dispatch(&ctx, Action::Status, true, None)
            .await
            .unwrap();
        assert_eq!(
            (s.state, s.reason, s.blocked),
            ("blocked", Some("storageError"), true)
        );
        assert!(
            manager
                .dispatch(&ctx, Action::SetMode, true, None)
                .await
                .unwrap()
                .blocked
        );
    }
    fs::write(&path, b"{").unwrap();
    let unseen = UpdateManager::default()
        .dispatch(&ctx, Action::Status, true, None)
        .await
        .unwrap();
    assert_eq!(
        (unseen.state, unseen.reason, unseen.blocked),
        ("temporaryFailure", Some("storageError"), false)
    );
    fs::write(&path, intact).unwrap();
    assert!(
        manager
            .dispatch(&ctx, Action::Status, true, None)
            .await
            .unwrap()
            .blocked
    );
    assert_eq!(site.requests.lock().unwrap().len(), 2);
}

const CHILD: &str = "DARS_UPDATER_TEST_OBSERVER_DIR";
const PIN: &str = "DARS_UPDATER_TEST_OBSERVER_PIN";
const ADDRESS: &str = "DARS_UPDATER_TEST_OBSERVER_ADDRESS";

#[tokio::test]
async fn altered_manifest_and_unavailable_asset_have_distinct_results() {
    let f = Feed::new();
    let pin = f.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("updater"));
    let signed = f.envelope(SAMPLE, |_| {});
    let mut altered = signed.clone();
    altered.release.payload.push(' ');
    let invalid = Fixture::new(wire(&altered), Reply::Bytes(SAMPLE.to_vec()));
    let ctx = Context {
        target: &f.target,
        root: &pin,
        store: &store,
        local_fixture: Some(invalid.addr),
    };
    let manager = UpdateManager::default();
    let bad = manager.handle(&ctx, Action::Check, false).await.unwrap();
    assert_eq!(
        (bad.state, bad.reason, bad.blocked),
        ("temporaryFailure", Some("invalidSignature"), false)
    );
    assert_eq!(invalid.requests.lock().unwrap().len(), 1);
    let unavailable = Fixture::new(wire(&signed), Reply::Missing);
    let ctx = Context {
        local_fixture: Some(unavailable.addr),
        ..ctx
    };
    let absent = manager.handle(&ctx, Action::Check, false).await.unwrap();
    assert_eq!(
        (absent.state, absent.reason, absent.blocked),
        ("temporaryFailure", Some("artifactUnavailable"), false)
    );
    assert_eq!(
        manager
            .handle(&ctx, Action::Check, false)
            .await
            .unwrap()
            .reason,
        Some("backoff")
    );
    assert_eq!(unavailable.requests.lock().unwrap().len(), 2);
    assert!(!store.0.join("state-v1.json").exists());
}

#[tokio::test]
async fn abandoned_request_releases_runtime_and_transaction() {
    let f = Feed::new();
    let pin = f.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("updater"));
    let started = Arc::new(AtomicBool::default());
    let closed = Arc::new(AtomicBool::default());
    let site = Fixture::new(
        Reply::ObserveDisconnect {
            partial_length: None,
            started: started.clone(),
            closed: closed.clone(),
        },
        Reply::Missing,
    );
    let ctx = Context {
        target: &f.target,
        root: &pin,
        store: &store,
        local_fixture: Some(site.addr),
    };
    let manager = UpdateManager::default();
    let permit = grant(&manager, &ctx).await;
    let mut request = Box::pin(manager.dispatch(&ctx, Action::Check, false, Some(permit)));
    tokio::select! {
        _ = &mut request => panic!("the pending fixture returned early"),
        _ = wait_for(|| started.load(Ordering::Acquire)) => {}
    }
    drop(request);
    wait_for(|| closed.load(Ordering::Acquire)).await;
    assert!(!store.transaction_active());
    let s = manager
        .dispatch(&ctx, Action::Status, true, None)
        .await
        .unwrap();
    assert_eq!((s.state, s.reason, s.blocked), ("current", None, false));
}

#[tokio::test]
#[ignore = "Timing fixture invoked in a separate process by the native review collector"]
async fn native_timing() {
    let f = Feed::new();
    let pin = f.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("updater"));
    let envelope = f.envelope(SAMPLE, |_| {});
    let payload = serde_json::to_vec(&envelope).unwrap();
    let site = Fixture::new(wire(&envelope), Reply::Bytes(SAMPLE.to_vec()));
    let ctx = Context {
        target: &f.target,
        root: &pin,
        store: &store,
        local_fixture: Some(site.addr),
    };
    fn micros(start: Instant) -> f64 {
        start.elapsed().as_secs_f64() * 1e6
    }
    fn stats(mut samples: Vec<f64>) -> serde_json::Value {
        samples.sort_by(f64::total_cmp);
        serde_json::json!({"samples":samples.len(), "p50_us":samples[(samples.len()-1)/2],
            "p95_us":samples[(samples.len()*95).div_ceil(100)-1]})
    }
    let mut empty = Vec::new();
    for _ in 0..51 {
        let start = Instant::now();
        let s = UpdateManager::default()
            .dispatch(&ctx, Action::Status, true, None)
            .await
            .unwrap();
        empty.push(micros(start));
        assert!(!s.blocked);
    }
    assert_eq!(site.requests.lock().unwrap().len(), 0);
    let manager = UpdateManager::default();
    let permit = grant(&manager, &ctx).await;
    let start = Instant::now();
    assert!(
        manager
            .dispatch(&ctx, Action::Check, false, Some(permit))
            .await
            .unwrap()
            .blocked
    );
    let check_us = micros(start);
    let mut cold = Vec::new();
    let mut warm = Vec::new();
    let mut crypto = Vec::new();
    for _ in 0..31 {
        let start = Instant::now();
        assert!(
            UpdateManager::default()
                .dispatch(&ctx, Action::Status, true, None)
                .await
                .unwrap()
                .blocked
        );
        cold.push(micros(start));
        let start = Instant::now();
        assert!(
            manager
                .dispatch(&ctx, Action::Status, true, None)
                .await
                .unwrap()
                .blocked
        );
        warm.push(micros(start));
        let start = Instant::now();
        std::hint::black_box(authenticate(&pin, &f.target, envelope.clone(), f.now).unwrap());
        crypto.push(micros(start));
    }
    let requests = site.requests.lock().unwrap();
    assert_eq!(requests.len(), 2);
    println!(
        "DARS_NATIVE_TIMING {}",
        serde_json::json!({
            "profile": if cfg!(debug_assertions) {"debug"} else {"release"},
            "scope":"Windows native library methods and real HTTP on loopback; TCP/TLS framing, WebView startup and process working set excluded",
            "empty_journal_first_status":stats(empty), "signed_journal_first_status":stats(cold),
            "unchanged_signed_journal_poll":stats(warm), "ed25519_authenticate_envelope":stats(crypto),
            "signed_feed_and_verified_artifact_us":check_us, "loopback_requests":requests.len(),
            "request_line_and_headers_bytes":requests.iter().map(String::len).sum::<usize>(),
            "response_body_bytes":payload.len()+SAMPLE.len(), "artifact_bytes":SAMPLE.len(),
            "offline_requests":0
        })
    );
}

#[tokio::test]
#[ignore = "Launched by concurrent_processes_observe_new_floor over a private temporary journal"]
async fn observer_process() {
    // The normal CI suite includes ignored tests. Only the parent test supplies
    // a journal and peer for this helper; it also verifies the child's result.
    let Some(dir) = std::env::var_os(CHILD) else {
        return;
    };
    let dir = Path::new(&dir);
    let store = Store(dir.join("updater"));
    let pin = key(&std::env::var(PIN).unwrap()).unwrap();
    let addr = std::env::var(ADDRESS).unwrap().parse().unwrap();
    let target = Feed::new().target;
    let ctx = Context {
        target: &target,
        root: &pin,
        store: &store,
        local_fixture: Some(addr),
    };
    let manager = UpdateManager::default();
    assert!(
        !manager
            .dispatch(&ctx, Action::Status, true, None)
            .await
            .unwrap()
            .blocked
    );
    let result = manager.handle(&ctx, Action::Check, false).await.unwrap();
    assert_eq!((result.reason, result.blocked), (Some("busy"), false));
    manager
        .dispatch(&ctx, Action::SetMode, true, None)
        .await
        .unwrap();
    fs::write(dir.join("observer-ready"), b"ready").unwrap();
    // The second live process stays offline. Its normal local status command must see
    // the other process's commit without an application restart or a feed request.
    tokio::time::timeout(Duration::from_secs(12), async {
        loop {
            let observed = manager
                .dispatch(&ctx, Action::Status, true, None)
                .await
                .unwrap();
            if observed.blocked {
                assert_eq!(observed.version.as_deref(), Some("0.9.0"));
                assert_eq!(observed.state, "blocked");
                break;
            }
            tokio::time::sleep(Duration::from_millis(20)).await;
        }
    })
    .await
    .unwrap();
}

#[tokio::test]
async fn concurrent_processes_observe_new_floor() {
    let f = Feed::new();
    let pin = f.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("updater"));
    let site = Fixture::new(
        wire(&f.envelope(SAMPLE, |_| {})),
        Reply::Bytes(SAMPLE.to_vec()),
    );
    let guard = store.lock().unwrap();
    let observer = std::process::Command::new(std::env::current_exe().unwrap())
        .args([
            "--exact",
            "updater::tests::revision::observer_process",
            "--ignored",
            "--nocapture",
        ])
        .env(CHILD, dir.path())
        .env(PIN, hex(&pin.to_bytes()))
        .env(ADDRESS, site.addr.to_string())
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .unwrap();
    wait_for(|| dir.path().join("observer-ready").is_file()).await;
    assert!(site.requests.lock().unwrap().is_empty());
    drop(guard);
    let ctx = Context {
        target: &f.target,
        root: &pin,
        store: &store,
        local_fixture: Some(site.addr),
    };
    let manager = UpdateManager::default();
    assert!(
        manager
            .handle(&ctx, Action::Check, false)
            .await
            .unwrap()
            .blocked
    );
    let output = observer.wait_with_output().unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert_eq!(site.requests.lock().unwrap().len(), 2);
    let replay = Fixture::new(
        wire(&f.envelope(SAMPLE, |r| r.sequence -= 1)),
        Reply::Missing,
    );
    let ctx = Context {
        local_fixture: Some(replay.addr),
        ..ctx
    };
    let state = manager.handle(&ctx, Action::Check, false).await.unwrap();
    assert_eq!((state.reason, state.blocked), (Some("replay"), true));
    assert_eq!(replay.requests.lock().unwrap().len(), 1);
    let state = manager
        .dispatch(&ctx, Action::SetMode, true, None)
        .await
        .unwrap();
    assert_eq!((state.state, state.blocked), ("blocked", true));
}
