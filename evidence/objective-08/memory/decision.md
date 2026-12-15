# Basic-mode memory decision

[Português brasileiro](decision.pt-BR.md) · [Study](README.md) · [Physical accounting](../performance/README.md) · [Original criterion](../../objective-02/revision-02/memory-debt.md)

**Keep the target open.** The three visible Standard launches with the 1.0.0 review build provide no reproducible path below 100,000,000 incremental bytes on this Windows configuration. A shared-page accounting range and the bracketed machine delta both put the observed footprint above that threshold. Neither isolates the exact incremental cost. This does not establish a universal WebView2 minimum.

The previous 0.9.1 [short series](../../objective-07/revision-01/benchmarks.json) reported 183,492,608 private resident bytes and a +231,768,064-byte system change. In a [short pass on the present setup](../integrated-audit/windows/physical-benchmark.json), 0.9.1 and 1.0.0 measured 185,065,472 and 184,348,672 resident bytes. The corresponding machine changes were +84,271,104 and +278,704,128 bytes. The large difference in system readings despite similar private working sets illustrates why the lower value cannot establish compliance. The [longer individual launches](../performance/single.json) use different windows. No percentage improvement is inferred between these series.

## Options considered

| Choice | Evidence and decision |
| --- | --- |
| Load only the selected module and release inactive workers | Retain. The [adaptive policy](../../../apps/web/src/adaptive.ts) allows one pending job and zero cache entries in ultralight mode. Balanced Standard already released its worker during the first minute. Reducing the timeout alone cannot remove the measured post-exit footprint. |
| Lower memory usage when minimized | Retain the [native request and readback](../../../apps/desktop/src/main.rs) where available. The window returns to the normal target when visible. A minimized measurement cannot qualify a visible session. |
| Reuse Standard history and keep the proof intact | Retain. The [rendering comparison](../performance/standard-render.json) supports lower script cost with a full history. Linear capacity and proof length were stable. No demonstrated RAM saving justifies dropping a proof or approximating its values. |
| Force page trimming, garbage collection or restart the WebView | Reject as a production workaround. Forcing a reading can shift page faults into the next interaction. Destroying a view risks unsaved work. [Controlled collection](renderer.md) is a diagnostic confined to separate test sessions. |
| Disable acceleration or change the web runtime | No system or runtime changes. The GPU process contributed 61,599,744 private resident bytes at the single-launch median. This is neither dedicated video memory nor a guaranteed saving. Disabling acceleration could move work into another process. |
| Use a narrower client | The [existing CLI](../../../docs/cli-sdk.md) already serves nonvisual calculations. It cannot satisfy a desktop UI target. A second native UI would require independent parity, accessibility and offline evidence before a product decision. |

For the next comparison, prioritize native-only observation of an equivalent workload, keep the same worker, proof and rendering checks, and trace retained allocations by process role using synthetic inputs. Separate diagnostic instrumentation from the qualifying runs. Require a repeated reduction against a matched control before changing the product. Preserve the original limits, all interrupted results and the 100 MB target.
