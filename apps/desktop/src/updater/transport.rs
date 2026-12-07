use super::policy::*;
use reqwest::{Client, Response, Url, header::LOCATION};
use semver::Version;
use std::{io::Write, time::Duration};
use tokio::sync::watch;

pub(super) fn endpoint(channel: &str) -> Result<String> {
    match channel {
        "stable" => Ok(format!(
            "{RELEASES}/latest/download/dars-stable-update-v1.json"
        )),
        "experimental" => Ok(format!(
            "{RELEASES}/download/experimental-update-feed/dars-experimental-update-v1.json"
        )),
        _ => Err("invalidChannel"),
    }
}
fn allowed_redirect(url: &Url, channel: &str, metadata: bool) -> bool {
    if url.scheme() != "https"
        || url.port().is_some()
        || !url.username().is_empty()
        || url.password().is_some()
        || url.fragment().is_some()
    {
        return false;
    }
    if url.host_str() == Some("release-assets.githubusercontent.com") {
        return url.path().starts_with("/github-production-release-asset/");
    }
    if !metadata
        || channel != "stable"
        || url.host_str() != Some("github.com")
        || url.query().is_some()
    {
        return false;
    }
    let Some(tag) = url
        .path()
        .strip_prefix("/daniloatila/universal-calculator-dars/releases/download/v")
        .and_then(|p| p.strip_suffix("/dars-stable-update-v1.json"))
    else {
        return false;
    };
    Version::parse(tag).is_ok_and(|v| v.pre.is_empty() && v.build.is_empty())
}
pub(super) fn client_builder() -> reqwest::ClientBuilder {
    Client::builder()
        .https_only(true)
        .redirect(reqwest::redirect::Policy::none())
        .user_agent("DARS-Updater/1")
        .pool_max_idle_per_host(0)
        .connect_timeout(Duration::from_secs(8))
        .read_timeout(Duration::from_secs(15))
        .timeout(Duration::from_secs(120))
}
pub(super) fn client() -> Result<Client> {
    client_builder().build().map_err(|_| "network")
}
async fn request(
    client: &Client,
    initial: &str,
    channel: &str,
    metadata: bool,
) -> Result<Response> {
    let mut url = Url::parse(initial).map_err(|_| "invalidUrl")?;
    for _ in 0..=3 {
        let r = client
            .get(url.clone())
            .send()
            .await
            .map_err(|e| if e.is_timeout() { "timeout" } else { "network" })?;
        if r.status().is_redirection() {
            let loc = r
                .headers()
                .get(LOCATION)
                .and_then(|l| l.to_str().ok())
                .ok_or("redirect")?;
            let next = url.join(loc).map_err(|_| "redirect")?;
            if !allowed_redirect(&next, channel, metadata) || next == url {
                return Err("redirect");
            }
            url = next;
            continue;
        }
        if r.status().as_u16() == 404 {
            return Err("notPublished");
        }
        if r.status() != reqwest::StatusCode::OK {
            return Err("network");
        }
        return Ok(r);
    }
    Err("redirect")
}
pub(super) async fn copy(
    client: &Client,
    url: &str,
    channel: &str,
    metadata: bool,
    limit: u64,
    out: &mut impl Write,
    mut cancel: watch::Receiver<bool>,
) -> Result<u64> {
    if *cancel.borrow_and_update() {
        return Err("cancelled");
    }
    let transfer = async {
        let mut r = request(client, url, channel, metadata).await?;
        if r.content_length()
            .is_some_and(|len| len > limit || (!metadata && len != limit))
        {
            return Err("sizeMismatch");
        }
        let mut size = 0u64;
        while let Some(bytes) = r.chunk().await.map_err(|e| {
            if e.is_timeout() {
                "timeout"
            } else {
                "interrupted"
            }
        })? {
            size = size.checked_add(bytes.len() as u64).ok_or("sizeMismatch")?;
            if size > limit {
                return Err("sizeMismatch");
            }
            out.write_all(&bytes).map_err(|_| "storageError")?;
        }
        if !metadata && size != limit {
            return Err("sizeMismatch");
        }
        Ok(size)
    };
    tokio::select! {
        biased;
        _ = cancel.changed() => Err("cancelled"),
        result = transfer => result,
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn redirects_are_confined() {
        let valid = "https://release-assets.githubusercontent.com/github-production-release-asset/42/data?se=token";
        assert!(allowed_redirect(
            &Url::parse(valid).unwrap(),
            "stable",
            false
        ));
        for url in [
            "https://github.com/other/account/releases/download/test/file",
            "http://release-assets.githubusercontent.com/github-production-release-asset/42/data",
            "https://release-assets.githubusercontent.com.evil.invalid/github-production-release-asset/42",
            "https://user@release-assets.githubusercontent.com/github-production-release-asset/42",
            "https://release-assets.githubusercontent.com:432/github-production-release-asset/42",
            "https://release-assets.githubusercontent.com/outside",
        ] {
            assert!(
                !allowed_redirect(&Url::parse(url).unwrap(), "stable", true),
                "{url}"
            );
        }
    }
}
