# Regression of the 0.9.0 development candidate

[Português brasileiro](regression.pt-BR.md) · [Machine-readable test ledger](tests.json)

Installed Chrome 158.0.8127.108 passed all 272 cases on `50deaef`. Their file-and-title identities matched the 272 previous cases. The run recorded zero failed, skipped or flaky results. Node passed 123 tests. [Local receipt](integrated-audit/browser.json) · [Previous suite](../objective-06/revision-02/browser.json)

The local browser and CLI checks used two source revisions. The browser and format checks ran on `50deaef`. The CLI and all three SDK archives were built on `b7dcb5d`. The two revisions differ only in the `smoke.py` distribution probe. Chrome installed the npm tarball with SHA-256 prefix `a31c2b18de92` offline and verified its 45 runtime files and lazy engines. Both Rust archives contain serde_json 1.0.157. [SDK](sdk/verification.json) · [CLI](cli/verification.json) · [RustSec](supply-chain/audit.json)

## Inherited checks

The approved 0.2.2 ledger contains 602 positions in ten suites. The 0.9.0 ledger identifies the current command or run for each suite. Windows Chrome and Node cases in this table also belong to their larger suites. [Original ledger](../objective-02/revision-02/tests.json) · [Suite definitions](../objective-03/regression.md) · [Current mapping](tests.json)

| Baseline suite | Positions | Candidate evidence |
| --- | ---: | --- |
| Standard and structured Rust | 16 | 10 Standard and 6 structured-value tests |
| Standard CLI oracle | 157 | Python Fraction/Decimal reference |
| Structured WASM oracle | 291 | Independent Python reference, 180-digit precision |
| Standard CLI/WASM parity | 20 | Native and WASM return matching results |
| Node | 57 | Included in 123 passing Node tests |
| Windows Chrome | 27 | Included in 272 passing browser tests |
| Web offline and lazy locales | 10 | Production offline harness |
| Packaged Windows WebView2 | 17 | 17 passed on the exact hosted executable in local Windows WebView2 |
| Windows credentials | 2 | Bounded inputs and disposable OS credential round trip |
| Windows native capabilities | 5 | Sensor payloads, unavailable counters, idle/battery state and local origin |

All 602 baseline positions have source-specific records in the ledger. The current revision `50deaef` verifies 602 positions. The 17 WebView2 cases passed on the hosted executable `5cdb3289824b` from `50deaef`. It exposed 25 modules and processed five financial and seven scientific examples offline. The upgrade rehearsal checked six documents, the OLED preference and a synthetic credential. [WebView2](windows/physical-regression.json) · [NSIS](updater/physical-upgrade.json) · [c1685da](tests-c1685da.json)

## Mathematics, finance and data

| Approved suite | Expected checks |
| --- | ---: |
| Advanced mathematics, independent / CLI–WASM | 2,355 / 305 |
| Finance, independent cases | 577 |
| Financial scenario comparisons, independent / CLI–WASM / proof replays | 84 / 84 / 79 |
| Simulation chunk replays | 36 |
| Data Lab corrective groups / CLI–WASM comparisons | 23 / 31 |
| Hosted Chromium / inherited Node tests | 272 / 122 |

The Ubuntu verifier at `50deaef` reproduced every numerical count in the table, passed 272 Chromium tests and passed 123 Node tests. The CLI verified SIGINT and the SDK passed after offline installation of the npm tarball. The CI receipt records each job's conclusion. The archived `c1685da` receipt preserves the preceding run. [Ubuntu](integrated-audit/regression.json) · [CI](integrated-audit/source-ci.json) · [c1685da](integrated-audit/regression-c1685da.json)

The local candidate reproduced 306 financial field projections across 108 valid recipes, verified 17 valid dimensional plans and rejected all 13 invalid plans. The dimensional oracle changes only its expected engine version. Calculation Proof import tests retained the original stored proof from 0.6.1 and the historical pre-correction dimensional result. Data Lab explicitly migrated a v1 record with original and replayed hashes checked. The CLI returned `historical_record` for a previous engine and `proof_mismatch` for a modified current proof. [Financial and dimensional oracles](integrated-audit/current-formats.json) · [Browser case identities](tests.json) · [CLI](cli/verification.json)

## Languages, offline work and recovery

The 25 modules covered all 42 directed transitions among seven languages. The 1,050 comparisons comprise 420 mathematical, 210 financial, 294 scientific and 126 productivity comparisons. The Intelligence panel exercised the same 42 transitions separately. All 420 canonical mathematical inputs and results matched the historical reference. The current finance and science tests compare proofs across languages. The productivity checks validate the formula, workflow or notebook record and compare the module membership with the earlier matrix. [Browser receipt](integrated-audit/browser.json) · [Comparison method](../objective-06/revision-01/collect-browser.py)

All five financial examples and seven scientific examples ran offline. Finance, business, statistics and science automation completed and replayed their recorded histories. A hung production worker reached its deadline, terminated and allowed another calculation in the same tab. [Browser and automation](integrated-audit/browser.json) · [Seven offline module proof digests](tests.json) · [Worker regression](../../apps/web/tests/worker.spec.ts)

## Coverage and distribution

The Ubuntu LLVM workload at `50deaef` covered 6,823/7,107 (96.00%) scientific lines and 6,068/6,239 (97.26%) financial lines. The approved scientific baseline covered 6,823/7,107 (96.00%), including Optimization at 906/967 (93.69%). The 0.4.1 finance suite covered 6,038/6,208 (97.26%). The expanded financial workload below compares the instrumented lines and the cases that exercise them. [Current coverage](integrated-audit/regression.json) · [0.6.2](../objective-06/revision-02/coverage.json) · [0.4.1](../objective-04/revision-01/coverage.json)

A pair of Windows replays reproduced the Ubuntu per-file totals. The two snapshots shared 6,128 unique instrumented source coordinates, and all 5,972 previously covered coordinates remained covered. LLVM counts overlapping function records in its file totals, so the unique-coordinate count is smaller. All 31 additional instrumented lines occur in `finance/mod.rs`. The original workload covered two of them. Adding the existing transfer audit (110 requests, 108 valid, 306 scalar projections) reached another 28 and brought local financial coverage to 6,068/6,239 (97.2592%). Ubuntu then repeated the expanded workload at `107939e` and also covered 6,068/6,239 (97.26%), with matching counts in all 12 financial files. The remaining new line returns `ResourceBudget` at line 163. [Coordinate comparison and workloads](integrated-audit/finance-coverage-comparison.json)

The four local browser engines exercised two-version updates, failed-asset recovery, export and offline financial calculations. Chrome also installed and launched the PWA. An additional nine-case Chrome run exercised the exact Linux-built Pages artifact with the prior Windows-built generation. On the live origin the development workflow completed, 21 × 2 returned 42, and the service worker SHA-256 matched the published artifact. The native updater report covers 34 scenarios with their individual methods and limits. The SDK receipt covers offline npm installation, runtime integrity, external hosts, development and production bundling. [Web/PWA](web-pwa/) · [Public deployment](web-pwa/public-publish.json) · [Live browser](web-pwa/public-demo.json) · [Updater](updater/tests.json) · [SDK](sdk/verification.json) · [Security](security.md)
