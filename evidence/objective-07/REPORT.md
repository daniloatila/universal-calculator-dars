# DARS 0.9.0 · Distribution and updates

[Português brasileiro](REPORT.pt-BR.md) · [Acceptance criteria](acceptance.json) · [Tests](tests.json) · [Review CI](https://github.com/daniloatila/universal-calculator-dars/actions/runs/47835287741)

**Objective 07/08 · IN_PROGRESS.** Audited source `18ffcc2fa19de67b1270e5ead2282834f82a6e8d`. The public browser build and the measured Windows executable came from `50deaefb61cf`. The manifest identifies each native package by source and checksum. The owner approved 0.6.2 at 95/100. The main branch integrated the approved delivery and a later separately authorized lockfile-only refresh to pin-project-lite 0.2.19. Objective 08 remains NOT_STARTED. [Governance](platform-audit/governance.json)

The demo came from frontend archive `sha256:a3a28ff5f6704316dfc268caaeba89cd0baa49b0c96a162747ed7f212fdf4bd0`. Chrome completed the synthetic finance workflow and calculated 21 × 2 on the public host. The cold Standard visit to that published payload fetched one WASM engine in 22 requests, totaling 278408 bytes compressed per resource. [Open the demo](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance) · [Public browser readback](web-pwa/public-demo.json) · [PWA lifecycle](web-pwa/published-artifact-chrome.json)

## Verification

- A physical Windows installation upgraded from **0.8.99 to 0.9.0** under the isolated NSIS product identity. The test checked installed binary identity, six documents, the visual preference, a synthetic protected credential and process shutdown. After an interrupted staging operation, the manager reverified the package and finished installation offline. [Physical receipt](updater/physical-upgrade.json) · [34 update scenarios](updater/tests.json)
- Local Chrome matched all **272 test identities** from 0.6.2. The suite checked **25 workspaces**, **1,050 comparisons across seven locales** and **42 additional Intelligence language pairs**. It exercised the five adaptive profiles, RTL and the navy dark default. The CLI exposes 191 operations across 22 engines. An independent Vite application installed the packed browser SDK and retained the exact value 27021597764222980/3. [Regression](regression.md) · [CLI](cli/verification.json) · [SDK](sdk/verification.json)
- The build CycloneDX inventory lists 562 components and 1,558 dependency edges. The SDK inventory verifies 45 runtime files. The Rust audit retained the chrono, proc-macro-error and glib warnings. Linux line coverage reached **96.0%** for science and **97.26%** for finance. The original run records 10 successful jobs of 17. Distribution verification records 2/13 successful applicable jobs. Package replays check the original file hashes. [Verification and replays](integrated-audit/verification-ci.json). [Supply chain](supply-chain/README.md) · [SDK inventory](sbom/sdk.cdx.json) · [CI](integrated-audit/source-ci.json)

## Platform results

Each mark records a distinct operation in the identified environment. The detailed matrix specifies package, CPU, runtime, updater ownership and external prerequisites. [Matrix](platform-matrix.json) · [Installation and removal](../../docs/distribution.md)

| Target | Compiled | Tested | Installed | Updated | Publicly distributed |
| --- | --- | --- | --- | --- | --- |
| [Windows x64](windows/x86_64-pc-windows-msvc.json) | yes | yes | yes | yes | — |
| [Windows ARM64](windows/aarch64-pc-windows-msvc.json) | yes | yes | yes | — | — |
| [Linux x64](linux/x86_64-unknown-linux-gnu.json) | yes | yes | yes | — | — |
| [Linux ARM64](linux/aarch64-unknown-linux-gnu.json) | yes | yes | yes | — | — |
| [macOS Intel x64](macos/x86_64-apple-darwin.json) | yes | yes | yes | — | — |
| [macOS Apple Silicon ARM64](macos/aarch64-apple-darwin.json) | yes | yes | yes | — | — |
| [Android emulator](android/android.json) | yes | yes | yes | — | — |
| [Android phone/tablet](android/android.json) | yes | — | — | — | — |
| [iOS simulator](ios-ipados/ios-ipados.json) | yes | yes | yes | — | — |
| [iOS device](ios-ipados/ios-ipados.json) | yes | — | — | — | — |
| [iPadOS simulator](ios-ipados/ios-ipados.json) | yes | yes | yes | — | — |
| [iPadOS device](ios-ipados/ios-ipados.json) | yes | — | — | — | — |
| [Chrome](web-pwa/chrome.json) | yes | yes | — | yes | — |
| [Edge](web-pwa/msedge.json) | yes | yes | — | yes | — |
| [Playwright Firefox](web-pwa/firefox.json) | yes | yes | — | yes | — |
| [Playwright WebKit](web-pwa/webkit.json) | yes | yes | — | yes | — |
| [Safari macOS](macos/aarch64-apple-darwin.json) | yes | yes | — | — | — |
| [Safari iPhone](ios-ipados/ios-ipados.json) | — | — | — | — | — |
| [Safari iPad](ios-ipados/replay-47831802778/replay.json) | — | — | — | — | — |
| [PWA](web-pwa/chrome.json) | yes | yes | yes | yes | — |
| [Mobile/tablet viewport](web-pwa/chrome.json) | — | yes | — | — | — |
| ChromeOS | — | — | — | — | — |
| Android mobile browser | — | — | — | — | — |
| Hybrid / tablet browser | — | — | — | — | — |
| [Public web development demo](web-pwa/public-publish.json) | yes | yes | — | — | yes |

## Open acceptance criteria

- The source-bound APK passed calculation, keyboard geometry, resume and uninstall in an exact-package replay. The full matrix with the corrected probe and Apple tests is still running. [Evidence](integrated-audit/verification-ci.json).
- The app displayed controls in iPhone and iPad simulators in the diagnostic run. The initial mobile Safari WebDriver click left the expression empty. The follow-up tests distinguish DOM button activation, the canonical result and delivered touch gestures. [Evidence](ios-ipados/README.md).
- Earlier attestations have independent receipts. A complete package list and attestations for the corrected matrix depend on the remaining native jobs. [Evidence](provenance/README.md).

## Performance and release limits

The paired physical Windows run used identified 0.6.2 and 0.9.0 executables and the same WebView2. Its measurements distinguish system physical memory, private resident and committed memory, CPU, startup and UI result latency. The sub-100 MB incremental physical RAM target and extended WebView2 retention remain open. [Measurements](benchmarks.json) · [Memory debt](memory-debt.md)

Update authentication was exercised with ephemeral rehearsal keys. Official trust roots require owner-controlled custody. Windows OS trust, an active Smart App Control evaluation, Apple Developer ID and notarization, device provisioning and store distribution have external requirements. Browser, emulator and simulator limits are recorded per target. Trained and commercial AI inference, the five direct AI operations and acoustic workflows remain pre-1.0 items. [Signing](signing-policy.md) · [Privacy](privacy.md) · [Compatibility](compatibility.md)

[Reproduce](reproduction.md) · [Artifact manifest](artifact-manifest.json) · [Verify provenance](provenance/README.md) · [Changes](changes.md)
