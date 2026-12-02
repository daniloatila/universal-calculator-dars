# Compatibility in 0.6.2

[Português brasileiro](compatibility.pt-BR.md)

## Stored calculations

Opening a saved `dars-flow-proof` v1 or v2 displays its recorded outputs as history and disables Run. A v1 proof offers **Prepare a version 2 copy**. A v2 proof offers **Prepare a new calculation**. Both actions produce an editable flow. A subsequent Run evaluates the copy using 0.6.2, and preserves the original file. An old proof of 25 m/s² can therefore be inspected even though its unit fails validation on a fresh calculation. [Automation Studio](../../../apps/web/src/automation-studio.tsx)

A standalone v2 `dars-flow` opens for editing with a notice to review compound target units before calculating. New `dars-flow-proof` v3 receipts retain the flow, typed values, step trace, outputs and source hashes. An explicit replay compares these fields. The numerical method and engine version remain available in the individual Rust proofs. [Flow interpreter](../../../apps/web/src/automation-flow.ts)

Formula Studio keeps the original result and Rust proof available for inspection. The saved 5/2 USD/s formula can be recalculated in the library by explicit command. A 0.6.1 proof using the historical affine alias `degC^1` opens for inspection. Verify and Run stay disabled with the historical definition, and the UI explains that a new calculation requires units supported by the current version. [Formula reader](../../../apps/web/src/formula-library.ts) · [Currency fixture](../../../apps/web/tests/fixtures/formula-money-rate-061.json) · [Temperature fixture](../../../apps/web/tests/fixtures/formula-temperature-061.json)

## Edge downloads

The two 0.6.1 export tests observed a separate Edge downloads page inside the browser context. The observer now attributes `edge://downloads-hub`, `edge://resources` and `edge://fileicon` to that privileged top-level frame. It also recognizes the frame's first navigation to the exact downloads-hub document. Requests from the application, its frames, a service worker or an unknown frame still undergo the external-request check. The recorded counts omit file names, paths and parameters. [Prior Edge run](../revision-01/edge-first-run.json) · [Observer](../../../apps/web/tests/fixtures/export-network.ts)

The Date & Time and Standard exports ran in installed Edge against the retained 0.6.1 bundle and the 0.6.2 production bundle. A third test issued a cross-origin request from a test page and intercepted it locally before transmission. The two candidate exports and the control passed. Date & Time recorded 45 downloads-interface requests and Standard recorded 50. Both exports recorded zero external requests. This observation covers the tested Edge version, the two exports and the browser context. [Physical Edge results](edge-exports.json)

## Windows and existing limits

To repeat the Edge checks on an existing production build, run the following commands in PowerShell.

```powershell
$env:DARS_BROWSER_CHANNEL = 'msedge'
npm run test:e2e --prefix apps/web -- --grep "Date & Time exports bundled time-zone provenance|Standard exports localized originals|Export network observer records"
```

The Windows checks use the x64 executable downloaded from the audited source workflow. The acquisition verifier checks the selected GitHub Actions attempt, binary version, archive and executable digests, and the 22 bundled WASM hashes. The live WebView2 test reads back all 22 WASM assets and exercises both compound-unit cases and their invalid target units. The financial tests accept 0.6.2 through their normal command-line entry points. [Artifact identity](windows-artifact.json) · [Windows results](windows-regression.json) · [Exported Windows proofs](windows-dimensional-proofs.json)

From the repository root, use the numbers from the artifact receipt and the absolute path to the original 0.6.1 executable to repeat the Windows suite while the hosted review artifact is available. [Physical test runner](verify-windows.ps1)

```powershell
./evidence/objective-06/revision-02/verify-windows.ps1 -ArtifactId $artifactId -RunId $runId -RunAttempt $attempt -Commit $sourceCommit -BaselineExe $baselineExe
```

The previously documented trained-model dependency remains open. The five direct AI operations and the disabled-by-default setting retain their existing contracts. The native transport exercises use synthetic loopback responses. The run included no trained-model process or commercial inference. Long-term RAM retention, incremental physical RAM below 100 MB, and proof and intermediate growth remain open. [0.6.1 provider diagnosis](../revision-01/intelligence-real-model.json)
