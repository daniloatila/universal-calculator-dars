# Roadmap

[Português brasileiro](docs/pt-BR/roadmap.md) · [Project state](PROJECT_STATE.md) · [Original mission](PROJECT_SPEC.md)

Milestones describe planned scope. The original mission contains their detailed requirements. Each objective gets its own evidence pack and requires explicit owner approval before work begins on the next.

| Objective | Planned version | Scope | Acceptance focus |
| --- | --- | --- | --- |
| 01 · Foundation | 0.1.0 | Rust core, Standard module, Windows desktop, browser, initial CLI, original design, internationalization, security and CI | Run on Windows and in a browser. Verify offline operation, exact arithmetic, errors, cross-runtime parity and reproducibility. Record startup, size, CPU, memory and latency. |
| 02 · Operational intelligence | 0.2.0 | Module lifecycle, resource adaptation, privacy center, diagnostics and complete localization | Measure suspension, cancellation, recovery and gains under real and simulated constraints. Verify seven languages, RTL, privacy and prior behavior. |
| 03 · Universal mathematics | 0.3.0 | Scientific, Algebra, Calculus, Linear Algebra, Geometry, Discrete Mathematics, Programmer, Converter, Date & Time and Calculation Proof | Validate each module against independent references, properties, extreme inputs and platform/lifecycle checks. |
| 04 · Finance and business | 0.4.0 | Financial, investment, loans, tax, business and scenario comparison | Verify decimal and rounding policy, documented formulas, independently checked financial examples, auditable export and privacy. |
| 05 · Science, engineering and data | 0.5.0 | Statistics, probability, simulation, optimization, physics and engineering, graphs and data | Compare with scientific references. Measure responsiveness and resources. Exercise cancellation, seeding, large inputs and regressions. |
| 06 · Productivity, automation and AI | 0.6.0 | Notebook, formulas, declarative automation, optional AI, voice and visual recognition | Verify local-first operation, schema and permission enforcement, reproducible automation, cancellation, file compatibility and verified math. |
| 07 · Distribution and updates | 0.9.1 | Platform packages, signed mandatory updates, CLI and SDK, public web demo | Verify installers, signed updates, interruption recovery, tamper rejection and declared platform compatibility. |
| 08 · Global audit and launch | 1.0.0 | Audit across 25 modules, optimize, complete open-source documentation and prepare final distribution | Verify measured objectives and published platform claims, resolve launch blockers and obtain explicit approval before stable release. |

See [PROJECT_STATE.md](PROJECT_STATE.md) for the current gate. Review reports and approval records belong with each objective's evidence.

Objectives 01 and 02 were approved at 0.1.1 and 0.2.2. The first independent review of Objective 03 requested correction of locale transitions. The owner approved revision 0.3.1 at 95/100 after the final independent review and authorized Objective 04 for its own review branch. [Objective 03 approval](evidence/objective-03/approval.json) [Objective 01 approval](evidence/objective-01/approval.json) · [Objective 02 approval](evidence/objective-02/approval.json) · [Objective 03 revision](evidence/objective-03/revision-01/REPORT.md)

The 0.4.0 Finance and Business candidate passed its delivery checks. An independent assessment rated it 91/100 and requested a correction to the Scenario Comparator before approval. The independent review of 0.4.1 subsequently led to owner approval. [Original evidence](evidence/objective-04/REPORT.md) · [Revision](evidence/objective-04/revision-01/REPORT.md)

## Windows memory follow-up

Every authorized objective from 03 through 08 includes a comparable Windows memory check. The target of less than 100 MB of incremental RAM in visible basic desktop mode remains open after the 0.4.1 paired checks. The pre-1.0 audit will investigate the increase in private commit observed across repeated cycles and document its disposition before stable release. [0.4.1 measurements](evidence/objective-04/revision-01/benchmarks.json) · [Investigation protocol](evidence/objective-02/revision-02/memory-debt.md)

