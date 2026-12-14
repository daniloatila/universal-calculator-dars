# Reproduce the corrective review

[Português brasileiro](reproduction.pt-BR.md) · [Original 0.9.0 procedures](../reproduction.md)

1. Use the exact source named in the revision acceptance record. Select the pinned Rust toolchain and wasm-bindgen version. On Windows, `. ./scripts/dev-env.ps1` selects the project-local tools. Run `cargo build --locked --release -p dars-cli`, `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` and `npm run build --prefix apps/web`. Use separate Cargo target directories when building WASM in different checkouts.
2. Run `cargo test --locked -p dars-desktop --lib updater::`, `npm test --prefix apps/web` and `node evidence/objective-07/revision-01/verify-trust.mjs`. Windows can exercise the installation guard and its OS credential store. Turn on the integration fixture only for explicitly selected tests.
3. With Playwright Chromium installed, run `python -B scripts/distribution/verify-update-schedule.py artifacts/objective-07/revision-01/browser-updater`. For installed Chrome set `DARS_BROWSER_CHANNEL=chrome`. The browser runs the built frontend. A test-only stdio adapter carries Tauri method arguments into the Rust manager, which checks a signed loopback feed and writes a disposable journal. The immediate and periodic cases grant permission without clicking Check. The periodic case initially serves a signed manifest for the installed version, then publishes the newer version in the same session. The clock advance applies only to Chromium. Signatures and HTTP run in real time.
4. With Python 3.12 or later and both original Git objects available, run `python evidence/objective-07/revision-01/web/reproduce-before.py artifacts/objective-07/revision-01/before-replay.json`. Add `--review-asset PATH_TO_0.9.1_NSIS` to serve the actual candidate installer. The helper builds the original Rust updater from `7ee67b9` with a test-only adapter and verifies every frontend byte against the published 0.9.0 demo tree from `b2b158b`. The UI made zero feed requests after consent, a six-hour virtual clock advance and a resume event. A separate positive control authenticated both the manifest and the candidate installer through two GETs. [Initial observation](web/before.json) · [Real NSIS replay](web/before-nsis.json)
5. From an empty destination under `artifacts/objective-07/nsis-upgrade-pair-*`, run `python scripts/distribution/package.py windows-test x86_64-pc-windows-msvc DESTINATION`. Use the archived 0.9.0 review installer identified in the package builder, or use the workflow's pinned baseline build. Set `DARS_NSIS_REVIEW_PAIR` to the absolute destination and run `python scripts/distribution/updater-review-windows.py` on physical Windows. The harness verifies installer identities, installs into a fresh per-user directory, executes the signed upgrade, checks documents and reopens the application. It removes only the isolated review installation. The stock candidate keeps its channel roots empty.
6. Run the source and platform checks with `gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f distribution=true -f ios_intel=false`. For already-built packages, use the replay inputs `package_review_run` or `ios_review_run` with the original run ID. Record archive, package and source identity for every replay. [Distribution workflow](../../../.github/workflows/distribution.yml)
7. Run `npm run test:e2e --prefix apps/web` with the Chrome channel for the local suite. The regression collector combines measured job logs, original test identities, exported proofs and current CLI results. Its subcommands are `browser SOURCE`, `formats SOURCE` and `hosted SOURCE RUN`. The physical Windows comparison takes the previous executable, candidate Actions artifact ID, commit and run. [Regression collector](collect-regression.py) · [Windows benchmark](../../../scripts/distribution/physical-windows.ps1)
8. For Pages, run `python evidence/objective-07/revision-01/web-pwa/test-exact.py SOURCE RUN PREVIOUS_DIST` using the published 0.9.0 candidate as the previous distribution. This checks the Actions ZIP digest, inner tarball checksum and PWA upgrade in Chrome before publication. After the Pages deployment, run the public browser probe from `scripts/distribution/probe-demo.mjs`, followed by `python evidence/objective-07/revision-01/web-pwa/record-live.py PUBLISH_RECEIPT`. The last command compares the deployed runtime files with the same CI tree. [Pre-publication result](web-pwa/pages-preflight.json)

