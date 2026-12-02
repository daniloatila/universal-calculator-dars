# Reproducing the dimensional correction

[Português brasileiro](reproduction.pt-BR.md)

Use the retained 0.6.1 production web distribution or reproduce a build that matches its published fingerprint. The original source is `bec5cc65086d28dc9dada2f8c76aefb11fc79e0d`. All 111 files of the original distribution contribute to SHA-256 `1cc76bae7026736c653ca6f5ecec117af4cb0947ddbe119a5cf2ab7ac8d563d9`. The reproducer checks this fingerprint before serving those files on numeric loopback. [Published fingerprint](../revision-01/browser.json)

From the repository root, use the pinned project dependencies and the installed Chrome channel. Set `$previousDist` and `$currentDist` to separate 0.6.1 and 0.6.2 production directories. Set `$source` to the complete implementation SHA from the current report. The first two commands write fresh receipts in the same directory. The performance script reads the published fingerprints from its directory. Its last argument controls where to write a fresh benchmark.

```powershell
$env:DARS_BROWSER_CHANNEL='chrome'
$out='artifacts/objective-06/revision-02/reproduction'
node scripts/reproduce-flow-dimensions.mjs before $previousDist bec5cc65086d28dc9dada2f8c76aefb11fc79e0d "$out/dimensions-before.json"
node scripts/reproduce-flow-dimensions.mjs after $currentDist $source "$out/dimensions-after.json"
node evidence/objective-06/revision-02/benchmark-dimensions.mjs $previousDist $currentDist "$out/benchmarks.json"
node scripts/verify-automation-flows.mjs "$out/automation.json"
node evidence/objective-06/revision-02/verify-chained-dimensions.mjs $currentDist $out
```

The reproducer uses four one-step definitions in the real Automation Studio editor. It saves the displayed status and the complete exported proof from each run. The first pair squares 5 m/s with a requested target of either `m^2/s^2` or `m/s^2`. The second divides 6 m by 2 m/s and requests either `s` or `1/s`. These independent expectations follow from the exponents of length and time. A rejected one-step flow still charges one statement to its operation budget. The two instrumented rejection cases in the automation verifier also count calls to the worker session.

| Requested result | 0.6.1 | 0.6.2 |
| --- | --- | --- |
| Square as `m^2/s^2` | `unit` | 25 |
| Square as `m/s^2` | 25 | `unit` |
| Division as `s` | `unit` | 3 |
| Division as `1/s` | 3 | `unit` |

The corrected run reopens both original v2 proofs that carried wrong units. The UI shows the original outputs and requires an explicit new working copy before recalculation. The same incorrect target then produces the `unit` error. A new v3 proof identifies the corrected execution. A plain v2 definition opens for review and warns that a new run uses the 0.6.2 dimensional rules. [Original exported proofs](dimensions-before.json) · [Corrected proofs and imports](dimensions-after.json) · [Test driver](../../../scripts/verify-flow-dimensions-ui.mjs) · [Benchmark samples](benchmarks.json)

The intermediate 0.6.2 source `38b763b` exposed two follow-up cases. After adding quantities into a reordered compound target, the result could not be added or compared to a literal with that same target. A converted speed showed the same problem. Six original receipts are paired with the final results. The same replay driver opens two authentic Formula Studio receipts exported by 0.6.1 and checks their stored Rust proofs. The currency-rate formula recalculates under the current rules. The historical Celsius exponent alias remains read-only. [Intermediate receipts](intermediate-chained-before.json) · [Final receipts](chained-after.json) · [Formula history](formula-history.json)
