# Distribution threat model

[Português brasileiro](threat-model.pt-BR.md) · [Native update contract](update-contract.md)

**Assets and trust.** The signed code determines which updates may restrict calculations. The device controls its OS, trusted clock, private per-user application directory and compiled pins. The release root and delegated signer belong to separate roles. The CDN, manifests received over the network, captured installer bytes, imported calculations and optional AI responses do not receive signing authority. The test-only native harness has an in-process ephemeral signing root. It is absent from app builds.

| Risk | Control and evidence | Residual limit |
| --- | --- | --- |
| Substituted policy, package or origin | Strict signatures on delegation, release and target descriptor. Product/channel/target checks, bounded streams, fixed release URLs and a restricted CDN redirect path. Size and hash checked before acceptance and execution. | A compromised release signer can sign malicious code until a client accepts revocation. |
| Replay, downgrade, withheld metadata | Persistent signed sequence and version floor; expiry; separate epochs for rotation. Stable and experimental pins and endpoints are independent. | Fresh installs lack prior local history. Attackers can deny network access. Clock rollback or deleting all local state requires a stronger trusted device service to prevent. |
| Mandatory update disrupting work | Activation requires signed complete metadata and actual valid target bytes. In-flight work and exports remain available. Restart reads a previously authenticated floor. | Permanently offline clients cannot learn a new floor. A first-party signer remains responsible for checking all platforms before publishing. |
| Interrupted install or resource exhaustion | Finite streaming sizes, timeouts, backoff, cancellation, atomic journal replacement, digest-derived filenames, private staging, OS file locks and launch-time re-verification. | Actual loss of power inside the operating-system installer has not been tested. Recovery still needs a viable package or distribution channel. |
| Access to arbitrary files, data or secrets | The updater accepts an enumerated action and offline flag. Imported data cannot select an update destination. The per-user NSIS installer receives no untrusted path or arguments and runs under the user's normal permissions. | OS installers are executable programs. A malicious authorized signer or same-user software replacing the entire app is beyond this client’s trust model. |
| Confusing package provenance with OS publisher trust | Dedicated build inventory, release hashes and separate OS verification. Smart App Control and Gatekeeper remain system decisions. | Trusted code signing, notarization and protected-device runtime acceptance require real publisher credentials and a representative environment. |

The release process must retain source revision, dependency inventory, artifact digest, independent validation, publisher identity and only reviewed public signing material. [Update evidence](updater/tests.json) · [Production prerequisites](signing/status.json)
