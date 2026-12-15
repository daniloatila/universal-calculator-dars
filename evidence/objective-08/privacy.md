# Privacy validation

[Português brasileiro](privacy.pt-BR.md) · [Public data policy](../../PRIVACY.md) · [Source and CI](release-readiness/source-identity.json)

| Boundary | Evidence and result |
| --- | --- |
| Calculation and files | [Static review](security-audit/input-review.md) and [controlled imports](internationalization/imports.json). Only the selected file is read. Decoding errors stop import and preserve earlier proofs. Session-only work can be lost on exit. |
| Providers | [Provider scope](intelligence/provider-scope.json) and [test identities](integrated-audit/case-ids.json). Inventory requests used numeric loopback. Negative cases cover payload authorization, cancellation, malformed answers, unavailable service and no automatic fallback. No real inference. |
| Credentials | [Native regression](integrated-audit/historical-native.json) and [isolated upgrade](updater/windows/physical-upgrade.json) use synthetic material. The upgrade checks persistence and removal behavior. These are separate from production custody. |
| Browser | [Public demo](updater/web-fix/public-demo.json), [Chrome](intelligence/chrome.json) and [Edge](intelligence/msedge.json) show no unexpected external origins in the observed flows. Web assets are public and ordinary hosting logs are outside application control. |
| Updates | [Destination limits](updater/network-policy.json), [lock and export](updater/web/lock-export.json), [scheduled transport](updater/web/periodic.json). Status is read locally at startup. Online permission authorizes checks. Returning offline withdraws that permission. |

The audit found no application analytics or tracking path in the tested scope. No microphone capture, production provider traffic, actual personal documents or permanent credentials were needed. Runtime logs, raw profiles, keys and application data are excluded from public evidence. A browser trace cannot establish the behavior of all OS services or third-party providers.

The [web worker correction](updater/web-fix/README.md) honors a change to offline mode during an update. Browsers retain control over their own update checks. The calculation and export flows continue to work offline.
