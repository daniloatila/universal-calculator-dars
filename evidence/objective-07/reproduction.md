# Reproduce the development candidate

[Português brasileiro](reproduction.pt-BR.md) · [Installation and prerequisites](../../docs/distribution.md) · [CLI and SDK](../../docs/cli-sdk.md)

1. Check out the source SHA named in the acceptance record. Use the Rust toolchain from `rust-toolchain.toml` and install the matching wasm-bindgen CLI. On Windows the optional project-local toolchain can be selected with `. ./scripts/dev-env.ps1`.
2. Run `cargo test --locked`, `cargo build --release --locked -p dars-cli`, `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` and `npm run build --prefix apps/web`.
3. Run `python tests/verify-distribution-cli.py target/release/dars` (append .exe on Windows), `npm test --prefix apps/web`, `node scripts/cli-catalog.mjs`, `node scripts/build-sdk.mjs` and `node tests/verify-browser-sdk.mjs`. Use an installed Playwright Chromium or select the installed Chrome channel with DARS_BROWSER_CHANNEL=chrome.
4. From apps/web run `npm run test:e2e`, `node tests/distribution.mjs chrome` and `node tests/distribution-native.mjs`. The browser harness serves synthetic examples from loopback. The native UI test substitutes the IPC reply and exercises actual Rust WASM. The separate Windows installation test runs real installers.
5. Run the updater fault and installation rehearsals documented in [updater](updater/) and compare the package hashes. Use a fresh, isolated test identity. Windows MSI install/repair and store/mobile tests belong on the corresponding runner.
6. Run `python scripts/distribution/sbom.py evidence/objective-07/sbom/components.cdx.json --check`. Inspect the source-bound GitHub run, native package manifests, OS code-signing results and attestations individually. The demo publisher accepts only the exact repository, review branch, successful frontend job and matching Actions archive digest. Without the --publish option it only prepares and verifies the tree.

Browser, runner and tool versions affect timings and package bytes. Rebuilding from the same commit alone does not establish byte-level reproducibility.
