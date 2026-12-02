# Compound units in Automation Studio

[Português brasileiro](dimensional-contract.pt-BR.md) · [Rust proofs and rejected plans](dimensional-cases.json)

In 0.6.2, Automation Studio parses the left operand, right operand and requested output unit independently. Formula Studio and Automation Studio share the same bounded maps of unit symbols to integer exponents. For `m/s` the map contains `m: 1` and `s: -1`. A product adds the exponents for each symbol, a quotient subtracts them, and an integer power multiplies every exponent. A zero entry disappears. Two maps match when each symbol has the same exponent regardless of the order of the factors. [Shared algebra](../../../apps/web/src/formula-expression.ts) · [Transfer and preflight](../../../apps/web/src/transfer-value.ts)

Squaring 5 m/s yields 25 m²/s². Dividing 6 m by 2 m/s yields 3 s because the second division subtracts the exponent −1 of seconds. The incorrect targets `m/s^2` and `1/s` now produce the error `unit`. The engine request is created only after the dimensional plan succeeds. Rust evaluates the numeric expression, and the transfer record binds its result, unit and source operands to that calculation. The two rejected browser cases produced no Standard calculation proof. [0.6.1 browser exports](dimensions-before.json) · [0.6.2 browser exports](dimensions-after.json) · [Automation dispatch and resource checks](../../../scripts/verify-automation-flows.mjs)

| Operation | Expected value and unit |
| --- | --- |
| (5 m/s)² | 25 m²/s² |
| 6 m ÷ (2 m/s) | 3 s |
| 2 m × 3 m | 6 m² |
| 10 m² ÷ 2 m | 5 m |
| 2 kg × (3 m/s²) | 6 kg·m/s² |
| (12 m/s) ÷ (3 m/s) | 4, dimensionless |
| 4 m × 2 s | 8 m·s |
| 1 m + 20 cm with explicit target cm | 120 cm |
| 1 m + 1 s | Rejected during planning |
| 110 BRL + 110 USD | Rejected during planning |

The regression table supplies its expected quantities independently. It covers products of two composites, denominators with several factors, powers of exponents, negative and zero powers, cancellation, and reordering in subsequent arithmetic and comparisons. Seventeen accepted cases each include a fresh Rust proof. The evidence includes the reasons for thirteen rejected plans. The same test file also rejects malformed units as inputs and as requested targets. [Tests](../../../apps/web/tests/transfer-value.test.mts) · [Reproducible collector](collect-dimensional.mts)

## Notation, scales and limits

- Flow documents use ASCII notation such as `kg*m/s^2`, `m^2/s^2` and `1/s`. A bare `1` is dimensionless. A slash affects its next factor. For a denominator with multiple factors, write successive divisions or negative exponents. Spaces, implicit multiplication, parenthesized unit strings, and typography such as `m·s` are rejected by the compound grammar.
- A unit expression has at most 64 characters, a named symbol has at most 16 characters and a map holds at most 16 distinct nonzero factors. Each factor's exponent stays within −24 to +24. A power of a physical quantity requires an exact dimensionless integer exponent. Rust retains responsibility for the numeric domain, including a zero divisor.
- Symbols preserve their scales. The equations `cm/s * s = cm` and `m/s / (m/s) = 1` hold directly. `cm/m` carries a scale ratio and cannot be relabeled `1` by cancellation. A product using cm cannot silently report m. Addition or subtraction may specify an explicit destination for the existing table of linear length, time, mass and temperature-difference scales. Use the Converter for other supported conversions. Compound arithmetic does not expand derived-unit names such as N into SI factors.
- The output of an addition can restate equivalent factors. For example, adding 1 m·s and 2 s·m with target `s*m` produces 3 s·m, which can be compared and used again. The Converter's 36 km/h → 10 m/s result also compares equal to a literal 10 m/s. Combining it with another 10 m/s retains the engine's physical domain, speed. Two quantities with conflicting explicit domains, such as energy and torque, still fail even if their unit factors match.
- A declared compound unit cannot contain absolute temperatures, including factors that would cancel. Automation keeps affine arithmetic with absolute temperatures outside generic operations. Temperature differences such as `delta_degC` can participate in linear products. Formula Studio retains its rules for subtracting two temperatures on the same absolute scale and for adding the matching temperature difference.
- Formula Studio can compute a user-defined monetary rate in a single currency. Dividing 5 USD by 2 s yields exactly 5/2 USD/s. The exported value retains its proof and unit. Automation treats a compound monetary value as opaque to generic arithmetic and comparisons. A declared cross-currency ratio and a label that cancels its currency are rejected. Currency exchange retains its separate operation with an explicit rate, date and source.
- A saved receipt keeps its recorded output. A new calculation validates the requested target again. [Historical documents and replay](compatibility.md)
