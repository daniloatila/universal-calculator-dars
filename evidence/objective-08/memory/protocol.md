# Windows memory study design

[Português brasileiro](protocol.pt-BR.md) · [Original debt and decision rules](../../objective-02/revision-02/memory-debt.md) · [Collection script](../../../scripts/objective-08/performance/sustained.mjs) · [Reduction rules](../../../scripts/objective-08/performance/protocol.mjs)

## Before collecting the candidate

Two successive cohorts use nine independent desktop processes each. The first uses nine newly created WebView2 data directories. The next starts new processes with the corresponding nine warmed directories. Each cohort interleaves three controls, three basic Standard sessions and three mixed sessions. All use auto profile selection, default settings and English output. The host places the windows diagonally so each has an exposed corner. It verifies that no process tree overlaps another before starting. The same Windows installation, machine load and OS caches are shared across participants. A measurement of system memory for that cohort cannot be divided by nine to infer the cost of one calculator.

Every process first checks `0.1+0.2` against `0.3`. The test captures initial process values, uses one common minimize/restore transition, waits 15 seconds and measures six unloaded windows. Each five-second window contains six Windows readings nominally one second apart. Every subsequent phase uses the same sampling schedule.

### Fixed batch, 20 cycles per process

1. The **control** keeps its first answer. It incurs the same lifecycle actions and proof and diagnostics reads without further math.
2. **Standard** checks `17*3` and `27*3` against 51 and 81. Distinct successive answers prevent stale result checks. The temporary history is expected to reach its 32-entry limit.
3. **Mixed** computes a Graph Lab surface, verifies a grid point against `sin(x)*cos(y)` within 1e-12, confirms a canvas draw, then imports synthetic JSON into Data Lab. The 1,024 values run from 1 to 1,024 and must sum to 524,800 in the decimal column. The worker must exit after each tool. Standard then performs the same two checks as the basic group.

The batch verifies the Standard proof presentation and samples the reported WASM capacity. Measurements follow in this order, with one window per phase.

| Phase | Held state |
| --- | --- |
| loaded | Standard active with the checked output |
| idle | Same visible state, no further input |
| minimized | Original native window iconic, host flag set, Standard suspended, no calculator worker |
| restored | Native window visible, module active, same canonical answer and history count |

The test uses native operations scoped to the process and its original window handle. Re-querying the main window while minimized can select a secondary handle. The WebView document can also report visible while the Windows host is iconic. Both observations are retained separately from the native flag. The mixed workload runs the same application handlers through DOM clicks. It is a memory workload. Use the [sequential timing experiments](../performance/latency.md) for user interaction time.

The final unloaded interval has 122 Windows-only readings at a nominal 15 seconds apart, over 30 real minutes without UI probes or activity injection. A final visible measurement checks workers and process state. Each process exits normally and the sampler checks that its tree is empty. The desktop remains unlaunched for 62 samples at one second spacing before and after the cohort. Short calibration runs use the separate `pilot` mode. They cannot enter the study report.

## Decisions fixed before the workload

For each memory counter and group, calculate the median per pre-load control window. Across all 54 unloaded window medians, use the greater of 5 MiB (5,242,880 bytes) and three times their median absolute deviation. Persist the tolerance before the first cycle. Check sensitivity separately using the three simultaneous control replicas and their three matched five-cycle windows for each phase. Also repeat the test after centering each process tree's baseline readings to isolate within-session variation. The primary rule stays fixed.

The superseded preliminary build used only the centered pre-load tolerance. The definitive protocol keeps that calculation as a secondary check and uses the unadjusted medians for the primary test, in direct accordance with the original debt record. The collector calculates all primary thresholds before loading each definitive cohort. If a short-lived helper exits during sampling, retain the failed capture and retry immediately. The definitive series requires six complete samples per phase.

* **Recovery** means the final visible idle median is no more than the stabilized pre-load median plus tolerance. Above that threshold, report retention through the observation interval.
* **Bounded variation** means the three phase medians, for cycles 6–10, 11–15 and 16–20, span no more than the tolerance. Pool all 30 readings for each phase and window.
* **Sustained growth** needs strictly increasing medians with the last exceeding the first beyond tolerance, in all three equivalent sessions for the same counter and phase. A nonmonotone range outside tolerance remains inconclusive.
* **Leak attribution** needs allocation or resource tracing that identifies a retained object or resource and a reproducible correction. These counter-based observations alone cannot establish that cause.

## What the counters cover

Private working set, private commit, total working set and shared commit are independent Windows observations. Summing total working sets can count shared pages more than once. The working-set query collects only page metadata. The [Windows sharing field](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-psapi_working_set_block) saturates at seven. For those entries the proportional share is bounded between zero and one seventh of the recorded bytes. The lower and upper estimates describe a possible proportional accounting. They do not reveal which shared pages would disappear without the application. The individual-launch experiment also brackets system physical use with pre- and post-launch controls.

