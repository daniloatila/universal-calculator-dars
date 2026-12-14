# Compatibility and migration

[Português brasileiro](compatibility.pt-BR.md) · [Platform results](platform-matrix.json) · [Installation instructions](../../../docs/distribution.md)

The corrective version keeps the existing updater journal, signed envelope, target descriptors, document formats and preference keys. The Rust verifier checks signed receipts from the existing journal when a session starts. The new IPC permit exists only in memory and is issued to an online session. An older signed journal therefore requires no conversion or network fetch.

Windows NSIS uses the native DARS update policy. MSI and portable builds, Linux packages, Apple bundles and mobile packages retain their original installation channels. The PWA uses the service-worker cache on its own origin. Web applications embedding the SDK retain control of their update policy. Developer packages carry version 0.9.1 and can read historical exported calculation records through the established import paths.

The Windows rehearsal uses the isolated `DARS Upgrade Review` identity. It verifies the original 0.9.0 installer and the 0.9.1 package separately, checks the installed PE version after the signed upgrade and exercises removal and reinstallation. For the hosted rebuild, the workflow checks out the old source separately to create its baseline. Native Windows credential checks use a disposable credential. The candidate retains seven interface languages, five adaptive profiles and the default navy dark theme.

The platform matrix identifies the CPU, package and runtime exercised for each target. Physical Windows observations, hosted native runners, Android emulation, Apple simulators and mobile device compilation provide different coverage. Official root custody, OS signing, Apple notarization and physical mobile testing remain external prerequisites for the corresponding distribution claims.
