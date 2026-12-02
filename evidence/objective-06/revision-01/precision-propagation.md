# Precision, enclosure and decisions

[Português brasileiro](precision-propagation.pt-BR.md) · [Value contract](value-contract.md)

For an exact integer, decimal or fraction, the representative equals the mathematical input. For an irrational or measured result, a later Rust calculation over that representative can be exact while the derived quantity remains approximate. The workflow keeps both the Rust step proof and the accuracy of the original quantity.

## The square-root audit case

1. Standard evaluates `sqrt(2)`. The displayed representative is `1.41421356237309504880169`. Standard also returns a rational lower endpoint and upper endpoint.
2. Squaring just the representative yields an exact rational slightly greater than 2. The interval that encloses the square of the original quantity extends to both sides of 2. The workflow preserves this distinction.
3. An exact equality or ordering decision against 2 is indeterminate from this enclosure. A comparison against 3 proves the square is smaller. Equality with an explicit absolute tolerance of `1e-40` is demonstrable with the engine's full interval for this example. The tolerance belongs to that comparison and its trace.

In a notebook or formula which replays the original expression, Rust may independently recover its own tighter enclosure. Exact symbolic identities require separate support. An interval engine is free to return an inconclusive comparison even when a separate algebraic proof exists. [Regression test](../../../apps/web/tests/transfer-value.test.mts)

## Available guarantees

| Source or operation | What the integration certifies |
| --- | --- |
| Standard | Retained rational or closed rational interval. A historical Standard approximation with a certified display error can use its displayed centre plus or minus that error. |
| Addition, subtraction, scaling, multiplication and division | Directed interval operations using exact rational endpoints. A divisor that may include zero prevents a verified division. |
| Bounded integer powers | Endpoint powers and relevant extrema, including zero when an even positive power spans the origin. Uncertain domains are rejected. |
| General calls and summaries | When a reliable interval rule is unavailable, the transfer record preserves the approximation and explains the missing guarantee. A separately exact Rust result on supplied representatives cannot restore exactness of the original inputs. |
| Simulation | Seed, method and sampled results remain in the engine proof. Sample error, confidence interval and empirical quantiles describe the statistical model. They do not certify the exact mathematical target. |
| Presentation and solver controls | Display precision and rounding follow the underlying proof. Solver tolerances and estimated errors remain identifiable separately from a certified interval. |

For `lt`, strict separation of the intervals in increasing order proves true. If every possible left value is greater than or equal to every possible right value, the result is false. Otherwise it is indeterminate. `gt` is symmetric. For equality with tolerance `t`, the difference interval must lie wholly in `[-t,t]` for true and wholly outside for false. Exact equality uses `t = 0`. An approximate operand without a certified interval makes the comparison indeterminate. An indeterminate result cannot silently select either ordinary branch. [Interval code](../../../apps/web/src/transfer-rational.ts) · [Workflow interpreter](../../../apps/web/src/automation-flow.ts)

The transport bounds rational text and intermediate integer coefficients. Increasing the input, number of references or iteration count does not authorize a reduction in precision. A calculation can reject an oversized representation or report an unavailable enclosure.
