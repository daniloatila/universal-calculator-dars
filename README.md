# Universal Calculator (DARS)

*Compute anything. Anywhere.*

[Português brasileiro](README.pt-BR.md)

DARS is a local-first computation platform by Danilo Átila. The 0.9.1 development candidate packages 25 workspaces for desktop, mobile and web verification. Rust computes the results, including exact rational table aggregates and reproducible seeded simulations. Each record carries the method, inputs and applicable limits. [Data Lab revision](evidence/objective-05/revision-01/REPORT.md) · [Objective 05](evidence/objective-05/REPORT.md)

The finance demo runs its sample calculations in the browser. The desktop app starts offline. On an installation with a provisioned update channel, granting online access enables periodic checks for signed updates. [Open the development demo](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance) · [0.9.1 corrective review](evidence/objective-07/revision-01/REPORT.md) · [Update timing and consent](evidence/objective-07/revision-01/update-scheduling.md)

Search for a workspace by name or description. In a science workspace, select an operation and load its example to inspect the result and Calculation Proof.

- **Productivity** — Math Notebook, Formula Studio and Automation Studio.
- **Science, engineering and data** — Statistics, Probability, Simulation, Optimization, Physics & Engineering, Graph Lab and Data Lab.
- **Finance and business** — Financial, Investment, Loans, Tax and Business, including the approved 0.4.1 Scenario Comparator.
- **Arithmetic and analysis** — Standard, Scientific, Algebra, Calculus and Linear Algebra.
- **Specialized tools** — Geometry, Discrete Mathematics, Programmer, Converter and Date & Time.

The active workspace loads its own mathematical resources. Calculation records can be inspected and downloaded locally. Standard is available offline after the web shell is prepared, and advanced workspaces become available offline once their resources are cached. [0.3.1 locale audit](evidence/objective-03/revision-01/REPORT.md) · [0.3.0 audit](evidence/objective-03/REPORT.md) · [Calculation records](evidence/objective-03/calculation-proof/contract.md)

Version 0.6.2 checks the dimensions of compound-unit powers, products and quotients. Version 0.6.1 preserves currency and precision across linked calculations. A condition can return an indeterminate result when the available bounds overlap. Version 0.6.0 introduced Math Notebook, Formula Studio and Automation Studio. Each runs locally with AI disabled. The optional desktop Intelligence panel can inspect a model server on a selected loopback address. See the [review report](evidence/objective-06/revision-02/REPORT.md) and [community formula library](community/formulas/README.md).

The owner approved 0.6.2 at 95/100. Check the candidate installation instructions, platform limits and integration examples. [Distribution](docs/distribution.md) · [CLI and SDK](docs/cli-sdk.md) · [0.6.2 approval](evidence/objective-06/approval.json)

## Foundation

The owner approved Objective 01 revision 01 (0.1.1). Its Standard calculator uses one Rust math engine in the Windows x64 app, browser and CLI. It supports arithmetic, percentages, fractions, powers and roots, editable expressions, temporary history and memory based on evaluated values. Dark navy is the default theme on fresh profiles.

- [Build from source](docs/en/build.md)
- [Use Standard](docs/en/standard.md)
- [Operations, privacy and diagnostics](docs/en/operations.md)
- [Architecture and numeric contract](docs/en/architecture.md)
- [Privacy and security design](docs/en/security.md)
- [Roadmap](ROADMAP.md) and [project state](PROJECT_STATE.md)
- [Objective 01 revision 01](evidence/objective-01/revision-01/REPORT.md) and [0.1.0 baseline](evidence/objective-01/REPORT.md)
- [Original mission](PROJECT_SPEC.md) and [English translation](docs/en/mission.md)

The approved Objective 02 version 0.2.2 restores module scheduler capacity after an isolated task stops responding and serves as the regression baseline. [Objective 02 revision 02](evidence/objective-02/revision-02/REPORT.md) · [Native capabilities and performance](evidence/objective-02/revision-01/REPORT.md)

DARS uses the [Apache License 2.0](LICENSE).
