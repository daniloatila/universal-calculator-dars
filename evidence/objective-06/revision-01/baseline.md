# Automation transfer cases on the audited 0.6.0 build

[Português brasileiro](baseline.pt-BR.md) · [Original flow documents and exported proofs](baseline-flows.json)

On December 2, 2026, Microsoft Edge 158.0.4370.45 ran the two synthetic flows through the Automation Studio editor. All 110 production files matched the asset set previously recorded for source `9ca50cffaa31ab71867809c473968f3fcd46368d`. The test observed zero requests outside the local application origin. [Historical build identity](../integrated-audit/browser.json)

| Operation in 0.6.0 | Observed result |
| --- | --- |
| Compound 100 BRL and 100 USD separately at 10% for one period | Both `amount_exact` fields contained `110`. |
| Generic addition and subtraction of those two fields | The results were `220` and `0`. |
| Generic equality, greater-than and less-than | The decisions were true, false and false respectively. |
| Scenario Comparator on the original compound-interest receipts | Incompatible, with `currency_mismatch` and no numeric difference. |
| Standard square root of 2 | The displayed result was `1.41421356237309504880169`, with a certified absolute error of `5e-24`. |
| Square of the transferred result | The next engine proof reported an exact rational slightly above 2. The equality branch returned false, and the greater-than branch returned true. |

The square of the decimal representative is `20000000000000000000000036084798954427049468561/10000000000000000000000000000000000000000000000`. This is the correct result for that literal. The preceding calculation had produced a certified approximation of a different quantity, whose mathematical square is 2. The generic transfer dropped that distinction. Likewise, accessing a numeric field of a financial result dropped its currency before the next operator received it.

Point the reproduction script at a retained copy of the original `apps/web/dist` directory. It verifies the complete asset digest before starting the local browser. The optional second argument saves new UI receipts. [Reproduction script](../../../scripts/reproduce-flow-060.mjs)
