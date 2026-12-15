# Safari checks for the corrected web build

[Português brasileiro](README.pt-BR.md) · [Web update review](../README.md) · [Reconciliation](reconciliation.json)

## Inputs and scope

The [Apple Silicon build](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49416426242) and [replay](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49421767235) use source `a2722b8a5c0390441436f0a4c7748c14be114ad3`. The [archive manifest](artifact-manifest.json) identifies the static web archive, iOS simulator bundle and unsigned device IPA. The collector verified the three SHA-256 digests and GitHub build attestations. These inputs serve this web check only. The [native matrix](../../../compatibility.md) and its package counts remain tied to `11c8cfc`.

The [deployment receipt](../public-publish.json) binds Pages `f1b60d0` to the same 114 files and 22 WASM modules as the replay frontend. The aggregate SHA-256 is `b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1`. The Safari session used the extracted production files over loopback. The [public demo](../public-demo.json) and [interface checks](../ux/README.md) ran separately.

## Observations

The [initial job](ios-ipados/ios-ipados.json) used the iPhone 16e and iPad Air 11-inch (M3) simulators on iOS 26.2. Safari displayed the expression sequence `6`, `6*`, `6*7` and returned `42` in both the rendered and canonical fields on the [phone](ios-ipados/captures/ios-ipados/safari-iPhone.png) and [tablet](ios-ipados/captures/ios-ipados/safari-iPad.png). The script activated the visible buttons via the DOM. A subsequent WebDriver touch attempt timed out at key 6 with no keypad readback on either simulator.

The [replay receipt](distribution/replays/49421767235/ios-ipados/observation.json) records two kinds of input. The iPhone Safari WebDriver session reached `42` by DOM activation, then timed out on the touch check for 6. WebDriver could not create an iPad session. XCUITest ran independently and tapped the full sequence on [iPhone Safari](distribution/replays/49421767235/ios-ipados/xcui-iPhone-safari.png), [iPad Safari](distribution/replays/49421767235/ios-ipados/xcui-iPad-safari.png), the [iPhone app](distribution/replays/49421767235/ios-ipados/xcui-iPhone-native.png) and the [iPad app](distribution/replays/49421767235/ios-ipados/xcui-iPad-native.png). All four checks confirmed the intermediate expressions and the accessible result `42`. Both Xcode test runs exited with code 0.

Both jobs switched to Settings for intervals of 3, 1 and 8 seconds on each device. Across all 12 returns to the app, the process survived and at least four labels appeared in the first sampled frame. Observations ranged from 3.81 to 18.02 seconds after returning. They include screenshot latency and cannot exclude a brief blank view. The collector checked the hashes of four initial and seven replay images. The replay does not establish the cause of the earlier Intel assertion, physical touchscreen behavior, production signing or store readiness.

## Reproduce

This run used Python 3.14.10 and PowerShell with System.Drawing on Windows. Online verification uses Git and the GitHub CLI with [read access to archives and attestations](../../../platform-compatibility/distribution/README.md). Run from the repository root. With access to the original GitHub Actions archives, use the first command to verify the inputs and fetch the receipts. The second command uses the retained records and images offline. It checks their consistency with the deployment and each other. Fresh attestation verification requires the original archives.

```powershell
python -B -X utf8 evidence/objective-08/updater/web-fix/apple/verify.py --replay 49421767235
python -B -X utf8 evidence/objective-08/updater/web-fix/apple/verify.py
```
