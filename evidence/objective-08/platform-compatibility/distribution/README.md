# Hosted package verification

[Português brasileiro](README.pt-BR.md)

The candidate source is [11c8cfc](https://github.com/daniloatila/universal-calculator-dars/commit/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8). The [primary workflow](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) covers the desktop targets, Android, Apple Silicon simulators, device packaging and web assets. The [Intel supplement](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385714375) builds a separate simulator application and matching web archive. The two runs of `f2cbb57` ended in cancellation after the source changed. Their outcomes remain in [hosted-attempts.json](../hosted-attempts.json). Neither run supplies the current candidate.

GitHub reported that it could not allocate hosted runners for two jobs of the [superseded 22526c6 build](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49378158325). Its macOS verification and iOS packaging jobs were cancelled. The [older replay](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49381187683) completed on Linux and Android. A subsequent correction to event probabilities, simulation precision, file imports and translations changed the source. All package and replay checks for this report use the newer revision.

The [e6e3ad6 Android build](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383511026/job/151989547617) received HTTP 429 from Maven Central while fetching Kotlin Gradle dependencies. The source changed again after a separate review of lognormal calculations and failed file imports. The coordinator requested cancellation of the [verification](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383513243), [primary](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383511026) and [Intel](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383517359) runs for that superseded source. Their packages are excluded.

At 20:39 UTC on 14 December 2026 the coordinator requested cancellation of the [superseded Intel job](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49378166527) for `22526c6` to release capacity for the new build. The hosted history records the status observed in GitHub. This cancellation does not establish a simulator defect.

All native packages, simulator replays and browser checks here refer to `11c8cfc` and the web tree published at `98fe12f`. The [web-only correction and final inventory](../../updater/web-fix/README.md) describe the later deployment separately.

The [retained Intel trial](../intel/distribution/replays/49403785707/attempt-2.json) contains a failed touch assertion in a successful workflow. The collector checks the original job, archive, receipt and seven images before recording any later attempt in its own directory. Each surface is evaluated independently.

The [third attempt](../intel/distribution/replays/49403785707/attempt-3.json) repeated the assertion on the same Safari key. Both sets of seven images remain available. The [comparison](../apple-simulators.json) separates DOM activation, WebDriver taps and XCUITest. The iPhone SE Safari assertion failed twice. Initial and replay observations used the same simulator bundle and frontend.

## Method and boundaries

1. Resolve the repository, workflow, review branch, source SHA, run, attempt and job. Preserve unsuccessful attempts, including jobs copied into partial reruns. An uploaded archive alone does not establish a successful test.
2. Match each ZIP's workflow, byte count and SHA-256 with the GitHub artifact record. Verify the archive inventory and all manifest members before examining binary headers. For Android, also match APK and AAB bytes with the build job's input to the emulator job.
3. Verify SLSA subjects with the GitHub CLI, requiring the exact source digest, source ref, distribution workflow, hosted runner, OIDC issuer, invocation URL, filename and SHA-256. Record native signatures separately. Checksums establish byte identity. Attestations bind bytes to the build. Neither supplies an operating system publisher identity or the updater trust roots.
4. Match each replay to the same source, archive ID, archive digest and input package. For Apple, check the browser tarball as well as the simulator bundle. Preserve XCUITest readbacks and frame hashes where present. An emulator or simulator cannot establish installation on a physical device.
5. Compare every retained package with the corresponding [0.9.1 inventory](../../../objective-07/revision-01/artifact-manifest.json). Recompute archive, manifest, file and capture hashes with `--with-cache`. Use the platform matrix to distinguish compilation, installation, execution, upgrades, distribution and formal support.

Only local inspection tools execute in this collection. The package archives remain under `artifacts/objective-08/distribution`. The GitHub jobs used temporary review artifacts. Once they expire, the retained receipts permit consistency checks but a fresh byte-level check requires the original inputs.

The 0.9.1 manifest has a single iOS simulator target. The supplementary Intel hash comparison uses that target's package names. Differences can reflect the changed architecture as well as the new version. The simulator headers and execution checks identify each architecture separately.

## Reproduction

The [AppImage inventory](../appimage-size.json) also uses the installed 7-Zip command line. Its inspection runs locally with the verified archives. It reads the DARS executable into memory for hashing and architecture checks. No application code runs.

Use a Windows environment with Python 3.11 or newer, GitHub CLI with repository and attestation read access, PowerShell, JDK verification tools and Android apksigner. Run the commands from this directory. Use the recorded run IDs for each `--replay` only when the corresponding rendered archive is available.

```powershell
$source = '11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8'
python -B -X utf8 -m unittest -v test_collection
python -B -X utf8 observe.py --source $source `
    --superseded f2cbb5755ba5e871e428c15ba83e81e1ccc3af7c:49377241961 `
    --superseded f2cbb5755ba5e871e428c15ba83e81e1ccc3af7c:49377248622 `
    --superseded 22526c69ef15e8ea82a4176870950d91fea3c8eb:49378158325 `
    --superseded 22526c69ef15e8ea82a4176870950d91fea3c8eb:49378166527 `
    --superseded 22526c69ef15e8ea82a4176870950d91fea3c8eb:49381187683 `
    --superseded e6e3ad6a84daa45c2529fb2dd60fb787814b5a38:49383511026 `
    --superseded e6e3ad6a84daa45c2529fb2dd60fb787814b5a38:49383517359 `
    --superseded e6e3ad6a84daa45c2529fb2dd60fb787814b5a38:49383513243 `
    --build 49385708574 --build 49385714375 `
    --replay 49388606176 --replay 49390925350 --replay 49403785707
python -B -X utf8 collect.py --source $source --build 49385708574 --replay 49388606176 --replay 49390925350
python -B -X utf8 collect.py --source $source --build 49385714375 --intel --replay 49403785707
python -B -X utf8 verify-intel.py
python -B -X utf8 appimage.py --source $source
python -B -X utf8 resume.py --source $source
python -B -X utf8 reconcile.py --source $source --with-cache
```
