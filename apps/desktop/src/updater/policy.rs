use ed25519_dalek::{Signature, VerifyingKey};
use semver::Version;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::cmp::Ordering;
use std::io::Read;

pub(super) const PRODUCT: &str = "io.github.daniloatila.dars";
pub(super) const RELEASES: &str =
    "https://github.com/daniloatila/universal-calculator-dars/releases";
pub(super) const MAX_METADATA: usize = 64 * 1024;
pub(super) const MAX_ARTIFACT: u64 = 256 * 1024 * 1024;
pub(super) type Result<T> = std::result::Result<T, &'static str>;

#[derive(Clone, PartialEq, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Signed {
    pub payload: String,
    pub signature: String,
}
#[derive(Clone, PartialEq, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Envelope {
    pub delegation: Signed,
    pub release: Signed,
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Delegation {
    pub schema: u8,
    pub product: String,
    pub channel: String,
    pub epoch: u64,
    pub key: String,
    pub key_id: String,
    pub issued: u64,
    pub expires: u64,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Release {
    pub schema: u8,
    pub product: String,
    pub channel: String,
    pub epoch: u64,
    pub key_id: String,
    pub sequence: u64,
    pub issued: u64,
    pub expires: u64,
    pub version: Version,
    pub minimum: Version,
    pub complete: bool,
    pub assets: Vec<Asset>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Asset {
    pub platform: String,
    pub arch: String,
    pub package: String,
    pub url: String,
    pub size: u64,
    pub sha256: String,
    pub signature: String,
}
#[derive(Clone, PartialEq)]
pub(super) struct Target {
    pub installed: Version,
    pub platform: String,
    pub arch: String,
    pub package: String,
    pub channel: String,
}
impl Asset {
    pub(super) fn descriptor(&self, release: &Release) -> String {
        format!(
            "{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}",
            PRODUCT,
            release.channel,
            release.epoch,
            release.sequence,
            release.version,
            self.platform,
            self.arch,
            self.package,
            self.url,
            self.size,
            self.sha256
        )
    }
}

pub(super) fn hex_bytes<const N: usize>(s: &str) -> Result<[u8; N]> {
    if s.len() != 2 * N
        || !s
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err("invalidEncoding");
    }
    let mut out = [0; N];
    for (i, b) in out.iter_mut().enumerate() {
        *b = u8::from_str_radix(&s[2 * i..2 * i + 2], 16).map_err(|_| "invalidEncoding")?;
    }
    Ok(out)
}
pub(super) fn key(s: &str) -> Result<VerifyingKey> {
    VerifyingKey::from_bytes(&hex_bytes(s)?).map_err(|_| "invalidKey")
}
pub(super) fn message(domain: &str, value: &str) -> Vec<u8> {
    [
        b"DARS/1/".as_slice(),
        domain.as_bytes(),
        b"\0",
        value.as_bytes(),
    ]
    .concat()
}
fn verify(key: &VerifyingKey, domain: &str, text: &str, sig: &str) -> Result<()> {
    key.verify_strict(
        &message(domain, text),
        &Signature::from_bytes(&hex_bytes(sig)?),
    )
    .map_err(|_| "invalidSignature")
}
fn verify_period(issued: u64, expires: u64, max: u64, at: u64) -> Result<()> {
    if issued > at || expires <= at || expires <= issued || expires - issued > max {
        return Err("expiredMetadata");
    }
    Ok(())
}
pub(super) struct Verified {
    pub release: Release,
    pub asset: Asset,
    pub envelope: Envelope,
}

pub(super) fn authenticate(
    root: &VerifyingKey,
    target: &Target,
    envelope: Envelope,
    at: u64,
) -> Result<Verified> {
    verify(
        root,
        "delegation",
        &envelope.delegation.payload,
        &envelope.delegation.signature,
    )?;
    let cert: Delegation =
        serde_json::from_str(&envelope.delegation.payload).map_err(|_| "invalidMetadata")?;
    if cert.schema != 1
        || cert.product != PRODUCT
        || cert.channel != target.channel
        || cert.epoch == 0
        || cert.key_id != format!("{:x}", Sha256::digest(hex_bytes::<32>(&cert.key)?))
    {
        return Err("untrustedKey");
    }
    verify_period(cert.issued, cert.expires, 366 * 86400, at)?;
    let leaf = key(&cert.key)?;
    verify(
        &leaf,
        "release",
        &envelope.release.payload,
        &envelope.release.signature,
    )?;
    let r: Release =
        serde_json::from_str(&envelope.release.payload).map_err(|_| "invalidMetadata")?;
    if r.schema != 1
        || r.product != PRODUCT
        || r.channel != target.channel
        || r.epoch != cert.epoch
        || r.key_id != cert.key_id
        || r.sequence == 0
        || !r.complete
        || r.assets.is_empty()
        || r.assets.len() > 16
        || r.minimum.cmp_precedence(&r.version).is_gt()
        || !r.version.build.is_empty()
        || !r.minimum.build.is_empty()
        || (r.channel == "stable" && (!r.version.pre.is_empty() || r.minimum != r.version))
        || r.issued < cert.issued
        || r.expires > cert.expires
    {
        return Err("invalidMetadata");
    }
    verify_period(r.issued, r.expires, 14 * 86400, at)?;
    let mut selected = None;
    let mut seen = std::collections::HashSet::new();
    for a in &r.assets {
        // This native backend only accepts per-user NSIS packages. OS/store packages use their own channel.
        if a.platform != "windows"
            || !matches!(a.arch.as_str(), "x64" | "arm64")
            || a.package != "nsis"
            || !seen.insert((&a.platform, &a.arch, &a.package))
            || !(1..=MAX_ARTIFACT).contains(&a.size)
            || a.url
                != format!(
                    "{RELEASES}/download/v{}/dars-{}-windows-{}-setup.exe",
                    r.version, r.version, a.arch
                )
        {
            return Err("invalidAsset");
        }
        hex_bytes::<32>(&a.sha256)?;
        verify(&leaf, "artifact", &a.descriptor(&r), &a.signature)?;
        if a.platform == target.platform && a.arch == target.arch && a.package == target.package {
            selected = Some(a.clone());
        }
    }
    Ok(Verified {
        asset: selected.ok_or("incompatibleTarget")?,
        release: r,
        envelope,
    })
}
pub(super) fn monotonic(next: &Verified, previous: &Verified) -> Result<()> {
    let next_release = &next.release;
    let prev = &previous.release;
    if next_release.epoch < prev.epoch
        || (next_release.epoch == prev.epoch
            && (next_release.key_id != prev.key_id
                || next_release.sequence < prev.sequence
                || next_release.version.cmp_precedence(&prev.version).is_lt()
                || (next_release.sequence == prev.sequence
                    && next.envelope.release.payload != previous.envelope.release.payload)))
    {
        return Err("replay");
    }
    Ok(())
}
pub(super) fn newer(a: &Version, b: &Version) -> bool {
    a.cmp_precedence(b) == Ordering::Greater
}

pub(super) fn verify_file(file: &mut impl Read, asset: &Asset) -> Result<()> {
    let mut size = 0u64;
    let mut hash = Sha256::new();
    let mut buffer = [0; 64 * 1024];
    loop {
        let n = file.read(&mut buffer).map_err(|_| "fileError")?;
        if n == 0 {
            break;
        }
        size += n as u64;
        if size > asset.size {
            return Err("sizeMismatch");
        }
        hash.update(&buffer[..n]);
    }
    if size != asset.size {
        return Err("sizeMismatch");
    }
    if format!("{:x}", hash.finalize()) != asset.sha256 {
        return Err("hashMismatch");
    }
    Ok(())
}
