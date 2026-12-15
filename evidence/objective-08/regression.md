# Regression and independent review

[Português brasileiro](regression.pt-BR.md) · [Ledger](tests.json) · [Identified local tests](integrated-audit/case-ids.json) · [Reproduction](reproduction.md)

The [historical crosswalk](integrated-audit/tests.json) preserves ten suites and 602 positions. Each entry records the old count, a current passing suite and a receipt. Some browser counts are subsets of a larger suite. Repeating a vector across CLI, WASM and an SDK tests different boundaries. None of those counts should be added into a single total.

| Check | Evidence |
| --- | --- |
| Core, CLI, native, worker and browser | [Physical Windows baseline](integrated-audit/historical-native.json), [executable regression](integrated-audit/windows/physical-regression.json), [Chrome and offline](integrated-audit/browser.json), [Ubuntu](integrated-audit/regression.json) |
| Advanced math and finance | 2,355 independent math positions, 305 CLI/WASM checks, 577 independent financial cases, 306 financial projections, 36 simulation replays and 23 Data Lab groups. [Hosted result](integrated-audit/regression.json) · [Formats](integrated-audit/current-formats.json) |
| Independent review vectors | 925 native and 925 WASM outcomes from the same inputs. 913 identical, 12 within the disclosed numerical comparisons. [Methods](mathematical-audit/README.md) · [29 notebook, formula and automation checks](mathematical-audit/workspaces.json) |
| Interfaces | [CLI and SDKs](cli-sdk/README.md), [capability session](integrated-audit/session.json), 17 valid dimensional plans and 13 rejected. |
| Language and interaction | 272/272 maintained browser identities, 132 Node tests, 1,050 module and 42 Intelligence comparisons. [Catalogs](internationalization/README.md) · [Layout and access](accessibility/README.md) |
| Updates | [34 historical and 20 corrective scenarios](updater/updater-regression.json). A real signed loopback response and a forced HTTP 503 on the tested schedule coexist with a browser-only UI fixture. [Transport](updater/web/ci-frontend/periodic.json) · [Export](updater/web/lock-export.json) |

## What the second review changed

A reviewer working separately from the implementation reproduced incorrect discrete quantiles and narrow-interval errors on `22526c6`. The first correction passed those controls. A subsequent independent check on `e6e3ad6` exposed additional lognormal cancellation, rounded shape parameters and proof state cleared before import validation. The [findings](findings.json) link each correction to current evidence. The [intermediate timing observation](integrated-audit/review-controls.json) and the SDK's stale build remain documented. This internal challenge is distinct from the owner's independent acceptance.

The desktop interaction tests are functional. They can overlap long-running measurement profiles and do not replace the controlled timing cohort. [Coverage](coverage.json) reports line coverage separately for each assessed source set. [Compatibility](compatibility.md) distinguishes archive verification from running an installed package.

The [web follow-up](updater/web-fix/README.md) kept the original suite names. It added assertions for the absence of a cold update notice and for the replacement worker to honor the latest acknowledged offline choice. The prior build failed the latter assertion in Chrome. Later runs remain separate from the original counts.

The [hosted web run](integrated-audit/web-source-ci.json) passed all four checks on `a2722b8`. Its [regression record](integrated-audit/web-regression.json) has the same outcomes as the package run. The scientific coverage step includes the extra requests. Reproduce with `python -B evidence/objective-08/integrated-audit/collect-regression.py hosted a2722b8a5c0390441436f0a4c7748c14be114ad3 49416428515`.
