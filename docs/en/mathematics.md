# Mathematical conventions

[Português brasileiro](../pt-BR/mathematics.md) · [Guided examples](user-guide.md) · [Standard grammar](standard.md) · [API](../cli-sdk.md)

## Read the proof before reusing a value

A result can be exact, symbolic or approximate. Read the domain, constraints, units, method, assumptions and rounding along with the displayed number. A rational string such as `13/21` preserves every digit of the operands. A decimal display can hide that precision. In formulas or automation, retain the typed value and any certified interval. Extracting the displayed decimal produces a separate scalar.

**Exactness and uncertainty are separate questions.** A calculation can be exact for an assumed rate or a measured length without making that input certain. A statistical confidence interval describes an inference under its assumptions. A numerical enclosure gives bounds on a mathematical value. A solver tolerance is a stopping criterion. These quantities have different meanings.

| Engine | Example or convention | What to check |
| --- | --- | --- |
| Standard | `0.1+0.2` gives `3/10`. Relative percentages make `200+10%` equal 220. | Decimal output rounds to at most 24 significant digits. Irrational root bounds must support the displayed rounding. |
| Scientific | `sin(90°)` gives 1. | Confirm degree, radian or gradian mode, requested precision and real or complex domain. Agreement at two working precisions alone does not certify an error bound. |
| Algebra | `(x^2-1)/(x-1)` simplifies to `x+1` for x ≠ 1. | Preserve excluded roots even if a factor cancels. |
| Calculus | The integral of x² from 0 to 1 is 1/3. Reversing the bounds changes the sign. | Numerical quadrature can report an uncertified estimate. Check singularities and domain gaps. |
| Linear Algebra | Swapping two rows reverses the sign of a determinant. | Distinguish exact matrix operations from numerical decompositions. Inspect rank and conditioning. |
| Geometry | A 3–4–5 triangle has area 6 and perimeter 12. | Area uses squared units. Reversing polygon vertices reverses orientation. |
| Discrete Mathematics | Choosing 4 out of 10 gives 210 combinations. | Specify whether order and repetition count. |
| Programmer | Hexadecimal FF at width 8 is −1 when signed and 255 when unsigned. | Record base, signedness and width. Logical and arithmetic shifts have different rules. |
| Converter | 0 °C equals 32 °F. A change of 0 °C corresponds to a change of 0 °F. | Dimensions must match. Currency conversion uses a supplied rate, source and validity dates. |
| Date & Time | Two local times can have the same wall-clock reading at a daylight-saving transition. | Choose the zone and resolve ambiguous times explicitly. Civil days and elapsed hours can differ. |
| Financial | For principal P, per-period rate i and n periods, compound amount is P(1+i)ⁿ. | Align frequencies and cash-flow signs. An internal rate of return can have several roots. Inspect reported completeness and any rational enclosures. |
| Investment | A contribution at the start of a period earns one additional period of growth compared with an end contribution. | Record contribution timing, inflation, fees and tax assumptions. |
| Loans | A constant-amortization schedule starts from principal divided by the number of periods. | Compare the outstanding balance, due dates, charges and per-row versus final rounding. |
| Tax | A rule can depend on the event date, taxable basis and holding period. | Inspect the recorded rule and effective period. A result only describes the supported scenario and supplied assumptions. |
| Business | A cost of 100 with 25% markup gives price 125. Gross margin is 25/125 = 20%. | Identify whether the denominator is cost or selling price. |
| Statistics | For 1, 2, 3, 4, 5 the squared deviations sum to 10. Sample variance uses 10/4 and population variance uses 10/5. | Retain missing-data policy, weighting, percentile method and test assumptions. |
| Probability | P(X ≤ x) + P(X > x) = 1. For events A and B, max(0, P(A)+P(B)−1) ≤ P(A∩B) ≤ min(P(A),P(B)). | A continuous density is per unit. Very small binary64 tails need a relative comparison. An undefined conditional probability cannot be treated as zero. |
| Simulation | Reuse the seed, model, sample count, engine version and parameters to replay a run. | Sampling variation remains. For historical losses the upper tail can include a fractional observation. |
| Optimization | Bisection for x²−2 on [0,2] isolates the positive root. | Check continuity and convergence. A small residual alone cannot establish a small error in x. |
| Physics & Engineering | At 9 V across 6 Ω, current is 1.5 A and power is 13.5 W under the stated DC model. | Confirm the unit of each input, physical constraints and model assumptions. |
| Graph Lab | A sampled plot of 1/x must keep a gap at zero. | A finite grid can miss roots, extrema and narrow features. Verify candidates analytically. |
| Data Lab | CSV decimals 1.25 and 2.50 have exact mean 15/8. | Preserve the source hash, import settings, transformations, types and missing values. Cached workbook results can be stale. |

## From one engine to the next

**Math Notebook** orders calculations by dependencies. After an edit, check affected cells and any failed dependencies. **Formula Studio** binds a definition and its dependencies to versions. Preserve those definitions when reproducing a saved run. **Automation Studio** carries units, currency context and numerical uncertainty. A comparison can be indeterminate when intervals overlap. Choose an explicit indeterminate branch for that case.

A squared speed has dimensions m²/s². Acceleration has dimensions m/s². The transfer test rejects that substitution even when both values look like an ordinary number. A cross-currency operation likewise requires an explicit conversion with its rate and provenance.

## Check a result independently

1. Save a synthetic case with the requested precision and source notation.
2. Derive a reference without calling the same evaluator. For a circle or a cash flow, change the scale and predict the effect before recalculating.
3. Compare exact fractions directly. For approximate results document a tolerance suited to the scale and method. Inspect the absolute error near zero and check tiny positive probabilities for loss to zero.
4. Repeat across hosts with the same inputs and settings. Two hosts can share the same error. Keep the independent reference alongside the comparison.

[Reproducible audit and known limits](../../evidence/objective-08/mathematical-audit/README.md) · [Maintenance checks](maintenance.md)
