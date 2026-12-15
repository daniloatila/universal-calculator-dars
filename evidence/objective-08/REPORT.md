# Universal Calculator (DARS) 1.0.0 · Candidate audit

[Português brasileiro](REPORT.pt-BR.md) · [Try the development build](https://daniloatila.github.io/universal-calculator-dars/candidate/) · [Reproduce](reproduction.md) · [Open requirements](release-blockers.json)

**Objective 08 is `BLOCKED_EXTERNAL_DEPENDENCY`.** The review build is available for independent testing. Production signing, official update identities and the trained-model decision remain open. The owner approved Objectives 01–07 at 95/100 each. Objective 08 has no score. [Acceptance and weights](acceptance.json) preserve the 95/100 threshold and each category separately.

The approved 0.9.1 and its [approval record](../objective-07/approval.json) are on [main at 806ad3a](https://github.com/daniloatila/universal-calculator-dars/commit/806ad3aeb6d1c9ca899749e3f55679d1171a9119). The [1.0.0 code](https://github.com/daniloatila/universal-calculator-dars/commit/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8) is on the [review branch](https://github.com/daniloatila/universal-calculator-dars/tree/codex/objective-08-global-audit). The [source record](release-readiness/source-identity.json) distinguishes the packaged build from later verification and documentation. No stable tag, release, registry upload, production channel, profile edit or social post was made.

## What changed for a user

| Before | Candidate behavior | Evidence |
| --- | --- | --- |
| With a Bernoulli success probability of 0.1, the 90th percentile could be reported as 1. | Returns 0. The cumulative probability at zero already equals 0.9. Decimal decisions precede binary rounding. | [Independent oracles, extreme tails and historical risk](mathematical-audit/README.md) |
| A failed text import could discard the last proof. Nine optimization methods had the wrong browser input contract. | Invalid text is rejected before replacement. Expressions and structured inputs follow their respective contracts. | [Import review](security-audit/input-review.md) · [Client checks](cli-sdk/README.md) |
| A network failure during an authenticated block could delay another check by four hours. | The block and data export remain available. A transport failure starts a one-minute retry in the controlled test. Network failure alone never creates a block. | [Schedule and recovery](updater/update-scheduling.md) · [34 historical and 20 corrective scenarios](updater/updater-regression.json) |
| The previous interface made some controls difficult to identify or operate at narrow widths. | Dark navy remains the default. Search, keyboard navigation, focus, field boundaries and graph inspection were revised. | [Interface tests and screenshots](accessibility/README.md) · [Language review](internationalization/README.md) |

The [version comparison](changes.md) covers every milestone. The [findings](findings.json) keep both product fixes and test interruptions visible. The [Brazilian tax review](mathematical-audit/brazil.md) records official sources, applicable periods and limits.

The [web build at a2722b8](updater/web-fix/README.md) corrects two defects discovered during [short-screen testing](accessibility/short-screen.md). First installation could show a false upgrade prompt, and an offline choice made while an update waited could be lost on activation. The corrected web files passed all four browser suites, the same-version migration and a fresh [interface audit](updater/web-fix/ux/README.md). All 22 WASM hashes match the packaged source. Native installer and timing results apply to the original packages.

## Measured results

[Benchmark index](benchmarks.json) · [Timing and memory details](performance/README.md) · [Desktop timing controls](performance/latency.md) · [Memory decision rules](memory/protocol.md)

| Windows x64 and WebView2 | 0.9.1 | 1.0.0 |
| --- | ---: | ---: |
| Median startup to first checked result (six launches) | 458.948 ms | 486.503 ms |
| Median Standard click through confirmation (72 per version) | 46.550 ms | 29.777 ms |
| Median click to DOM update | 4.800 ms | 4.750 ms |

Across the [six alternating pairs](performance/candidate.json), every candidate launch finished within 521 ms. All 216 measured interactions finished below 100 ms including the fourfold renderer slowdown. This simulates CPU pressure only. For [8,000 requests on the desktop WASM build](performance/core.json) in Node, the 95th percentile was 0.009 ms and the maximum 2.978 ms.

**Physical memory under 100 MB remains unverified.** Three [single launches](performance/single.json) gave a median 135.25 MB of private resident memory, 199.45 MB of private commit and 0.82% of one logical processor during short idle. The median whole-machine change of +209.94 MB includes background activity. Shared pages make simple addition unreliable.

The [long study](memory/README.md) covered 18 sessions, 360 cycles and 11,736 tree observations. All 762 workers exited. Long-idle CPU measured 0.023–0.050% of one logical processor per tree. All three mixed sessions with warmed profiles showed sustained growth under load. After 1,815 seconds of inactivity, their private commit was still 20.66–55.60 MB above baseline. A [controlled diagnostic](memory/renderer.md) showed that the observer connection affected retained DOM counts. Disconnecting and reattaching it before collection reduced the count from 17,571 to 1,451 while preserving the result and history. Renderer commit remained elevated. This does not establish a product leak. See the [memory decision and alternatives](memory/decision.md).

Rechecking 0.9.0 and 0.9.1 in six alternating pairs put the median paired change at +16.198 ms through confirmation, +16.091 ms in the verification step and +0.175 ms from event to DOM. Those medians are independent summaries. The test was sensitive to polling. It did not establish a scheduler regression. In a separate [browser control](performance/standard-render.json), reusing 32 history rows reduced median script time for 132 characters from 28.997 to 20.498 ms. With no rows it moved from 20.855 to 21.203 ms.

The [first Standard result](updater/web-fix/chrome.json) used one WASM file and 283,171 gzip bytes across unique resources. The [deployed tree](updater/web-fix/public-publish.json) matched all 114 runtime files, totaling 17,109,450 uncompressed bytes. The [package inventory](platform-compatibility/artifact-manifest.json) covers 21 distinct files. Windows installers, DMGs, DEBs and RPMs were below 30 MB. [Linux AppImages](platform-compatibility/appimage-size.json) were 86.85 and 84.72 MB including WebKitGTK. The compressed WebKitGTK library alone exceeded 30 MB on each architecture.

## Confidence and gaps

- [Regression ledger](regression.md) and [test identities](tests.json) preserve 602 historical positions across ten suites. The same 925 requests ran on native and WASM targets. Of these, 913 produced identical results and 12 met numerical tolerances. The CLI, Rust and JavaScript/TypeScript clients each exercised 191 operations. Counts overlap.
- [Line coverage](coverage.json) reached 99.73% for the core and 97.26% for finance. [Science](integrated-audit/extra-coverage.json) rose from 7,267 to 7,379 of 7,597 lines (95.66% to 97.13%). The additional 179 CLI requests covered 112 more lines on Ubuntu with unchanged production files and filters. This exceeds the 0.5.1 ratio of 6,822/7,106.
- All 25 workspaces were observed on [Windows](integrated-audit/windows/physical-regression.json). Tests covered 1,050 module and 42 Intelligence language transitions. Automated accessibility testing and hands-on keyboard review leave native screen-reader speech and full WCAG conformance unverified.
- [Security](security.md) and [privacy](privacy.md) cover imports, privileges, workflows, browser storage, secrets and network boundaries. Updated scans reported no matching vulnerabilities. Three dependency warnings retain their individual dispositions. See the [SBOM](security-audit/components.cdx.json) and [notices](../../THIRD_PARTY_NOTICES.md).
- [Platform matrix](compatibility.md) separates building, installation, actual use, upgrade and support. [Windows x64 upgrade](updater/windows/physical-upgrade.json) used an isolated identity and preserved six document hashes. The Windows build incident and the original Intel blank frame have no proven cause. Physical mobile devices and ChromeOS remain unverified.
- [Apple follow-up](updater/web-fix/apple/README.md) confirmed four XCTest interactions and 12 foreground returns on the corrected build. On the package build the simulator trials confirmed 30 returns. Two Intel trials could not tap the 6 key in iPhone SE Safari. [Short-screen controls and separate results](accessibility/short-screen.md) preserve this limit. On the corrected site a [dedicated simulator repeat](accessibility/safari-se.json) confirmed all taps and [visible 42](accessibility/dars-settled.png). The cause of one earlier dark frame remains unknown.
- [Intelligence](intelligence/README.md) stays off by default. No authorized trained provider was available. Keep inference experimental and outside official support unless the full model-to-proof path passes. This proposed scope change needs an explicit decision. All 25 modules remain usable without inference.

## Before launch

1. Resolve the model decision and [production signing requirements](release-readiness/signing.md). Reconcile native redistribution terms against the exact signed artifacts. Exercise rotation and recovery with authorized custody.
2. Submit the [evidence manifest](release-manifest.json) and [independent review criteria](acceptance.json) for assessment. A score cannot override a blocking defect or missing production trust.
3. Keep integration, stable publication and policy activation pending explicit owner approval. The [release notes](release-readiness/release-notes.md), [profile and LinkedIn drafts](documentation/showcase.md), [user guide](../../docs/en/user-guide.md) and [maintenance procedure](../../docs/en/maintenance.md) are available for review.
