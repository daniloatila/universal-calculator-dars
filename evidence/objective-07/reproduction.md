# Reproduce the development candidate

[Português brasileiro](reproduction.pt-BR.md) · [Installation and prerequisites](../../docs/distribution.md) · [CLI and SDK](../../docs/cli-sdk.md)

1. Check out the source SHA named in the acceptance record. Use the Rust toolchain from `rust-toolchain.toml` and install the matching wasm-bindgen CLI. On Windows the optional project-local toolchain can be selected with `. ./scripts/dev-env.ps1`.
2. Run `cargo test --locked`, `cargo build --release --locked -p dars-cli`, `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` and `npm run build --prefix apps/web`.
3. Run `python tests/verify-distribution-cli.py target/release/dars` (append .exe on Windows), `npm test --prefix apps/web`, `node scripts/cli-catalog.mjs`, `node scripts/build-sdk.mjs` and `node tests/verify-browser-sdk.mjs`. Use an installed Playwright Chromium or select the installed Chrome channel with DARS_BROWSER_CHANNEL=chrome.
4. From apps/web run `npm run test:e2e`, `node tests/distribution.mjs chrome` and `node tests/distribution-native.mjs`. The browser harness serves synthetic examples from loopback. The native UI test substitutes the IPC reply and exercises actual Rust WASM. The separate Windows installation test runs real installers.
5. Run the updater fault and installation rehearsals documented in [updater](updater/) and compare the package hashes. Use a fresh, isolated test identity. Windows MSI install/repair and store/mobile tests belong on the corresponding runner.
6. Run `python scripts/distribution/sbom.py evidence/objective-07/sbom/components.cdx.json --check`. Inspect the source-bound GitHub run, native package manifests, OS code-signing results and attestations individually. The demo publisher accepts only the exact repository, review branch, successful frontend job and matching Actions archive digest. Without the --publish option it only prepares and verifies the tree.

Browser, runner and tool versions affect timings and package bytes. Rebuilding from the same commit alone does not establish byte-level reproducibility.

The browser receipt collector reads a completed local Playwright JSON report, Node log, offline checks and four-flow proof replay from the ignored Objective 07 staging area. The source CI collector reads the selected GitHub run. The format oracle retains the 0.6.2 dimensional expectations and updates only the required engine version. The Windows pair wrapper requires the exact source, run, artifact ID and verified previous executable. [Local browser](integrated-audit/browser-receipt.py) · [Hosted suites](integrated-audit/collect.py) · [Format oracle](integrated-audit/current-formats.py) · [Windows pair](../../scripts/distribution/physical-windows.ps1)

## Original packages and hosted test replays

The acceptance record identifies the source of the reviewed packages. The corrected CI probes are in a later commit on the same branch. Use the first command for a full matrix on the review branch. The second retrieves the APK, AAB and Linux packages from their original run, verifies the archive and individual package hashes and repeats the UI checks. Actions artifact retention limits apply. [CI by revision](integrated-audit/verification-ci.json)

~~~shell
gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f distribution=true -f ios_intel=false
gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f package_review_run=47832592130
~~~

Give simultaneous WASM builds in different checkouts separate Cargo target directories. The per-tool Rust builds use the same intermediate filename with different Cargo features. Set CARGO_TARGET_DIR to a distinct absolute path for each checkout.

The candidate Apple package comes from run 47834126992. The replay restores the simulator application and frontend from that run, verifies their hashes and uses Apple XCTest to operate the app and Safari keypads. Results record availability per device family and instrument. To compare results across runs, also review all 20 package subjects and the GitHub runner-capacity annotations.

~~~shell
gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f ios_review_run=47834126992 -f ios_intel=false
python -B evidence/objective-07/integrated-audit/cross-run.py 50deaefb61cffbbd3b0a7f8369765798c5b0eda7 47832592130
~~~