## Match the recorded builds

The [package run](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49291027853) used `e7088da`. The [verification push](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49291863792) used `d77e0da`. Compare the two revisions with `git diff --name-only e7088da d77e0da`. Only the generated inventory changes. Use the full hashes from [source-identity.json](source-identity.json) for the collectors. Keep fresh local results in a disposable checkout. A fresh build can have a different file digest.

For step 5, use the package source and the revision's [receipt helper](native/physical-receipt.py) under the same relative path. After building the frontend, run `python -B evidence/objective-07/revision-01/native/physical-receipt.py --snapshot before`. Repeat with `--snapshot after` immediately after creating the installer pair. Once the rehearsal finishes, pass the two directory names as `physical-receipt.py PAIR RUN`. PAIR is relative to `artifacts/objective-07`. RUN is relative to its `updater-rehearsal` directory. The helper compares the two snapshots and the installer manifest and checks the installed versions. The UI-only supplement uses `node apps/web/tests/distribution-native.mjs OUTPUT.json` and simulated Tauri status. The signed transport test in step 3 exercises the Rust implementation.

For the change between two 0.9.1 builds, fetch the gh-pages history, then run `python -B evidence/objective-07/revision-01/web-pwa/verify-cache-transition.py`. The supplementary suite uses the original public tree at `bd528d4` and the staged candidate tree. It changes only the expected previous source in memory and records both test hashes. Neither set of runtime files is edited. The standard 0.9.0 upgrade test keeps its original pin. [Cache transition](web-pwa/cache-transition.json)

The first Windows pair belongs to the full physical regression. The reviewed executable came from artifact `16755705090` on attempt 1 of the verification run. The baseline is artifact `16064754617`. These IDs describe the retained receipts even after temporary downloads expire. For two more pairs, repeat `node scripts/verify-science-desktop.mjs BASELINE_EXE CURRENT_EXE VERIFIED_PROVENANCE OUTPUT` with the same files and fresh output folders. Then run `python -B evidence/objective-07/revision-01/native/paired-runs.py FIRST SECOND THIRD` with the three directories containing baseline.json and candidate.json in collection order. The [measurements](windows/paired-runs.json) retain all 72 interaction durations.

To check the packages with the retained local SDK and installer files while Actions artifacts are available, use the original IDs below. After temporary archives expire, the matrix, attestations, hashes and captures identify the runs. A new build gets new identifiers.

```powershell
python -B evidence/objective-07/revision-01/distribution/collect.py --source e7088da8af732d4da2050efe400095dc8ac9127c --build 49291027853 --replay 49293802179 --replay 49306352407
```

The additional Intel check used the x86_64 simulator and frontend from run `49300626705`. Its [first observation](ios-ipados/intel-supplement/initial.json) records the two archive IDs and digests. The [second observation](distribution/replays/49317655121/ios-ipados/observation.json) records the actual inputs and touch results. To compare these receipts without downloading the archives, run the following from the repository root. This check is independent of the primary ARM simulator rows.

```powershell
python -B evidence/objective-07/revision-01/distribution/verify-intel.py
```

## Verify the evidence commit

On the commit containing this report, use PowerShell with Git and an authenticated GitHub CLI. The commands read the existing Actions run without starting a build, publishing a package or changing the branch.

```powershell
$delivery = git rev-parse HEAD
$run = gh run list --workflow ci.yml --event push --commit $delivery --branch codex/objective-07-distribution-updates --json databaseId --jq '.[0].databaseId'
python -B evidence/objective-07/revision-01/verify-acceptance.py --delivery $run
```

The verifier matches the workflow SHA, event and branch, checks all four required jobs, verifies ancestry and unchanged product inputs, and compares the recorded inventory hashes. The [acceptance record](acceptance.json) holds the earlier source checks. A commit's own hash becomes available only after Git creates it.
