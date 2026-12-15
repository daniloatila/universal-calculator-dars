# Mathematical audit of DARS 1.0.0

[Português brasileiro](README.pt-BR.md) · [Native requests](native.json) · [WebAssembly](wasm.json) · [Application workspaces](workspaces.json)

The 0.9.1 executable admitted impossible events and returned zero for positive, representable probabilities. The candidate corrects those cases. The [native receipt](native.json) identifies 12 reproductions by name and records expected, previous and current values. Its baseline digest matches the archived [0.9.1 format evidence](../../objective-07/revision-01/current-formats.json). No old executable is distributed with this audit.

| Finding | Evidence and repair |
| --- | --- |
| Decimal domain checks | With P(A) = 1, P(B) = 10⁻²⁰ and intersection zero, the former tolerance admitted an impossible union. A decimal just above one could also round to one. The engine now checks nonnegative marginals, intersection and union with rational arithmetic before returning approximate binary64 output. It computes complements before rounding. |
| Input collapse | Numeric JSON tokens such as 1e-500 previously became zero before validation. Probability and Simulation now retain the submitted token. A nonzero value lost to underflow, a discrete query rounded across a jump, a probability parameter whose complement loses precision, or unequal interval bounds rounded together return `limit`. |
| Small probabilities | For rate 10⁻²⁰, the exponential CDF at one and the Poisson survival at zero are both about 10⁻²⁰. The corrections use `expm1` and the small-argument regularized gamma expansion. A narrow normal interval uses a midpoint density integral with a second-order term. Uniform and exponential intervals use direct formulas. |
| Discrete quantiles | The generalized inverse returns the first support point whose CDF reaches the target. The tests cover 12 jumps in six families, both exactly and at distances of 10⁻²⁰ on either side. For example, Bernoulli with parameter 0.1 and target 0.9 returns 0. Increasing the target by 10⁻²⁰ returns 1. Proximity to a jump triggers the rational comparison. |
| Intervals and tails | The interval from 1 to 1.00000000000000012 has width 1.2 × 10⁻¹⁶. Its probability is 0.6 under a uniform distribution of width 2 × 10⁻¹⁶ starting at 1. Under a normal distribution with mean 1 and standard deviation 10⁻¹⁵, the result is about 0.047758426. References also cover the Cauchy law, the exponential quantile via the natural logarithm of the exact complement and survival near one for uniform and beta laws. |
| Lognormal | In the intermediate build, rounding 1 + 10⁻²⁰ to 1 before taking its logarithm lost the displacement from the median. With log mean 0 and log standard deviation 10⁻²⁰, the CDF at that point is about 0.841344746 and the distribution variance is about 10⁻⁴⁰. The calculation preserves the logarithmic offset and uses expm1 for the variance. Independent reference logarithms and exponentials use 270 decimal digits. The smallest tested log standard deviation was 10⁻¹⁰⁰, with variance 10⁻²⁰⁰. |
| Resolution limits | Lognormal sampling returns `limit` when numerical precision cannot distinguish the draws. Nine cases across gamma, Weibull, beta, Student’s t and F check that the engine rejects parameters rounded onto critical values that affect densities or moments. |
| Events and historical losses | Independence requires exact equality between the intersection and the product of the marginals. With losses 1 − 10⁻²⁰ and 1, a threshold of 1 includes one observation and sample variance is 5 × 10⁻⁴¹. The checks cover the source threshold text, mean, median, value at risk, expected shortfall and confidence limits. |
| Integration | A valid optimization expression reached the native engine but the browser contract expected a JSON object. Corrected the [catalog](../../../apps/web/src/capability-catalog.ts) for all nine expression solvers. The linear program keeps its object contract. See the [packaged consumers](../cli-sdk/README.md). |

## How the checks work

**925 native requests across 22 engines** ran with seed 802026 in 16 property rounds plus targeted cases. The receipt separates 368 property requests, 209 metamorphic transformations, 48 transfers, 15 boundary requests, 5 certified enclosures, 12 regressions, 47 decimal probability cases, 8 historical risk cases, 12 lognormal cases, 9 critical parameters and 192 bounded fuzz requests. Each ID identifies one request, which can contain several assertions. The 925 WebAssembly comparisons replay these same inputs.

