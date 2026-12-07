# DARS 0.9.0 · Distribution and updates

[Português brasileiro](REPORT.pt-BR.md) · [Acceptance criteria](acceptance.json) · [Tests](tests.json) · [Review CI](https://github.com/daniloatila/universal-calculator-dars/actions/runs/47835287741)

**Objective 07/08 · READY_FOR_REVIEW.** The public demo and measured Windows executable came from audited source `50deaefb61cffbbd3b0a7f8369765798c5b0eda7`. The integrated matrix used verification revision `18ffcc2fa19d`. The manifest identifies each native package by source and checksum. The owner approved 0.6.2 at 95/100. The main branch integrated the approved delivery and a later separately authorized lockfile-only refresh to pin-project-lite 0.2.19. Objective 08 remains NOT_STARTED. [Governance](platform-audit/governance.json)

The demo came from frontend archive `sha256:a3a28ff5f6704316dfc268caaeba89cd0baa49b0c96a162747ed7f212fdf4bd0`. Chrome completed the synthetic finance workflow and calculated 21 × 2 on the public host. The cold Standard visit to that published payload fetched one WASM engine in 22 requests, totaling 278408 bytes compressed per resource. [Open the demo](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance) · [Public browser readback](web-pwa/public-demo.json) · [PWA lifecycle](web-pwa/published-artifact-chrome.json)

## Verification

- A physical Windows installation upgraded from **0.8.99 to 0.9.0** under the isolated NSIS product identity. The test checked installed binary identity, six documents, the visual preference, a synthetic protected credential and process shutdown. After an interrupted staging operation, the manager reverified the package and finished installation offline. [Physical receipt](updater/physical-upgrade.json) · [34 update scenarios](updater/tests.json)
- Local Chrome matched all **272 test identities** from 0.6.2. The suite checked **25 workspaces**, **1,050 comparisons across seven locales** and **42 additional Intelligence language pairs**. It exercised the five adaptive profiles, RTL and the navy dark default. The CLI exposes 191 operations across 22 engines. An independent Vite application installed the packed browser SDK and retained the exact value 27021597764222980/3. [Regression](regression.md) · [CLI](cli/verification.json) · [SDK](sdk/verification.json)
- The build CycloneDX inventory lists 562 components and 1,558 dependency edges. The SDK inventory verifies 45 runtime files. The Rust audit retained the chrono, proc-macro-error and glib warnings. Linux line coverage reached **96.0%** for science and **97.26%** for finance. The original run records 13 successful jobs of 18. Distribution verification records 13/15 successful applicable jobs. Package replays check the original file hashes. [Verification and replays](integrated-audit/verification-ci.json) · [Per-package checks](integrated-audit/cross-run.json). [Supply chain](supply-chain/README.md) · [SDK inventory](sbom/sdk.cdx.json) · [CI](integrated-audit/source-ci.json)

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
| [Safari iPhone](ios-ipados/ios-ipados.json) | yes | yes | — | — | — |
| [Safari iPad](ios-ipados/ios-ipados.json) | yes | yes | — | — | — |
| [PWA](web-pwa/chrome.json) | yes | yes | yes | yes | — |
| [Mobile/tablet viewport](web-pwa/chrome.json) | — | yes | — | — | — |
| ChromeOS | — | — | — | — | — |
| Android mobile browser | — | — | — | — | — |
| Hybrid / tablet browser | — | — | — | — | — |
| [Public web development demo](web-pwa/public-publish.json) | yes | yes | — | — | yes |

## Evidence for review

All four required code checks passed. In the first integrated attempt GitHub cancelled two jobs after repeated attempts to allocate an ARM Mac. The review verified the original packages by SHA-256 across runs. The set includes 18 packages from 50deaef and two Apple archives from a67c586, each with its own SLSA attestation. On iPhone and iPad simulators, XCTest tapped 6 × 7 and read 42 through accessibility in both the installed application and Safari. The isolated iPad test used the same simulator ZIP. [Integrated attempt](integrated-audit/distribution-47835287741-attempt-1.json) · [Verifier and receipts](integrated-audit/cross-run.json) · [Apple tests](ios-ipados/README.md)

## Performance and release limits

The December 7 audit identified two RustSec advisories in serde_json 1.0.154 on the approved 0.6.2 branch. The candidate uses the patched 1.0.157. The main branch also pins this dependency in its desktop manifest. [Main audit](supply-chain/main-audit-2026-12-07.json) · [Candidate audit](supply-chain/audit.json)

The paired physical Windows run used identified 0.6.2 and 0.9.0 executables and the same WebView2. Its measurements distinguish system physical memory, private resident and committed memory, CPU, startup and UI result latency. The sub-100 MB incremental physical RAM target and extended WebView2 retention remain open. [Measurements](benchmarks.json) · [Memory debt](memory-debt.md)

Update authentication was exercised with ephemeral rehearsal keys. Official trust roots require owner-controlled custody. Windows OS trust, an active Smart App Control evaluation, Apple Developer ID and notarization, device provisioning and store distribution have external requirements. Browser, emulator and simulator limits are recorded per target. Trained and commercial AI inference, the five direct AI operations and acoustic workflows remain pre-1.0 items. [Signing](signing-policy.md) · [Privacy](privacy.md) · [Compatibility](compatibility.md)

[Reproduce](reproduction.md) · [Artifact manifest](artifact-manifest.json) · [Verify provenance](provenance/README.md) · [Changes](changes.md)
