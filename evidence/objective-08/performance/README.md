# Performance of the Windows 1.0.0 candidate

[Português brasileiro](README.pt-BR.md) · [Alternating pairs](candidate.json) · [Individual launches](single.json) · [Historical latency audit](latency.md) · [Long memory study](../memory/README.md)

Commit `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` ran as a Windows x64 release executable on physical hardware with WebView2 158.0.4370.61. The Windows binary was verified before and after use against artifact 16807197979 from run 49385710668. The default viewport in the sequential tests was 1120 × 820 CSS pixels at scale 1. The tests used six pairs of fresh processes with independent WebView2 profiles. Three ran 0.9.1 first and three ran 1.0.0 first. Each process completed a first exact answer, 12 Standard button checks, 12 keyboard checks, then 12 button checks at fourfold CDP CPU slowdown in the ultralight profile.

| Measurement, milliseconds | 0.9.1 median | 1.0.0 median | 1.0.0 p95 | 1.0.0 maximum |
| --- | ---: | ---: | ---: | ---: |
| Launch to checked answer | 458.95 | 486.50 | 520.98 | 520.98 |
| Button, including result assertion | 46.55 | 29.78 | 57.17 | 61.90 |
| Enter, including result assertion | 12.68 | 12.54 | 48.83 | 50.73 |
| Actual button event to DOM | 4.80 | 4.75 | 5.10 | 6.80 |
| Ultralight, 4×, including assertion | 67.12 | 66.60 | 82.08 | 88.62 |

The six starts include process creation, loopback debugging setup, an initial native measurement, filling `0.1+0.2`, clicking and checking `0.3`. The OS cache may be warm. All 216 candidate interactions were under 100 ms. Time quantiles pool individual observations of the same action. The median of the six within-pair changes in button timing was −4.913 ms through the assertion and +0.025 ms from click to canonical result. The [observer experiment](verification.json) shows why changes in the assertion time cannot establish a faster calculation. The slowdown applies to the attached WebView target. It does not reproduce a low-memory computer or guarantee identical throttling in workers, the native host and GPU.

## Core and bounds

Both the [packaged desktop WASM](core.json) and the [local web WASM](core-web.json) ran under Node with the recorded web binding hash. The desktop bytes came from the executable's own Tauri asset origin, and their SHA-256 had to match the hosted receipt before compilation. The two builds have separate digests. Each test used 512 warmup evaluations followed by 8,000 timed calls including JSON parsing. Every exact result and every proof answer was checked after timing. The cases cover a decimal sum, a recurring fraction, precedence, an integer above the safe JavaScript range, division, multiplication, exponentiation and subtraction.

On the embedded asset, the median was 0.006 ms, p95 was 0.009 ms and the maximum was 2.978 ms. On the locally built asset the corresponding times were 0.006, 0.008 and 0.396 ms. No measured operation reached 10 ms. These are warm engine calls without worker messaging or rendering.

## Physical memory and CPU

Three separate launches each used 62 native readings over 61 seconds before launch, while visible after the first checked answer and after exit. The visible scene used balanced Standard with no other active module. Median CPU for the tree over that first minute was 0.820% of one logical processor. Each math worker had exited by the end of the minute. The [30-minute measurements](../memory/README.md) cover a different, settled state.

| Observation | Median bytes | MiB |
| --- | ---: | ---: |
| Visible private working set, tree | 135,245,824 | 128.98 |
| GPU process contribution within that working set | 61,599,744 | 58.75 |
| Visible private commit | 199,454,720 | 190.21 |
| Working sets summed, shared pages can repeat | 462,694,400 | 441.26 |
| Shared commit | 92,868,608 | 88.57 |
| Bracketed change in system physical use | +209,944,576 | +200.22 |
| Proportional accounting at the end, median lower bound | 129,486,848 | 123.49 |
| Proportional accounting at the end, median upper bound | 175,751,168 | 167.61 |

All shareable pages in the final probes reached the Windows sharing-count ceiling of seven. Even the private working set exceeded the 100,000,000-byte target. The observed system changes ranged from +194,332,672 to +212,560,896 bytes. Each initially empty WebView2 test directory ended near 8.10 MB, including browser-managed caches. These sizes do not identify user data. At the end of the minute the process I/O counters had accumulated about 7.8 MB read and 7.0 MB written per launch, including non-file I/O.

System physical use and process memory answer different questions. The ambient difference is the visible median minus the average of the prelaunch and post-close ambient medians. The working-set query cannot establish exclusive ownership of shared pages. The [accounting limits](../memory/protocol.md) apply even when a proportional range is available. The application cannot claim the incremental RAM target from these measurements.

## Reproduction

Use the [historical test prerequisites](latency.md), the reviewed Windows PE files under ignored artifact directories and the generated web WASM and JS binding for the stated source. The local receipt comes from the Windows artifact verification step. Replace each run label with its collector output. Median values use the arithmetic midpoint for even samples, and p95 uses the nearest rank.

```powershell
$env:DARS_RECEIPT = 'artifacts/objective-08/windows-review-16807197979/verified-provenance.json'
node scripts/objective-08/performance/pairs.mjs candidate
node scripts/objective-08/performance/report-pairs.mjs candidate candidate-XXXXXX
node scripts/objective-08/performance/pairs.mjs single
node scripts/objective-08/performance/report-pairs.mjs single single-XXXXXX
node scripts/objective-08/performance/core.mjs desktop
node scripts/objective-08/performance/core.mjs web
```

The [superseded core measurement](preliminary-core-web.json) belongs to a different source commit and is excluded from the candidate summary.
