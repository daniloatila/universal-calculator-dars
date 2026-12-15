# Renderer memory and the monitoring connection

[Português brasileiro](renderer.pt-BR.md) · [Study criteria](protocol.md) · [Forty-cycle experiment](renderer.json) · [Observer crossover](observer.json)

**The monitoring connection affected object retention.** The extra population of DOM nodes and listeners fell after the original Playwright connection was dropped and the renderer collected garbage. The native process and document stayed the same. Renderer commit remained elevated. These experiments cannot attribute all of that commit to the observer or establish a product memory leak.

Both experiments ran the Windows executable from commit `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` with WebView2 158.0.4370.61. They followed the [qualified study](README.md) and used new test processes, warmed profiles and shorter mixed cycles. The explicit V8 garbage collection requests occurred only in these diagnostics. None of their data enter the 30-minute study.

## Twenty and forty cycles

Six sessions completed 40 cycles each. Three received collection requests at cycles 20 and 40 while the original monitoring connection remained open. The other three spent the same interval without a request. After 20 cycles, all six showed 17,571 total DOM nodes and 600 attached nodes. A requested collection at that point did not reduce the total.

After 40 cycles and the second intervention, the three treated sessions reported 33,691 total nodes each. The other three reported 34,029–34,641. All six retained 600 attached nodes. The collector disconnected and reattached to each host, verified the document time origin, then requested collection in all six. Counts converged to 1,451 nodes and 275 JavaScript listeners per session. Renderer private commit ranged from 44.87–48.27 MB before repeated load and 86.33–90.37 MB after that last collection. Committed bytes and live objects have different lifetimes.

## Controlling for another collection

The follow-up used six more warmed sessions and 20 cycles each. Both groups received every collection request. Only the timing of the observer reconnection differed. Values are total nodes and JavaScript listeners reported per session. All three members of each group agreed at each tabulated point.

| After a common collection | Slots 1, 4 and 5 | Slots 2, 3 and 6 |
| --- | ---: | ---: |
| Original connections | 17,571 / 1,375 | 17,571 / 1,375 |
| First group reconnected | 1,451 / 275 | 17,571 / 1,375 |
| Second group also reconnected | 1,451 / 275 | 1,451 / 275 |

Another collection on the original connection left the counts unchanged. Dropping the original connection before collection reduced the measured population by 16,120 nodes and 1,100 listeners per session. Heap in use after both groups reconnected was 7.35–7.40 MB. Renderer private commit still ranged from 81.61 to 90.64 MB, above the initial 44.70–48.08 MB. The experiment separates the connection-dependent object population from the remaining process footprint. Pinpointing its owner within WebView2, Playwright or the application would require additional allocation evidence.

## Checks against loss of calculator state

Across both experiments, connected DOM nodes remained at 600 after reaching the history cap. Listener queries reported 195 subscriptions for the document tree and 19 for the window. Their diagnostic CDP sessions released the named object group and detached after each query. Standard retained the checked answer of 81 and 32 history entries. Across 360 additional batches the displayed proof was 468 UTF-8 bytes, linear WASM capacity was 1,179,648 bytes, each surface result was 8,828 bytes and each Data Lab result was 781 bytes. No observed worker or process remained after closing. No production setting was changed to force collection, reload the document or clear calculator history.
