# Windows memory results for the 1.0.0 candidate

[Português brasileiro](README.pt-BR.md) · [Protocol and interrupted attempts](protocol.md) · [Decision data](retention.json) · [Fresh profiles](fresh.json) · [Warmed profiles](warm.json)

[Incremental RAM decision](decision.md) · [Renderer and observer controls](renderer.md) · [One-process measurements](../performance/README.md)

**Memory debt stays open.** On commit `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8`, three independent warmed mixed sessions met the sustained-growth rule during load. Private commit also met it after restoration. Waiting for 30 minutes left private commit above the stabilized level in all six mixed sessions. Windows process counters alone cannot confirm an object leak.

## What ran

The checked Windows x64 executable came from run 49385710668, artifact 16807197979, SHA-256 `62a396db0c3dc0b5123ad083db2ce3f729b5832fbbd030a16cb85f45568626f9`. Each of the 18 processes completed 20 cycles and a real unloaded period of at least 1,815 seconds. All 360 minimizations suspended Standard and left no math worker. All 360 restorations preserved the answer and history. Five warmed mixed dispatches encountered a disabled Calculate button on the first probe. The collector waited for readiness before submitting. It verified all 480 Standard batch answers, 120 surfaces and 120 exact Data Lab sums. All 762 observed workers closed. Both the test harness and an independent observer recorded exit code zero on every host, and no observed descendant remained. None of the 11,736 primary process-tree readings required a missing counter substitution.

Windows and WebView2 disagreed about visibility in all 360 minimized observations. The native window was iconic while the document still reported visible. The host bridge and lifecycle state both correctly reflected minimization. The final quiet intervals used 122 native observations per session without UI calls. CPU per process tree was 0.023–0.050% of one logical processor in those intervals. Usage can differ immediately after input.

## Recovery and retention

Numbers below are the change from the stabilized visible baseline to the final visible idle median, in decimal MB. Each group lists its three independent sessions in replica order. A negative difference means a lower final reading. Recovery uses each counter's threshold stored before the workload.

| Profiles and workload | Private commit changes | Private resident changes | Recovered commit / resident |
| --- | --- | --- | --- |
| Fresh control | +6.62, +3.34, +4.92 | −4.70, −7.75, −5.89 | 2/3 · 3/3 |
| Fresh Standard | +14.56, +16.06, −10.31 | +11.67, +14.26, −11.86 | 1/3 · 1/3 |
| Fresh mixed | +59.62, +48.73, +18.22 | +34.74, +40.58, −5.51 | 0/3 · 1/3 |
| Warm control | +6.73, −1.32, +5.24 | −6.79, −3.70, +2.84 | 2/3 · 3/3 |
| Warm Standard | +18.05, +15.63, +13.41 | +13.46, −0.23, +1.14 | 0/3 · 2/3 |
| Warm mixed | +34.02, +20.66, +55.60 | +9.61, −2.86, +33.99 | 0/3 · 1/3 |

The controls themselves retain some commit after opening diagnostics, rendering the proof and cycling workers. Basic Standard history grew to 32 entries, while the control held one. The history cap held through cycle 20. The single-launch measurements address the separate 100,000,000-byte physical target. Simultaneous sessions share OS caches and system pressure.

## Locating the repeated growth

Across cycles 6–10, 11–15 and 16–20, the warmed mixed tree's private commit rose in each replica. Loaded growth from first to last window was 13.07, 10.50 and 7.71 MB. Restored growth was 15.91, 11.65 and 12.74 MB. Both exceed the 5 MiB primary tolerance and the respective simultaneous-control thresholds of 5.24 and 8.27 decimal MB. Private and total working sets also showed repeated growth under load. In each case the helpers repeated the pattern and the native host did not. The three-replica rule did not trigger for the fresh tree, either control or either Standard workload. A phase without a repeat can still contain variable or retained memory.

| Mixed replica | Loaded renderer commit, fresh (MB) | Loaded renderer commit, warm (MB) |
| --- | --- | --- |
| 1 | 75.05 → 79.74 → 82.20 | 75.32 → 80.84 → 84.14 |
| 2 | 76.73 → 81.53 → 84.37 | 74.76 → 78.88 → 82.29 |
| 3 | 75.48 → 79.96 → 81.72 | 74.92 → 79.88 → 80.79 |

Renderer commit after the quiet period was 27.05–30.26 MB above baseline across the six mixed sessions. GPU process commit ranged from −9.65 to +31.43 MB relative to baseline. The Intel Direct3D 11 backend reported accelerated compositing, rasterization and canvas. Windows performance counter discovery returned `0xc0000bc8`. These results cannot quantify engine utilization or VRAM. They locate the allocation footprint by process.

The Standard worker's linear memory during the Standard and mixed batches was 1,179,648 bytes. Displayed proof text stayed at 468 UTF-8 bytes. Each 14,254-byte synthetic JSON file produced a 781-byte canonical Data Lab result. Each surface result used 8,828 bytes, and each mixed batch returned to Standard without a canvas. No increase appeared in those specific sizes. Worker release and bounded payload size do not demonstrate reclamation of every native buffer. For the warmed mixed sessions, renderer heap in use after idle was about 9.3–10.1 MB, with 17,904–17,921 DOM nodes and 1,677–1,907 listeners reported by CDP. The [separate renderer diagnostic](renderer.md) checks how much of this population is reclaimable.
