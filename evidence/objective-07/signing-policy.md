# Signing policy

[Português brasileiro](signing-policy.pt-BR.md) · [Update contract](update-contract.md) · [Recovery](key-recovery.md)

| Mechanism | What the reviewer verifies |
| --- | --- |
| Updater signatures | A compiled channel root authorizes a signing key. That key signs release policy and each target descriptor. Size and digest bind the descriptor to downloaded bytes. |
| OS code signing | The OS can associate the executable and installer with a publisher accepted by its trust policy. For Windows, sign the final executable and installer with an appropriate trusted certificate, timestamp them, then verify their Authenticode signatures and chain on a representative protected machine. |
| Apple notarization | Sign with the proper Developer ID identity, submit the complete signed distribution to Apple's notary service, staple a successful ticket and validate the downloaded product with Gatekeeper active. |
| SHA-256 | Compare byte identity between an artifact and an independently trusted digest. A checksum received from the same untrusted origin needs authenticated metadata. |
| Provenance | Verify how and where the build ran, its source revision, dependencies, and artifact digest. It does not confer OS publisher trust. |

Generate independent offline Ed25519 roots for each official channel during an authorized signing ceremony. Keep the production root in a restricted offline signing environment. Store encrypted backups separately under independent custodian access. Verify restoration using a disposable signing exercise. Register only the 32-byte public key in the reviewed channel pin map, distributed in an already authenticated application. Release signers get narrowly scoped delegated credentials and a bounded lifetime. Restrict signing to protected release jobs or a managed signer with audited access; separate cryptographic key custody from artifact publication. Keep secrets out of repository inputs, command histories, regular configuration, logs and CI artifacts. Test keys exist only inside the native test process, with a new seed on each run.

For distribution, finish code signing and notarization as applicable before computing final hashes. Verify each target's identity, expected platform, architecture, operating-system dependency floor, upgrade and recovery. Upload the final artifacts to an authorized GitHub Release. Independently check that every signed URL returns its claimed bytes. Only then sign and publish the complete policy. PR jobs have no signing credentials. Rebuilding a tag does not by itself authorize a stable release. The candidate's production trust and trusted OS signatures require external authorized identities. [Microsoft Smart App Control](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/overview) · [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [Observed signing state](signing/status.json)
