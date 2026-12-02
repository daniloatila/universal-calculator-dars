# Windows 0.6.1 test method

[Português brasileiro](windows-method.pt-BR.md)

Use an interactive Windows x64 session with WebView2, the 0.6.0 package identified in the baseline receipt and the 0.6.1 artifact from the audited workflow. The acquisition script verifies the workflow, SHA, PE architecture, version, archive contents, executable and 22 packaged WASM hashes. The reference executable SHA-256 is `fd81e7a025553ebf5ddfcf057beb6d5e0ae8204cfe90011c86e18c174094221f`. Review packages have no stable-release status. [0.6.0 package identity](../integrated-audit/windows-artifact.json)

Run the existing programs from the repository root. In the commands below, the receipt and executable variables are absolute paths, and the candidate digest is the lowercase verified SHA-256. Select a fresh output directory for the paired run.

The Windows executable was produced in attempt 1 of run `46886042025`. The first command below records acquisition at the time. To repeat it after a rerun for a different platform, execute `./evidence/objective-06/revision-01/verify-windows-attempt.ps1` while the hosted artifact is retained. This selects the original attempt and job in the GitHub API and runs every original package check. After expiration, the published digests still permit verification of a previously obtained ZIP and executable. [Attempt-pinned verifier](verify-windows-attempt.ps1) · [Recorded package identity](windows-artifact.json)

```powershell
./scripts/verify-science-windows-artifact.ps1 -ArtifactId $artifactId -RunId $runId -Commit $commit -Version 0.6.1
node scripts/verify-science-desktop.mjs $baselineExe $candidateExe $receipt artifacts/objective-06/revision-01/paired-desktop
node scripts/verify-desktop.mjs --objective-06 --intelligence-revision --exe $candidateExe
node --import ./evidence/objective-06/revision-01/finance-verifier-version.mjs scripts/verify-finance-desktop.mjs --candidate-only $candidateExe $candidateHash artifacts/objective-06/revision-01/finance-offline.json 0.6.1
node scripts/verify-finance-comparison-v041.mjs $candidateExe $candidateHash artifacts/objective-06/revision-01/finance-comparison 0.6.1
```

The historical offline finance verifier admitted versions through 0.6.0. A Node 24 loader extends its version guard to 0.6.1 in memory for this run. The loader checks the SHA-256 of LF-normalized source, requires exactly one replacement and checks the transformed SHA-256. The original executable hash, engine-version checks and financial assertions run against the selected package. [Version adapter and pinned digests](finance-verifier-version.mjs)

The paired test launches both versions consecutively with distinct profiles. It measures first verified Standard result, 12 recalculations, process-tree memory, systemic memory, and exit. Both run the investment notebook, change only the monthly rate, execute the financial automation and explicitly export the proof. Charged intermediate bytes and proof-file bytes measure different quantities. The candidate also runs scientific workspaces and local protocol fixtures. The historical suite records idle measurements before the additional Intelligence checks. Separate fake servers send deterministic replies over numeric loopback. Closing the panel during an unanswered request must close its socket. These observations cover application transport and cancellation. An independent local-provider inventory establishes the actual model availability. [Provider diagnostic](local-services-diagnostic.json) · [Historical benchmark protocol](../integrated-audit/windows-method.md)
