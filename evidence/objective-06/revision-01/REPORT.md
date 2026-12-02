# Objective 06 · Corrective review of DARS 0.6.1

[Português brasileiro](REPORT.pt-BR.md) · [Acceptance criteria](acceptance.json) · [Test results](tests.json)

DARS 0.6.1 preserves a value’s currency, unit and uncertainty when another calculation uses it. The independent assessment of **88/100** applies to **0.6.0**. Owner approval of Objective 06 remains pending. The gate for **READY_FOR_REVIEW** requires the regression and physical Windows checks, publication of the evidence, and four successful GitHub Actions jobs on both the corrected source and the delivery commit. Objectives 01–05 retain their approvals. Objectives 07 and 08 remain unstarted. [Corrected source](https://github.com/daniloatila/universal-calculator-dars/commit/bec5cc65086d28dc9dada2f8c76aefb11fc79e0d) · [Source workflow](https://github.com/daniloatila/universal-calculator-dars/actions/runs/46886042025)

## What changed mathematically

| Case | Observed in 0.6.0 | Verified in 0.6.1 |
| --- | --- | --- |
| BRL 110 and USD 110 | Extracting `amount_exact` made generic addition return 220 and equality return true. The financial Scenario Comparator correctly reported incompatible currencies. | Addition, subtraction and all three comparisons reject the mixed currencies. With an explicitly supplied synthetic rate of 5 BRL per USD, a reference date and a rate source, USD 110 converts to BRL 550. Adding BRL 110 then produces BRL 660. |
| Square of `sqrt(2)` | Squaring the displayed decimal produced an exact rational slightly above 2. The flow selected the greater-than branch for the original quantity. | The downstream Rust proof records the exact calculation on the supplied representative. The transferred value retains a certified enclosure containing 2. Exact equality remains indeterminate from those bounds. The tested absolute tolerance of `1e-20` establishes approximate equality. |

The original production files were identified by their published digest. Both flows were reproduced in their original editor and their proofs exported. Corrective tests also cover nested projections, units, formulas, iteration, replay and explicit use of displayed digits as a new scalar. [Original receipts](baseline.md) · [Corrected receipts](automation-after.json) · [Precision rules](precision-propagation.md)

Math Notebook keeps the type of a referenced value through cells, tables and saved records. Formula Studio can re-evaluate a retained irrational dependency in Rust. Automation Studio records the origin of selected fields, conditional criteria and conversion assumptions. A saved v1 flow proof opens for inspection and requires explicit migration before a fresh calculation. Two controlled requests exceeded a 24,576-byte allowance before any worker started, and a smaller flow subsequently completed in the same session. [Value contract](value-contract.md) · [Automation](automation.md) · [Compatibility](compatibility.md)

## Cost of the correction

The same Edge installation ran each production bundle against the same synthetic data, with one warm-up and five measured runs per flow and version. The table reports median execution time inside the flow. The four calculations retained their mathematical outputs. The statistical histogram now exports native integer frequencies. The cumulative byte counter includes transfer metadata in 0.6.1. Physical memory is measured separately. [Paired runs and raw samples](flow-benchmarks.json)

| Local flow | 0.6.0 | 0.6.1 |
| --- | ---: | ---: |
| Finance | 78.0 ms | 96.3 ms |
| Business | 113.4 ms | 128.7 ms |
| Statistics | 26.7 ms | 31.2 ms |
| Seeded simulation | 35.1 ms | 46.7 ms |

The target of less than 100 MB of incremental physical memory in basic mode remains open. The performance ledger covers startup, Standard latency, selective notebook recalculation, transfer size, workers and process shutdown. [Benchmarks](benchmarks.json) · [Windows measurement method](windows-method.md)

The x64 executable ran on physical Windows. In the paired measurement, startup to the first checked result went from 548.3 to 551.5 ms, and selective notebook recalculation went from 830.6 to 845.6 ms. The exported financial automation proof grew from 14,052 to 44,891 bytes with the new value metadata. Both applications closed their observed process trees. [Physical Windows results](physical-windows-results.md) · [Package identity](windows-artifact.json)

## Intelligence and validation limits

Intelligence starts disabled. Reviewed proposals can request scientific expressions, compound interest, length conversion, descriptive statistics or Ohm’s law. These are the five direct capabilities in this revision. The user authorizes execution and Rust computes the result. The three studios also accept proposed declarative documents for review. The local OCR case recognized a printed `2+3` and Rust returned 5 after confirmation. The Edge voice check queried availability in seven languages with the microphone closed and without playing audio. [Gateway and exact operation list](gateway.md) · [Browser observations](intelligence-browser.json)

On December 2, the configured Ollama model directory contained zero manifests and blobs. The Windows inspection found no associated server process, service or listener. Both default Ollama and LM Studio ports refused inventory requests over IPv4 and IPv6. **Trained-model inference remains blocked by an unavailable local dependency.** Provider protocol tests used controlled responses. Real commercial calls, microphone dictation and acoustic playback remain unverified. The investigation preserved the VPN, network policy and Windows protections. [Service diagnostic](local-services-diagnostic.json) · [Real-model record](intelligence-real-model.json) · [Privacy](privacy.md)

The regression covers 25 workspaces, seven locales, the dark navy default, five adaptive profiles, 1,050 directed workspace language comparisons and 42 additional Intelligence comparisons. The first full Edge run passed 265 cases and reported two failures in export-network observers that counted Edge’s internal download interface. The same tests and network observers passed in installed Chrome (267/267) and Linux Chromium (267/267). All 261 inherited cases matched by file and test name. The Node suite passed 100 tests and the packaged Windows application passed all 17 historical checks. LLVM measured 6,823 of 7,107 scientific engine lines covered (96.00%). [First Edge run](edge-first-run.json) · [Regression ledger](regression.md) · [Reproduction](reproduction.md)

On the first attempt, GitHub cancelled the macOS job before allocating an ARM64 runner. Security, Windows and Ubuntu succeeded on that attempt. The workflow history identifies the individual macOS retry on the same commit. [GitHub capacity notice](hosted-capacity.json) · [Jobs by attempt](ci.json)
