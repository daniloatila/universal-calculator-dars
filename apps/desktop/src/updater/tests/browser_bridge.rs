use super::*;
use serde_json::{Value, json};
use std::collections::HashMap;

// Only the ignored browser integration test can reach this stdin/stdout adapter.
// The UI supplies the same updater arguments as Tauri. The production policy,
// HTTP transport, persistence and artifact verification run on the rust side.
#[tokio::test]
#[ignore = "Driven by tests/updater-browser.mjs with a temporary review installation"]
async fn browser_updater_bridge() {
    let Ok(version_text) = std::env::var("DARS_BROWSER_INSTALLED") else {
        return;
    };
    let installed = Version::parse(&version_text).unwrap();
    let version = Version::new(installed.major, installed.minor, installed.patch + 1);
    let mut feed = Feed::new();
    feed.target.installed = installed;
    let artifact = match std::env::var_os("DARS_BROWSER_REVIEW_ASSET") {
        Some(path) => std::fs::read(path).unwrap(),
        None => SAMPLE.to_vec(),
    };
    let envelope = feed.envelope(&artifact, |release| {
        release.version = version.clone();
        release.minimum = version.clone();
        release.assets[0].url =
            format!("{RELEASES}/download/v{version}/dars-{version}-windows-x64-setup.exe");
    });
    let verified = feed.verify(envelope.clone()).unwrap();
    verify_file(&mut artifact.as_slice(), &verified.asset).unwrap();
    let root = feed.root.verifying_key();
    let dir = TempDir::new().unwrap();
    let store = Store(dir.path().join("state"));
    let current_envelope = |feed: &Feed, epoch, sequence| {
        feed.envelope(&artifact, |release| {
            let installed = &feed.target.installed;
            release.epoch = epoch;
            release.sequence = sequence;
            release.version = installed.clone();
            release.minimum = installed.clone();
            release.assets[0].url =
                format!("{RELEASES}/download/v{installed}/dars-{installed}-windows-x64-setup.exe");
        })
    };
    let previous = Fixture::new(wire(&current_envelope(&feed, 1, 3)), Reply::Missing);
    feed.leaf = signing_key();
    let withdrawn = Fixture::new(wire(&current_envelope(&feed, 2, 1)), Reply::Missing);
    let ready = Fixture::new(wire(&envelope), Reply::Bytes(artifact));
    let unavailable = Fixture::new(Reply::Unavailable, Reply::Missing);
    let mut outage = false;
    let mut published = true;
    let mut recovered = false;
    let mut instances: HashMap<u64, UpdateManager> = HashMap::new();
    let send = |reply: Value| {
        println!("DARS_JSON {reply}");
        std::io::stdout().flush().unwrap();
    };
    send(
        json!({"ready":true, "installed":feed.target.installed, "available":version,
        "bytes":verified.asset.size, "sha256":verified.asset.sha256}),
    );
    for line in std::io::stdin().lock().lines() {
        let command: Value = serde_json::from_str(&line.unwrap()).unwrap();
        match command["action"].as_str().unwrap() {
            "stop" => break,
            "outage" => {
                outage = command["value"].as_bool().unwrap();
                send(json!(true));
            }
            "published" => {
                published = command["value"].as_bool().unwrap();
                send(json!(true));
            }
            "recover" => {
                recovered = true;
                send(json!(true));
            }
            "requests" => {
                let requests = [&previous, &ready, &withdrawn, &unavailable]
                    .iter()
                    .flat_map(|fixture| fixture.requests.lock().unwrap().clone())
                    .collect::<Vec<_>>();
                send(json!(requests));
            }
            action => {
                let ctx = Context {
                    root: &root,
                    target: &feed.target,
                    store: &store,
                    local_fixture: Some(if outage {
                        unavailable.addr
                    } else if recovered {
                        withdrawn.addr
                    } else if published {
                        ready.addr
                    } else {
                        previous.addr
                    }),
                };
                let manager = instances
                    .entry(command["instance"].as_u64().unwrap())
                    .or_default();
                let action: Action = serde_json::from_value(json!(action)).unwrap();
                assert!(
                    !matches!(action, Action::Install),
                    "browser fixture never launches installers"
                );
                let offline = command["offline"].as_bool().unwrap();
                let permit = command["permit"].as_u64();
                let reply = manager
                    .dispatch(&ctx, action, offline, permit)
                    .await
                    .unwrap();
                send(serde_json::to_value(reply).unwrap());
            }
        }
    }
}
