# Running and replaying version 2 flows

[Português brasileiro](automation.pt-BR.md) · [Flow schema](../../../schemas/automation-flow-v2.schema.json) · [Corrected examples and receipts](automation-after.json)

A reference selects a value from an earlier step. It retains its type, source and uncertainty across lists, field selection, iteration and export. A compound-interest reference to `amount_exact` retains its currency and the financial metric's required comparison context. A `choose` step over two incompatible currencies fails before either branch runs. For a comparison of full financial scenarios, use the `comparison` step with the two original results.

| Version 2 operation | How to specify the operation |
| --- | --- |
| Arithmetic | Supply `left`, `operator` and `right`. Declare the target `unit` for a supported scale conversion such as meters and centimeters. |
| Currency conversion | Use `convert_currency` with `value`, `to`, a positive exact `rate`, ISO `reference_date` and `rate_source`. The proof preserves the rate and the original currency. |
| Comparison | `choose` accepts `eq`, `lt` and `gt`. Supply an optional `indeterminate` branch with the same result identifier as the other branches. Without it, an undecidable comparison ends the run with an explicit error. Equality also accepts a nonnegative absolute `tolerance`. |
| Use a displayed number as a new literal | `extract_scalar` requires a `value` and a written `purpose`. Its trace records the source, unit and uncertainty of the original value. The new scalar represents the displayed number. |

The version 2 proof keeps the exported plain outputs and a second object, `values`, keyed by JSON Pointer. For example, `/squares/0` identifies the first value in the output named `squares`. The engine proof on the squaring step can report exact arithmetic over its supplied representative. The corresponding transferred value can still report an interval for the original quantity. The decision trace contains the operands, relation, tolerance when supplied, and outcome. Replaying a saved version 2 calculation checks outputs, trace, source hashes and transferred values.

A version 1 saved proof opens with its recorded outputs available for inspection. Choose **Prepare a version 2 copy** to enable a fresh calculation. For a standalone version 1 flow, the editor describes the new semantics before the Run action. Programmatic execution requires explicit migration. In the statistical histogram, plotted counts in version 2 preserve their native integer representation from Data Lab. Version 1 returned the same frequencies as decimal strings.

The audit exercised the resource limits using a 24,576-byte allowance. Requests that exceeded the wire-input or expanded-annotation budget stopped before starting a worker. A smaller flow then completed in the same session. A Data Lab date passed to its calendar operation retained its source hash and ISO date. The seeded simulation's quantiles fed descriptive statistics. Combining a quantile and the variance of the same run was rejected. [Controlled checks](automation-after.json) · [Verifier](../../../scripts/verify-automation-flows.mjs)
