# Production signing and custody

[Português brasileiro](signing.pt-BR.md) · [Release blockers](../release-blockers.json) · [Signed data contract](../../objective-07/update-contract.md)

**Closed for production.** These steps describe a later, authorized release. The [compiled trust configuration](../../../apps/desktop/src/updater/trust.json) contains no official root. A verified upgrade in the test channel used separate identities. Do not reuse its keys or distribute that installer.

## Owner decisions and public handoff

1. Select distribution channels, legal publisher identity and custodians. Identify a recovery quorum and approved offline signer. Record who can authorize signing, deployment, revocation and recovery. Keep the root offline. Share only public keys, independently confirmed fingerprints and validity windows with reviewers.
2. Generate distinct Ed25519 roots for stable and experimental in that environment. Encrypt backup copies under separate custody and prove restoration. Export each public SPKI PEM and independently confirm the SHA-256 of the **raw 32-byte public key**. The pin is the 64-character lowercase hex encoding of the raw key. Change only the authorized channel in a separate reviewed revision. Run `node scripts/distribution/verify-update-root.mjs stable PUBLIC.pem RAW_SHA256` and the corresponding check with `experimental`. [Pin procedure](../../objective-07/revision-01/security.md)
3. Use the offline root to authorize a different release key per channel. Issue a signed delegation with increasing positive epoch and at most 366 days of validity. Sign a short-lived release descriptor covering version, minimum, platform, architecture, package, URL, byte length and SHA-256 of the final signed bytes. Exercise expiry, other-channel rejection, previous epochs, interruption, lock preservation and recovery against the real pinned build. [Rotation and recovery](../../objective-07/key-recovery.md)
4. For delegated-key loss, stop publishing and replace delegation at a higher epoch through the protected root. For root loss or compromise, distribute a separately trusted OS-signed replacement via a verified independent path. Do not trust a replacement solely because the old compromised root signed it.

## Platform checklist

| Target | Production evidence required | Cost-sensitive alternative |
| --- | --- | --- |
| Windows | Sign the executable and final installer with the intended publisher, timestamp them and verify the chain, identity, timestamp and installation on clean protected x64 and ARM64 systems. | [SignPath Foundation](https://signpath.org/terms) requires eligibility and review. [Microsoft Store signing](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) can cover eligible Store MSIX submissions. It does not sign the current EXE/MSI automatically. |
| macOS | Obtain [Developer ID](https://developer.apple.com/developer-id/), sign nested code and the app under hardened runtime, [notarize](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution), staple and validate the delivered image, including offline reopening. | Evaluate [Apple fee waivers](https://developer.apple.com/support/fee-waiver/) for qualifying organizations. Free personal testing has [distribution limits](https://developer.apple.com/support/compare-memberships/). |
| iOS and iPadOS | Approved team, app identifiers, entitlements, profiles and signing. Verify the actual device build, background/foreground return and upgrades through the intended Apple channel. | Simulator evidence is useful for review. It confers no distribution entitlement. |
| Android | Protect the long-lived app identity and separate upload credential. Confirm signing lineage, release optimizations and clean install/upgrade on actual devices. Verify the APK certificate and the AAB upload path under [Play App Signing](https://developer.android.com/studio/publish/app-signing). | A privately held release key can support direct distribution without buying an OS certificate. Store enrollment and developer verification are separate obligations. |
| Linux and web | Verify the actual distribution channel, publish checksums from final bytes, validate repository signatures where applicable, inspect the web origin, service worker and offline migration. | The review demo and reproducible source are available without an app-store submission. |

A **checksum** identifies bytes. A **build attestation** links bytes to a workflow and source. An **OS signature** identifies the publisher under platform trust. **Notarization** records Apple's assessment. The **updater signature** authorizes a release policy for a particular channel. Each needs a separate check.

Before promotion, attach applicable third-party notices, produce a new SBOM and artifact manifest, repeat the full platform and updater gates on signed packages, collect the independent score and obtain explicit owner approval for integration, stores and channel activation. No purchase or enrollment has been made.