The owner approved Objective 04 at 95/100 and authorized the 0.5.0 science, engineering and data review branch. [0.4.1](evidence/objective-04/approval.json)

Version 0.5.0 reached READY_FOR_REVIEW on the Science, Engineering and Data branch. Objectives 01 through 04 are approved at 95/100. Objective 06 remains NOT_STARTED pending a new authorization. [0.5.0 audit](evidence/objective-05/REPORT.md) · [Updated memory debt](evidence/objective-02/revision-02/memory-debt.md)

Data Lab revision 0.5.1 passed the Objective 05 acceptance checks and is READY_FOR_REVIEW. The next milestone requires the owner’s decision. [Revision report](evidence/objective-05/revision-01/REPORT.md)

On 2026-11-26 the owner formally approved Objective 05 at 95/100 and authorized Objective 06. [0.5.1](evidence/objective-05/approval.json)

## Objective 06 review

The audited code passed technical verification for 25 workspaces and the optional gateway. READY_FOR_REVIEW takes effect after four successful jobs on the evidence commit. The owner’s Objective 06 decision is pending. [0.6.0](evidence/objective-06/REPORT.md)

The independent review of 0.6.0 scored 88/100 and requested corrections to cross-engine value semantics and verification of local inference availability. Owner approval of Objective 06 is pending.

Revision 0.6.1 reproduced and corrected the loss of currency and precision in dependent calculations. The regression includes the 261 browser cases from 0.6.0 and the review executable on physical Windows. Trained-model inference awaits an available and authorized local provider. READY_FOR_REVIEW takes effect upon four successful jobs on this evidence commit. Objective 06 awaits the owner’s decision. [0.6.1 report](evidence/objective-06/revision-01/REPORT.md)

The independent audit rated 0.6.1 at 92/100. Objective 06 approval awaits dimensional correction 0.6.2. Trained-model inference remains BLOCKED_EXTERNAL_DEPENDENCY. Before 1.0.0, validate an inference with an available, authorized local model and link its reviewed proposal to a Rust Calculation Proof.

Version 0.6.2 corrected compound units. READY_FOR_REVIEW takes effect after four successful jobs on this delivery commit. The owner’s decision is pending. [Dimensional review](evidence/objective-06/revision-02/REPORT.md)

On 2026-12-02 the owner approved 0.6.2 at **95/100** following independent audit and authorized Objective 07 for the 0.9.0 development candidate. Approval covers the dimensional correction and retains the pre-release follow-ups. [0.6.2](evidence/objective-06/approval.json)

## Distribution candidate 0.9.0

The 0.9.0 candidate is **READY_FOR_REVIEW**. Its acceptance record lists demonstrated criteria, signing and hardware limits, and the audited source. Objectives 01 through 06 are approved at 95/100. Objective 08 remains NOT_STARTED. [0.9.0](evidence/objective-07/REPORT.md) · [CI](evidence/objective-07/integrated-audit/source-ci.json)

## Corrective revision 0.9.1

The 0.9.1 candidate discovers signed mandatory updates in authorized online sessions and preserves offline work. The approved 0.6.2 main received the serde_json fix in PR #1 and replaced the withdrawn Serde packages in PR #2. The owner approved 0.9.1 at 95/100 and authorized the global audit on 2026-12-14. [Approval](evidence/objective-07/approval.json) [Current state](PROJECT_STATE.md) · [Corrective review](evidence/objective-07/revision-01/REPORT.md)

## Global review · 1.0.0 · BLOCKED_EXTERNAL_DEPENDENCY

The 1.0.0 candidate is on the audit branch. Package source is `11c8cfc`. The approved 0.9.1 remains on `main` at `806ad3a`. Authorized trained inference and official signing and custody remain external blockers. Objectives 01 through 07 retain `APPROVED` at 95/100 each. Objective 08 is unscored and unapproved. [Audit](evidence/objective-08/REPORT.md) · [Release blockers](evidence/objective-08/release-blockers.json)