- Standard and algebraic modules use Python fractions, polynomial identities, direct substitution, orientation reversal and determinant sign. Scientific logarithms use 100-digit Decimal arithmetic. The tests preserve excluded roots, exact powers, units and dimensions.
- Calendar tests use the proleptic Gregorian calendar, ISO weeks, leap centuries, signed workday counts and the New York spring gap and autumn fold. Financial tests cover BRL, JPY and KWD rounding, exact interest, cash flow accumulation, end-of-month SAC schedules, business margins and CDB holding-day boundaries. The latter checks the encoded schedule. Applicability and regulatory sources require their separate review.
- Five irrational return rates for cash flows `[-1,0,k]` are bracketed by comparing exact rational squares against k. The numerical integral of exp(x) on [0,1] uses exp(1) − 1 as reference. Its quadrature estimate remains explicitly uncertified. Optimization also exercises a pole with no valid root.
- Data Lab CSV aggregates flow back into Standard. Statistics uses permutation and large translations with exact variance. The fractional expected shortfall oracle averages the upper tail explicitly. A repeated stochastic walk checks identical seeded proofs. Converter supplies exact wavelengths to Physics. Graph Lab samples and roots use known affine functions.
- The fuzzer constructs 64 bounded arithmetic trees of depth one to four alongside exact reference values. It mutates each expression with a forbidden token and generates 64 duplicate-key Poisson requests. It runs no input as host code.

**913 of 925 WASM responses matched structurally.** In 11 probability cases, 18 approximate numeric fields differed by at most 1.027 × 10⁻¹⁵ in relative terms. The verifier allows 10⁻¹¹ relative error without an absolute floor. Every quantile matched. In the remaining case the uncertified quadrature estimate differed by about 9.25 × 10⁻¹⁹. The integral values matched and their absolute error was about 5.28 × 10⁻¹⁴. The verifier checks each estimate against the requested tolerance and their difference against one machine epsilon times the reference integral. The [receipt](wasm.json) lists the differences.

**29 additional checks** cover Math Notebook, Formula Studio and Automation Studio. The 14 existing Node tests exercise dependency ordering, selective invalidation, history, dimensions, bounds, cancellation and pinned formulas. Fifteen direct automation plans use the CLI for calculations. They verify squared speed, reject mismatched dimensions or currencies, preserve an opaque financial projection as unusable in arithmetic, and keep a comparison indeterminate after squaring an approximate square root. These are runtime and contract tests. Browser interaction belongs to the [integrated browser report](../integrated-audit/browser.json) under `math-notebook.spec.ts`, `formula-studio.spec.ts`, `automation-flow.spec.ts` and `automation-semantics.spec.ts`.

## Reproduction and boundaries

Use the project toolchain, a release CLI and generated WASM modules. Python 3.12+ and Node 24 were used. Run from the repository root. Passing `--baseline PATH` to the first command adds the archived 0.9.1 comparison. Without it the independent expectations still run.

```powershell
$tools = 'scripts/objective-08/math'
$work = 'artifacts/objective-08/math'
python -B "$tools/audit.py" target/release/dars.exe --out "$work/native.json" --vectors "$work/vectors.json"
node "$tools/parity.mjs" "$work/vectors.json" "$work/native.json" "$work/wasm.json"
node --experimental-strip-types "$tools/workspaces.mjs" "$work/workspaces.json"
```

The corrected run uses `11c8cfc`. The [earlier native run](prior-22526c6/native.json) and [WASM comparison](prior-22526c6/wasm.json) recorded 849 cases on the `452a7dc` engine. The [earlier workspaces](prior-22526c6/workspaces.json) ran at `f2cbb57`. The [build comparison](../cli-sdk/identity.json) records the Rust trees and the changes in the corrected revision.

Proofs preserve the submitted expression. Probability and Simulation continue to return approximate binary64 results. Nearby values can coincide in the display or histogram edges. Historical comparisons use exact decimals, while simulated draws and thresholds use binary64. Insufficient resolution can produce `limit`. Integer powers for exact tie resolution allow up to 1,024 factors and cap the product of exponent and denominator bit length at 65,536. These checks cover a finite sample and cannot establish human acceptance, correct regulation for every date or performance on another device.
