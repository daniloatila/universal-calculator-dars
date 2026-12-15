# Web update correction after the package review

[Português brasileiro](README.pt-BR.md) · [Code change](https://github.com/daniloatila/universal-calculator-dars/commit/a2722b8a5c0390441436f0a4c7748c14be114ad3) · [CI](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49416428515) · [Development demo](https://daniloatila.github.io/universal-calculator-dars/candidate/)

## Two reproducible problems

1. **A false update at first install.** In a fresh WebKit context a first worker could be observed as the controller while its state was `installed` and the registration had no active predecessor. The original code used the presence of a controller as the update signal. In five of six [small WebKit viewports](../../accessibility/short-screen.md) the extra update panel appeared with no waiting replacement. The corrected page derives availability from a separate installed worker and an existing active generation. Messages trigger a state check. Observers cover both installing and waiting workers and are deduplicated.
2. **A late offline choice.** The replacement worker read its policy during installation. The old controller could receive an offline choice after that read. Chrome then returned `offline: false` in the new generation despite the earlier acknowledgment. The [control and repeated tests](comparison.json) record the failure against the exact earlier assets. The replacement now reads the saved choice again before activation. Deferred hints are checked against the policy and an unreadable policy prevents a new fetch. The browser still controls its own worker update checks. No personal input was sent in the test.

Both changes apply to the browser registration and its worker. The packaged runtime skips browser registration. [Native package evidence](../../compatibility.md), physical Windows tests and long-running measurements remain pinned to `11c8cfc`. The web correction is `a2722b8`. Its product diff consists of the two browser files and their distribution test. All 22 WASM files were identical in the two hosted web trees. A future stable build still requires a fresh build, signatures and verification against the actual shipped bytes.

## Validation and scope

[Chrome](chrome.json), [Edge](msedge.json), [Firefox](firefox.json) and [WebKit](webkit.json) exercised the 0.9.1 transition, including an incomplete generation, another active tab, proof export, an offline preference made after a replacement was installed, the newly active worker's policy readback, offline use of a visited financial operation and a clean first launch. Chrome also passed the [1.0.0 to 1.0.0 transition](cache-transition.json) from the previous demo. These suites contain overlapping checks. [Signed test transport](ci-frontend/binding.json) repeated [automatic discovery](ci-frontend/after.json) and the [blocked retry](ci-frontend/periodic.json) with this exact frontend.

The [interface repeat](ux/README.md) checked the unpacked deployment bytes. The [preflight](pages-preflight.json) and [live file check](public-publish.json) match all 114 files, with [browser confirmation](public-demo.json) and a [real screenshot](public-demo.png). The [earlier publication](../web-pwa/public-publish.json) remains identifiable. This is a development URL.

The [Apple repeat](apple/README.md) confirmed all four XCTest sequences on iPhone 16e and iPad Air simulators, including Safari. It also records separate WebDriver touch timeouts and an unavailable driver session. These methods have different coverage. Neither establishes physical-device support.

## Repeat without publishing

Use the signed-test dependencies from the [reproduction guide](../../reproduction.md), the historical Pages Git trees and an unpacked copy of `cf873b8224921ead42032a205f4af5ec05d19c5e:candidate` in the baseline directory. Use a clean checkout of the evidence branch. The test that downloads the original build requires an unexpired Actions artifact. The hash comparison uses the Git trees. Rerunning a build changes its identity.

```powershell
$web = 'a2722b8a5c0390441436f0a4c7748c14be114ad3'
$baseline = 'artifacts/objective-08/pages-091'
$env:DARS_BROWSER_CHANNEL = 'chrome'
python -B evidence/objective-08/updater/web-pwa/test-exact.py $web 49416426242 $baseline --web-fix
python -B evidence/objective-08/updater/web-pwa/verify-cache-transition.py --web-fix
node scripts/objective-08/ux/short-screen.mjs --original
node scripts/objective-08/ux/short-screen.mjs
python -B scripts/objective-08/web-comparison.py $baseline
```

For a live comparison, use [the browser probe](../../../../scripts/distribution/probe-demo.mjs) with the source SHA, prefixed archive digest and a separate output directory. The [file verifier](../web-pwa/record-live.py) takes a publication receipt and `--web-fix`. It requires Pages to still point to the recorded deployment.
