# DARS user guide

[Português brasileiro](../pt-BR/user-guide.md) · [Installation](../distribution.md) · [Support](../../SUPPORT.md)

## First calculation

1. Open **Standard**. In **Expression**, type `1/3+2/7` and press Enter or choose **Calculate**.
2. Switch to **Exact**. The result is `13/21`. Decimal view shows a rounded representation of that fraction.
3. Open **Calculation record** and inspect the entered expression, normalized expression, method and exactness. **Download JSON** saves a local copy. **Open local JSON** displays a saved record for inspection. Recalculation is a separate action.
4. Try `1/0`. Read the error, correct the denominator and calculate again. Esc clears the editor. Use Tab to reach controls and Enter or Space to activate buttons.

Use **Settings** to choose a language and appearance. Dark blue is the default on a fresh profile. Light, OLED and System are explicit alternatives. English uses `root(-32,5)`. Brazilian Portuguese uses `root(-32;5)` because a comma represents the decimal separator. Both give `-2`. Omit thousands separators. [Standard grammar, memory and shortcuts](standard.md)

## Choose a workspace

Press Ctrl+K or ⌘K when module search is available, then enter part of the name or description. A narrow window also provides the module selector.

| Goal | Workspaces |
| --- | --- |
| Evaluate, solve or differentiate | Standard, Scientific, Algebra, Calculus, Linear Algebra |
| Work with shapes, sets, bits, units or calendars | Geometry, Discrete Mathematics, Programmer, Converter, Date & Time |
| Inspect cash flows, schedules and assumptions | Financial, Investment, Loans, Tax, Business |
| Examine measurements and uncertainty | Statistics, Probability, Simulation, Optimization, Physics & Engineering, Graph Lab, Data Lab |
| Combine or repeat calculations | Math Notebook, Formula Studio, Automation Studio |

## Six examples to try

### 1. Compare sample and population variance

In **Statistics**, choose descriptive statistics and enter `1 2 3 4 5`. The mean and median are both 3. Sample variance is 2.5. Change the population option to true and calculate again. The variance becomes 2 because the denominator changes from 4 to 5. Keep this selection with your record.

### 2. Check an interval and a root

In **Probability**, choose the standard normal distribution with mean 0 and standard deviation 1. Set x to 0. The cumulative probability and survival probability are both 0.5. The density is about 0.39894. It measures density per unit of x.

In **Optimization**, choose bisection and enter `x^2-2` with bounds 0 and 2. A converged candidate is about 1.41421356. Check the status and residual. In **Graph Lab**, plot the same expression to see the two crossings. The selected bracket isolates the positive root. A plotted line alone cannot establish continuity.

### 3. Convert a quantity without losing the fraction

In **Converter**, enter `1/3` and choose metres to millimetres. The exact value is `1000/3` mm. For temperature conversions, choose absolute scales for readings and difference units for changes. An 18-degree Fahrenheit increase corresponds to a 10-degree Celsius increase.

### 4. Compare two synthetic scenarios

In **Financial**, select compound interest. Set principal to 1000, rate per period to `0.01`, periods to 2 and currency to BRL. The final amount is 1020.10. Save the scenario, change only the rate to `0.02`, calculate again and save the alternative. In Scenario Comparator, choose the first as reference and the second as alternative. The second amount is 1040.40, an increase of 20.30. Inspect metric, currency, frequency and rounding before comparing. An incompatible metric or an undefined percentage needs review. These numbers are synthetic.

### 5. Import a small CSV locally

Save these three lines as a UTF-8 file named `amounts.csv`.

```csv
id,amount
001,1.25
002,2.50
```

Open **Data Lab**, select that file and inspect it. Choose comma as delimiter, point as decimal mark and the first row as header. Keep `id` as text and set `amount` to decimal. Check that the ID retains its leading zeros and the sum is 3.75. Inspect the source and transformed row counts before exporting. Protected CSV is the safer choice for spreadsheet viewing. Literal CSV preserves formula-like text. For replay, keep the exact source bytes together with the recipe or proof. A stored workbook formula cache may be stale.

### 6. Repeat a calculation and keep the units

In **Formula Studio**, choose the built-in constant-speed formula. Enter a distance of 10 m and a time of 2 s. Run it and verify 5 m/s. A formula version pins the definition used by a recorded run. In **Math Notebook**, load the financial example, calculate, change a rate and inspect which dependent cells need recalculation. In **Automation Studio**, open an example and review its inputs and requested outputs before choosing **Run**. A flow can keep its own data in the exported proof. Use synthetic examples when sharing results.

## Offline use and recovery

- **Operations** shows the performance profile, local diagnostics, privacy controls and offline setting. On the web, open the workspaces and languages you need while connected and confirm they reopen offline before travelling. The browser can evict cached assets. The packaged application carries its own calculation assets.
- **Cancel calculation** stops pending work. **Suspend module** releases active resources and can preserve a session draft. **End module** discards its retained state. Download anything important before ending a module, reloading, closing the app or accepting an update.
- DARS Intelligence is optional. Review a proposal's expression, operations and units before calculating. A provider explanation is separate from the Rust result. If you authorize a provider request, inspect the destination and payload first. The examples above need no provider.
- If a file fails to load, preserve the original and check its format, encoding, size and source version. An opened record can describe a historical calculation. Use [CLI replay](../cli-sdk.md) with a CLI replay envelope to verify a compatible record. Browser proof files and CLI replay envelopes have different shapes.

[Mathematical conventions](mathematics.md) · [Profiles and lifecycle](operations.md) · [Architecture](architecture.md)
