# Reproducing the corrective review

Use the commits identified in the report and the pinned project toolchain. Keep the original 0.6.0 production assets in a separate directory. The reproducer checks the full asset set against its historical digest before opening the browser.

```powershell
. ./scripts/dev-env.ps1
cargo build --release --locked -p dars-cli
node scripts/build-wasm.mjs
npm ci --prefix apps/web --ignore-scripts
npm run build --prefix apps/web
$env:DARS_BROWSER_CHANNEL='chrome'
$env:DARS_CHROME_EXECUTABLE='C:/Program Files/Google/Chrome/Application/chrome.exe'
npm test --prefix apps/web
npm run test:e2e --prefix apps/web
node tests/verify-web-offline.mjs
node scripts/verify-automation-flows.mjs
node --experimental-strip-types scripts/benchmark-value-transfer.mts
cargo test --release --locked -p dars-desktop --lib intelligence
```

Two network observers included the internal downloads interface during the first full Edge run. Use the Chrome channel with the existing installation path to repeat the suite with the same tests and observers. The first run and corrective automation receipts used installed Edge. Hosted Linux uses Playwright Chromium. File names and test identities map the 261 inherited cases. The service diagnostic inspects only provider-specific locations and sends empty-body requests to numeric loopback.

Run collect-browser.py snapshot with the source SHA before the full browser suite. Save node.log, offline.log and the Playwright JSON report as playwright.json under artifacts/objective-06/revision-01. Run collect-browser.py collect with the same SHA. The source CI collector takes the SHA and completed workflow run ID. The regression collector consumes the hosted, browser and physical Windows receipts. Repeating the paired benchmark requires both hash-verified executables. Acquisition is documented in the Windows method.

[Windows method](windows-method.md) · [Corrective flows](automation-after.json) · [Diagnostic](../../../scripts/inspect-intelligence-local.ps1) · [Source workflow](ci.json) · [Coverage and matrix](collect-browser.py)

The four-flow benchmark uses two isolated production bundles. See the argument order at the top of the measurement script for the original build directory, candidate build directory, candidate source SHA and output JSON. [Benchmark runner](compare-flow-bundles.mjs) · [Samples and asset hashes](flow-benchmarks.json)
