# DARS 0.6.2 · Objective 06 dimensional review

[Português brasileiro](REPORT.pt-BR.md) · [Acceptance](acceptance.json) · [Test matrix](tests.json)

Automation Studio checks the destination dimension before dispatching arithmetic to Rust. The independent assessment rated 0.6.1 **92/100** and made approval conditional on this correction. Version 0.6.2 awaits independent review. READY_FOR_REVIEW takes effect when the four jobs pass on the audited code and this evidence commit. [0.6.2 source](https://github.com/daniloatila/universal-calculator-dars/commit/afe82a16e5b1a9ff9c757588a2bee15d6a0bba40) · [Source CI](https://github.com/daniloatila/universal-calculator-dars/actions/runs/46920654580)

| Operation | Accepted by 0.6.1 | Result in 0.6.2 |
| --- | --- | --- |
| (5 m/s)² | 25 m/s². Rejected m²/s². | 25 m²/s². Rejected m/s². |
| 6 m ÷ (2 m/s) | 3 s⁻¹. Rejected s. | 3 s. Rejected s⁻¹. |

All four inputs ran through the editors in the two production bundles. The exported proofs identify the canonical value, unit and Standard result. The two incorrect targets stopped before any worker dispatch. String composition had applied the exponent only to the denominator in `m/s^2` and treated `m/m/s` as two successive divisions. The dimensional checker now parses each operand separately. [0.6.1 proofs](dimensions-before.json) · [0.6.2 proofs](dimensions-after.json) · [Contract and limits](dimensional-contract.md)

Opening a v2 proof preserves its original output. Preparing a copy allows recalculation under the current rules and produces a v3 proof. An imported v2 recipe without a proof displays its dimensional policy before execution. The test also carried the unit through a formula, reference, branch and iteration. [Compatibility](compatibility.md) · [Reproduction](reproduction.md)

An additional check found a dimensional label lost after factors were reordered. In the final source the result of `1 m*s + 2 s*m` can be reused and compared as `3 s*m`. Converter speed retains its domain when combined with a literal of the same unit. Formula Studio replayed a genuine 0.6.1 proof of `5/2 USD/s` after explicit action. The transfer prevents generic arithmetic from discarding the monetary nature of that rate. A previous `20 degC^1` proof preserves its recorded value for historical inspection. [Chained proofs](chained-after.json) · [Formula history](formula-history.json) · [Rust cases](dimensional-cases.json)

## Regression and performance

Installed Chrome passed 272 tests, including all 267 inherited cases. Hosted Chromium passed 272. Node passed 122 tests, including all 100 inherited cases. The Windows x64 executable passed the 17 historical checks and reproduced the dimensional examples. The language matrix covers 25 modules in seven languages and 42 additional Intelligence transitions. Scientific line coverage reached 96.00% (6823/7107). [Full regression](regression.md) · [Windows](windows-regression.json)

Both affected exports passed in installed Edge. The observer attributed internal resources to Edge's downloads window. It recorded the intercepted external HTTPS control request. The DARS exports recorded zero external requests during these checks. [Edge observations](edge-exports.json)

Medians of 11 observations per case and version in the same installed Chrome. [Samples](benchmarks.json)

| Operation (UI) | 0.6.1 | 0.6.2 |
| --- | ---: | ---: |
| Area formula | 12.2 ms | 11.8 ms |
| Speed formula | 11.7 ms | 12.2 ms |
| Three-step automation | 36.0 ms | 38.8 ms |

Trained-model inference remains **BLOCKED_EXTERNAL_DEPENDENCY** with formal validation due before 1.0.0. AI starts disabled. The five direct routes retain their 0.6.1 contracts. The target below 100 MB incremental physical RAM, long-duration retention and growth of proofs and intermediate values remain open. Objectives 01–05 retain owner approval. Objectives 07 and 08 have not started. [Pre-release follow-up](../../../ROADMAP.md) · [Accepted provider evidence](../revision-01/intelligence-real-model.json)
