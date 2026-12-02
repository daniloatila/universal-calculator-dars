# Value transfer between engines

[Português brasileiro](value-contract.pt-BR.md) · [Uncertainty and decisions](precision-propagation.md)

A calculation produces an ordinary schema-1 Calculation Proof. A value transferred from that calculation also has a typed, version-1 record. The transfer record identifies the source proof and field. It can be inspected or exported with a workflow trace. A historical record stays unverified until an authorized engine replay.

| Field | Meaning |
| --- | --- |
| `canonical`, `display` | The representative used for arithmetic and the source presentation. Integers, decimals and fractions travel as text. Exact rational coefficients use bounded integers for comparisons. The Rust engine produces the reported arithmetic result. |
| `kind`, `unit`, `dimension` | A scalar, dimensioned quantity, currency amount, financial metric, statistic or opaque projection. An opaque field remains inspectable and cannot enter generic arithmetic. |
| `context`, `required` | Financial metric identity, calculation basis, currency, periodicity, horizon, reference date and other applicable assumptions. For a statistic these fields identify its nature and measure. Missing required context prevents a generic comparison. |
| `exactness`, `interval`, `precision`, `tolerance`, `errorEstimate`, `limitation` | Source accuracy and the evidence for a derived value. An interval stores rational lower and upper endpoints. Approximate values can have no certified interval. |
| `provenance` | Source identifier and path, immediate parent identifiers and the type of transformation. Engine projections also record the engine module, operation, version and algorithm. The source locale is retained when the proof declares it. The surrounding trace preserves the original calculation and its inputs. |

[Interchange schema](../../../schemas/transfer-value-v1.schema.json)

## Reading and projecting a result

For an integration call, the Rust finance engine exports descriptors from the metric catalog used by Scenario Comparator. It evaluates the financial recipe once. Compound interest, for example, returns both `amount` and `amount_exact`. Projecting either carries the currency, time horizon, metric identity and canonical amount. A legacy compound-interest record contains enough information to recover those fields. Older financial receipts with an unrecognized metric stay opaque. Selecting a numeric-looking field does not grant it scalar semantics. [Rust catalog](../../../crates/dars-universal/src/finance/metric_catalog.rs) · [Transfer implementation](../../../apps/web/src/transfer-value.ts)

The Standard integration retains the engine's encoded rational or certified interval in the optional `standard_value` proof field. Financial integrations use the optional `transfer_metrics` field. Existing schema-1 proofs with neither extension remain readable. Imported fields cannot initiate execution. New documents and receipts identify their interpretation through the studio format or execution policy. [Proof reader](../../../apps/web/src/calculation-proof.ts) · [Compatibility](compatibility.md)

Generic addition, subtraction and comparison require compatible units and financial contexts. For example, equal numeric amounts in BRL and USD cannot establish a financial equality. Different horizons, rate conventions, margin and markup, and gross and net results retain their distinctions. The existing Scenario Comparator can normalize supported rates using its own contract. An explicit workflow currency conversion records source and target currencies, positive supplied rate, quotation date and rate source. The operation uses the supplied rate offline and makes no market-data request.

For supported linear scales, a workflow can specify the target unit explicitly, for example `1 m + 20 cm` expressed in centimetres. Time and length are distinct. Affine temperatures and temperature differences have separate meanings. For an operation or scale outside generic arithmetic, use the appropriate registered converter or formula contract. A literal dimensionless zero may serve as the sign threshold in comparisons with typed numerical quantities. It does not reconcile two differently typed results.

A workflow's explicit `extract_scalar` step requires its own purpose. It creates a new dimensionless input from the *displayed number*, records the originating operand and labels the transformation. It is appropriate for reproducing a published rounded figure. This input no longer represents a currency, sampling distribution or the underlying unrounded mathematical quantity.

The focused tests obtain real calculations from the release CLI and check independently known fractions, exchange, rate contexts, dimensions, precision and opaque fields. Run `node --experimental-strip-types --test apps/web/tests/transfer-value.test.mts` after building the release CLI. [Executable checks](../../../apps/web/tests/transfer-value.test.mts)

A second check extracts each distinct component recipe from the 84 reviewed comparator cases and tests valid top-level projections against the Rust descriptors. Run `node --experimental-strip-types evidence/objective-06/revision-01/verify-finance-transfers.mjs` to reproduce the receipt. [JSON](financial-transfer-audit.json)
