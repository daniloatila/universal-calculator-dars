# Reproduce the 1.0.0 candidate audit

[Português brasileiro](reproduction.pt-BR.md) · [Build prerequisites](../../docs/en/build.md) · [Product identity](release-readiness/source-identity.json)

Use the evidence branch for the scripts and `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` for the packages. The [web correction](updater/web-fix/README.md) uses `a2722b8a5c0390441436f0a4c7748c14be114ad3`. Compare source paths before using a later checkout. A later evidence commit can change guides, scripts and receipts. Keep raw results under the ignored `artifacts/objective-08/` directory. Record any toolchain change, browser revision, target or missing input. Synthetic fixtures are sufficient. Do not enable production policies, onboard a model or alter system protections.

## Source and local suites

```sh
git diff --exit-code a2722b8a5c0390441436f0a4c7748c14be114ad3 -- apps crates Cargo.lock Cargo.toml rust-toolchain.toml
cargo fmt --all -- --check
cargo build --locked --release -p dars-cli
npm ci --prefix apps/web --ignore-scripts
node scripts/build-wasm.mjs
npm run build --prefix apps/web
cargo test --locked --workspace
cargo clippy --locked --workspace --release --all-targets -- -D warnings
node -e "require('node:fs').mkdirSync('artifacts/objective-08',{recursive:true})"
npm test --prefix apps/web > artifacts/objective-08/node.log
npm run test:e2e --prefix apps/web
node -e "require('node:fs').copyFileSync('apps/web/test-results/report.json','artifacts/objective-08/chrome.json')"
node tests/verify-simulation-targets.mjs target/release/dars.exe
node scripts/verify-automation-flows.mjs artifacts/objective-08/flows.json
node scripts/verify-capability-session.mjs artifacts/objective-08/session.json
node tests/verify-web-offline.mjs > artifacts/objective-08/offline.log
node apps/web/tests/distribution-native.mjs
```

Windows used Chrome via `DARS_BROWSER_CHANNEL=chrome`, with three Cargo jobs. Substitute the appropriate CLI filename on Unix. Use a clean test profile and the target browsers already provisioned for testing. The independent Python simulation suite uses NumPy and SciPy. Run `python -B tests/verify-simulation.py target/release/dars.exe`. Windows credential and installer tests require a dedicated isolated review setup. The desktop release run used `cargo test --locked --release -p dars-desktop --lib -- --include-ignored` with synthetic data.

- [Math vectors, metamorphic properties, malformed requests and cross-target tolerances](mathematical-audit/README.md) · [Client and catalog commands](cli-sdk/README.md)
- [Browser identities](integrated-audit/case-ids.json) · [Historical mapping](integrated-audit/tests.json) · [Accessibility](accessibility/README.md) · [Language and import procedures](internationalization/README.md)
- Run `cargo llvm-cov --locked -p dars-core --json --output-path artifacts/objective-08/core-verified.json` and `cargo llvm-cov report --text --output-dir artifacts/objective-08/verified-lines`. The earlier control excluded the new preflight integration tests. Compare the five source file hashes and keep all lines in the denominator.
- Follow the [three source-specific audit commands](security.md#repeat-the-three-checks) to refresh the advisory data. Record database revision and date. Verify the offline notices with `python -B scripts/objective-08/notices.py --check`. Check navigation with `python -B scripts/objective-08/links.py`.
- `node scripts/objective-08/voice-ocr.mjs` exercises the synthetic image path and inventories platform capabilities. Only add `--play-local-result` for a permitted local speech playback. The inventory and provider tests never require a real personal key.

## Hosted, installed and published bytes

The [package-source workflow](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385710668) is separate from [packaging](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) and [Intel simulator work](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385714375). A new build starts a new evidence chain. CI artifacts expire. Match source, attempt, architecture, artifact ID and both archive and unpacked hashes before execution.

- [Windows collector](../../scripts/distribution/physical-windows.ps1) uses `-ArtifactId 16807197979 -RunId 49385710668 -RunAttempt 1 -Commit 11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8 -Phase all` plus `-BaselineExe` pointing to the independently verified 0.9.1 binary. The hosted executable and the physical NSIS rehearsal are separate builds. [NSIS input and receipt checks](updater/native/physical-receipt.py) · [Physical installation](updater/windows/physical-upgrade.json)
- [Network schedule](updater/update-scheduling.md) uses `python -B scripts/distribution/verify-update-schedule.py artifacts/objective-08/browser-final`. It combines a real Rust verifier and loopback peer with test-only IPC and clock advancement. Use `python -B evidence/objective-08/updater/native/reconcile.py` after producing the signed test, Windows and browser receipts.
- The [PWA exact-byte runner](updater/web-pwa/test-exact.py) takes source, packaging run and an unpacked copy of `cf873b8224921ead42032a205f4af5ec05d19c5e:candidate`. [Same-version migration](updater/web-pwa/verify-cache-transition.py) compares an actual earlier Pages tree with the dry-run tree. [Live confirmation](updater/web-pwa/public-publish.json) binds the published tree and resource set. These tests need no new deployment.
- Use `integrated-audit/historical.py SOURCE`, `integrated-audit/collect-regression.py browser SOURCE`, `formats SOURCE` and `hosted SOURCE RUN` from this folder with Python after building the local receipts. Run `integrated-audit/verify-regression-ledger.py SOURCE` last. Restore the matching private inputs or regenerate them. Missing inputs are a reproduction limit. Do not copy old success flags into a new run.

## Rendering and memory

Run `node scripts/objective-08/history-control.mjs` on the current Vite build. The control disables memoization of the same rows without changing the application checkout. Keep all alternated pairs. [Rendering receipt](performance/standard-render.json) · [Original memory protocol](../objective-02/revision-02/memory-debt.pt-BR.md) · [Benchmark index](benchmarks.json)

Keep long-running memory and latency phases separate from compilation. Treat controlled slowdowns as simulations. Never infer physical incremental memory from process-private committed bytes or total shared working sets.

## Reconcile the review

The additional Ubuntu run used verification commit `e5a7704e145213e9b4c58e7b5fcec1a2ce55d069`. Run `python -B scripts/objective-08/math/coverage.py target/release/dars.exe` to replay its 179 supplemental requests locally. To measure lines use the scientific coverage step in [CI](../../.github/workflows/ci.yml) on Ubuntu. The [comparison](integrated-audit/extra-coverage.json) records both line denominators and paths.

With repository history, GitHub CLI read access and both job logs still available, run the following commands from the repository root. The last two scripts use local receipts. Use a disposable checkout when regenerating evidence.

```sh
python -B scripts/objective-08/coverage-receipt.py 49403820726
python -B scripts/objective-08/benchmarks.py
python -B scripts/objective-08/consolidate.py
```

To check the committed [manifest](release-manifest.json) against Git without rebuilding, run `python -B scripts/objective-08/verify-manifest.py HEAD` with the complete history. This covers the evidence and screenshots. Compare the downloaded packages separately with the [artifact inventory](platform-compatibility/artifact-manifest.json).

The historical collectors that assert an exact application tree must run on the package revision with the evidence scripts available. In particular the original `apps/web/tests/distribution.mjs` belongs to `11c8cfc`. The revised test detects a real failure on that original worker. See the [web comparison](updater/web-fix/README.md) for the negative control and the exact same-version migration.