The runtime readings cover renderer heap usage, backing storage, DOM counts, Standard linear WASM capacity, temporary history size, displayed proof text and serialized tool result sizes. They do not add to the Windows process counters. File sizes describe a test profile including browser caches. Windows process I/O counts can include IPC. GPU process memory is separate from video RAM. The CDP graphics query records the renderer backend and acceleration status. Each cycle checks the canvas and the worker exit after a tool. No personal data, heap dump, model, external API or forced garbage collection is used.

## Reproduce

Use the same Windows, Node, PowerShell, PE receipt and dependency prerequisites as the [timing test](../performance/latency.md). The collector requires a verified Objective 08 Windows executable and opens nine test windows. Keep those windows available. Substitute the private run identifier printed by the collector.

```powershell
$env:DARS_RECEIPT = 'artifacts/objective-08/windows-review-16807197979/verified-provenance.json'
node --test scripts/objective-08/performance/protocol.test.mjs
node scripts/objective-08/performance/sustained.mjs study
node scripts/objective-08/performance/report-memory.mjs sustained-XXXXXX
```

The private directory under `artifacts/objective-08/performance/` contains the raw observations. Creating an empty file called `STOP` in the current run directory requests a safe interruption at the next checkpoint. Incomplete runs are ineligible for the report.

The independent observer can run in a second PowerShell session after each cohort has written its launch file. It validates the process path and creation time before holding an observation handle. It records heartbeats and exit codes and stops when the hosts exit or its observation period expires.

```powershell
pwsh -NoProfile -File scripts/objective-08/performance/witness.ps1 -RunLabel sustained-XXXXXX -Cohort fresh
pwsh -NoProfile -File scripts/objective-08/performance/witness.ps1 -RunLabel sustained-XXXXXX -Cohort warm
```

## Follow-up on the warmed renderer

The supplemental experiment runs separately after the qualified collection. It uses six more isolated profiles, prewarmed with a complete mixed batch. For each profile it launches a new Windows process, uses the same graph, JSON and two Standard answers, then runs 40 shorter minimize/restore cycles. The abbreviated timings and deliberate collections exclude these records from the primary test.

At cycles 20 and 40, all participants must first finish worker activity. Slots 1, 4 and 5 then receive one explicit V8 collection request each. Slots 2, 3 and 6 spend the same interval without a collection request. Browser-managed collections can still occur in either arm. The observer checks connected DOM nodes, total CDP nodes, document and window event subscriptions, renderer private commit, JavaScript heap, backing storage, proof text and the 32-entry history cap. The listener queries use a separate CDP session. They release the diagnostic object group and detach the session. The probe then drops the full monitoring connection, reattaches to the same process and document, and requests one final collection in both groups. It verifies the document time origin, result and history after reconnection. No heap snapshot is taken.

The following observations guide interpretation.

* A drop after a requested collection while history and results remain unchanged identifies reclaimable objects. This alone cannot identify their original owner.
* A drop confined to disconnecting the observer is consistent with debugger retention. A change after both detachment and collection cannot distinguish those causes without more evidence.
* Repeated post-collection growth in reachable DOM, active listeners or heap beyond the history cap would justify object-level tracing. A committed process footprint can remain elevated after objects disappear. The working-set and commit observations remain separate from the object counts.

```powershell
$env:DARS_RECEIPT = 'artifacts/objective-08/windows-review-16807197979/verified-provenance.json'
node scripts/objective-08/performance/sustained.mjs renderer
node scripts/objective-08/performance/renderer.mjs report renderer-XXXXXX
```

An additional crossover isolates the observer connection. Six new warmed sessions perform 20 abbreviated mixed cycles and all receive a collection. Only slots 1, 4 and 5 reconnect before a second common collection. Slots 2, 3 and 6 keep their original connection until the next step, when only those three reconnect before a third common collection. A fall confined to the reconnected participants, followed by convergence when the other three reconnect, is evidence for a connection-dependent effect. This design cannot identify a specific protocol object as the owner.

```powershell
node scripts/objective-08/performance/sustained.mjs renderer candidate observer
node scripts/objective-08/performance/renderer.mjs report renderer-XXXXXX
```

## Retained interruptions

* The [superseded preliminary build](preliminary.json) at `22526c69` completed all 20 cycles per slot. A short-lived WebView2 helper could not be read in the fourth loaded sample of cycle 6, slot 3. The tree query returned Windows error 87. The remaining five complete observations describe that phase. All nine process trees were visible for 67 unloaded readings and absent for the next 55. Their disappearance falls between approximately 17:33:16 and 17:33:31 in São Paulo on December 14, 2026. An independent installer exercise ended during this interval. The available measurements cannot establish causality. No final runtime reading or exit code was captured. This build has no warmed pass and contributes no recovery finding.
* The [first attempt](attempt-01.json) on `11c8cfcc` completed 18 cycles per slot. On cycle 19 the first multiplication did not produce its expected value of 51 within five seconds. The output showed the initial zero without the canonical attribute. The direct DOM dispatch did not record whether the button was enabled. After switching modules, the input can accept a draft before the worker is ready, and a disabled button ignores a DOM click. The observer confirmed all nine hosts exited with code zero during cleanup. The repeat checks the input and enabled state, records any readiness wait, dispatches once and requires the exact canonical answer. Neither interruption contributes samples to the final results.
