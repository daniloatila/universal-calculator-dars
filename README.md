# Universal Calculator (DARS) — Compute anything. Anywhere.

[Try the demo](https://daniloatila.github.io/universal-calculator-dars/candidate/) · [User guide](docs/en/user-guide.md) · [Build](docs/en/build.md) · [Português brasileiro](README.pt-BR.md)

DARS is a local-first calculator by Danilo Átila. Start with an exact fraction, plot a function or compare the cost of two loans. Open **Calculation record** to inspect the inputs, method and precision behind a result. Save the record to check it again later.

**1.0.0 review candidate.** The demo is a development build. Stable distribution, production signing and the official update channel remain closed. [Review report](evidence/objective-08/REPORT.md) · [Platform evidence](evidence/objective-08/compatibility.md)

![Graph Lab in the default navy theme](docs/images/objective-08/en/graph-lab.png)

## Try it in a minute

1. Open **Standard**, choose exact output, enter `1/3+1/6` and press Enter. Inspect the fraction `1/2` and its proof.
2. Press Ctrl+K or ⌘K and find **Graph Lab**. Inspect individual values alongside the plot.
3. Open the [financial example](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance). Check the period, currency and rate convention before changing the assumptions.

A new profile starts in dark navy with one selected workspace. Engines load on demand. The calculator works without an account or AI. Seven languages include right-to-left Arabic. A change of display language preserves the source notation.

## Choose a workspace

| Goal | Tools | What to check |
| --- | --- | --- |
| Evaluate an expression or solve a system | Standard, Scientific, Algebra, Calculus, Linear Algebra, Geometry, Discrete Mathematics | Exact fractions, domains, convergence and approximation labels |
| Compare money over time | Financial, Investment, Loans, Tax, Business and the Scenario Comparator | Currency, compounding, dates, rounding and the scope of Brazilian 2026 estimates |
| Explore a model | Statistics, Probability, Simulation, Optimization, Physics & Engineering, Graph Lab, Data Lab | Sample versus population, units, random seed, tolerances and missing data |
| Work with representations | Programmer, Converter, Date & Time | Word width, dimensions, time zones and ambiguous local times |
| Reuse a calculation | Math Notebook, Formula Studio, Automation Studio | Dependencies, registered operations and versioned replay |

| Exact arithmetic | Scenario inputs |
| --- | --- |
| ![Standard](docs/images/objective-08/en/standard.png) | ![Financial](docs/images/objective-08/en/financial.png) |
| **Inspect a dataset** | **Reuse a formula** |
| ![Data Lab](docs/images/objective-08/en/data-lab.png) | ![Formula Studio](docs/images/objective-08/en/formula-studio.png) |

## Run locally

Use the [platform instructions](docs/distribution.md) for temporary review packages. Check the architecture, hash, provenance and OS policy. To build from the reviewed source, use the [toolchain and prerequisites](docs/en/build.md). With Rust installed, the CLI is a short first example.

```sh
cargo run --locked --release -p dars-cli -- "1/3+1/6"
cargo run --locked --release -p dars-cli -- proof "1/3"
```

The CLI, Rust SDK and TypeScript client share a catalog of 191 operations. The browser UI also manages notebooks, formulas and flows. Use the [interface guide](docs/cli-sdk.md) to select the right contract and handle errors. No registry installation is required.

## Trust and limits

- Rust computes the results. Read [mathematical conventions](docs/en/mathematics.md) before interpreting approximations or estimates. Financial examples are educational.
- Save work before closing. The [privacy policy](PRIVACY.md) explains preferences, offline assets, exports and optional network requests. Intelligence is experimental, off by default and [awaiting trained-model validation](evidence/objective-08/intelligence/README.md).
- [Architecture](docs/en/architecture.md) · [Performance](evidence/objective-08/benchmarks.json) · [Reproduction](evidence/objective-08/reproduction.md) · [Regression evidence](evidence/objective-08/regression.md) · [Security](SECURITY.md)
- [Contribute](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md) · [Maintenance](docs/en/maintenance.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Original mission](PROJECT_SPEC.md)

[Apache 2.0](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [SBOM](evidence/objective-08/security-audit/components.cdx.json)
