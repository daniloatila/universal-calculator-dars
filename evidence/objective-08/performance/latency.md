# Why the Standard timing changed

[Português brasileiro](latency.pt-BR.md) · [Six paired runs](history.json) · [Independent observer crossover](verification.json)

The [previous review](../../objective-07/revision-01/REPORT.md) measured 26.8 and 44.6 ms from automated input through text verification. We reproduced a slower end-to-end test for 0.9.1. The extra wait concentrated in Playwright's confirmation of a result that the app had usually already displayed in the DOM.

## Comparison

On Windows x64 with WebView2 158.0.4370.61, each pair opened one release binary at a time with a new profile, in alternating AB and BA order. The runs used the same 1120 × 820 CSS pixel viewport at device scale 1, default balanced profile, language, exact checks, binary hashes and setup. A was 0.9.0 from `50deaefb61cffbbd3b0a7f8369765798c5b0eda7`. B was 0.9.1 from `d77e0da44f206489232efefea62de1b4d0d1a820`. Each launch included an exact first result, 12 multiplications by three through the Calculate button and 12 through Enter. Times are medians in milliseconds except where marked p95. Phase medians need not add up.

| Observation | 0.9.0 | 0.9.1 |
| --- | ---: | ---: |
| Launch to verified first result, six starts per build | 497.90 | 497.88 |
| Median of six session medians, original aggregation | 26.15 | 47.12 |
| All 72 button interactions per build | 29.25 | 47.09 |
| Button interactions at p95 | 55.74 | 62.01 |
| Actual click event to canonical result attribute | 4.70 | 4.80 |
| Event to first animation callback after the result | 10.40 | 10.60 |
| All 72 Enter interactions per build | 15.42 | 13.67 |

The median within-pair change was +16.198 ms in overall interaction time and +16.091 ms in the text assertion. The event-to-DOM change was +0.175 ms. The callback is an opportunity to render. It cannot measure monitor presentation. Each event value was checked against its own expected answer. The process-level checks also confirmed an unsupported external package for the updater on both builds. These binaries do not exercise network scheduling against a signed release.

## Changing only the observer

Playwright 1.65.1 can retry an assertion after a short delay when the first read races the result. The installed `playwright-core` implements that path in `Frame.expect` and `retryWithProgressAndBackoff`, with 20 ms as the first nonzero interval. We started 12 more independent sessions, alternated build order again and alternated the observation method on consecutive results. Both methods checked identical expected display strings. The second read the result directly and listened for changes only while the expected text was absent.

| Build | Observation | Total p50 (ms) | Total p95 (ms) | Verification taking at least 20 ms |
| --- | --- | ---: | ---: | ---: |
| 0.9.0 | Playwright text assertion | 30.08 | 57.10 | 24/72 |
| 0.9.1 | Playwright text assertion | 50.43 | 57.27 | 45/72 |
| 0.9.0 | Direct read and MutationObserver | 31.37 | 44.12 | 3/72 |
| 0.9.1 | Direct read and MutationObserver | 26.15 | 41.69 | 1/72 |

The direction of the difference changed with the verification method. The data support a timing interaction with the test harness. They cannot isolate why the first read missed the update more often on 0.9.1, or attribute it to the scheduler. Standard, its worker and the calculation engine had no source changes between these builds. Foreground status varied with Windows focus in the first experiment. The window was in front during every visible baseline sample for three A and four B sessions. The median event-to-DOM time stayed between 4.65 and 4.85 ms when split by foreground status. Sessions share a physical system and OS caches. Events within a session are repeated observations.

## Reproduction

Use PowerShell 7, the installed web lockfile dependencies, Node 24, the two reviewed Windows PE files and their [A](../../objective-07/windows/hosted-executable.json) and [B](../../objective-07/revision-01/windows/hosted-executable.json) receipts. Run from the repository root with an interactive Windows session. The scripts open real windows, use temporary profiles and attach to each WebView2 through its ephemeral loopback debugging port. Replace the local labels with the unique output reported by each collector. Raw observations and profile folders stay under ignored `artifacts/objective-08/performance/`. Published results omit paths, process IDs and profile contents.

```powershell
node scripts/objective-08/performance/pairs.mjs history
node scripts/objective-08/performance/report-pairs.mjs history history-XXXXXX
node scripts/objective-08/performance/verification.mjs
node scripts/objective-08/performance/verification.mjs verification-XXXXXX
```
