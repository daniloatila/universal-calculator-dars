# CLI and packaged SDK audit

[Português brasileiro](README.pt-BR.md) · [API and examples](../../../docs/cli-sdk.md) · [First run](first-round.json) · [Source identity](identity.json)

**All 191 catalog operations across 22 engines** completed in the Windows release CLI, an independent Rust client and the packed browser SDK. One valid request per operation exercises integration. The [mathematical audit](../mathematical-audit/README.md) separately checks reference calculations.

| Check | Evidence |
| --- | --- |
| Catalog | [191 operation identifiers](catalog.json) agree with the CLI schema and the web catalog. Initially the SDK rejected nine optimization expressions as `invalid_input`. The corrected catalog uses expression input for those methods and preserves encoded JSON for linear programming. |
| CLI | [Command contract](cli/verification.json) covers arguments, bounded UTF-8 stdin, usage errors, exact rational text, proof replay, altered proofs and historical versions. The POSIX signal test is inapplicable on Windows. |
| Rust | The [external client](sdk/rust.json) unpacked the local crates, verified their recorded Git revision and Apache license, checked all 82 registry dependencies against the workspace lock and matched all 191 CLI proofs. The consumer compiled the packages offline. |
| JavaScript | The [package probe](sdk/verification.json) installed the local tarball offline with lifecycle scripts disabled, exercised same-origin browser workers, cancellation and recovery, an independent host with zero updater calls, and Vite development and production. All 45 emitted files passed hash checks. A deliberately changed file in the temporary install failed the integrity check. |
| TypeScript | The [strict consumer](sdk/browser.json) compiled the shipped example and a separate client with TypeScript 5.9.3, ran both in Chromium, loaded 22 WASM modules, serialized and parsed 191 proofs and observed zero external requests. The example returned `27021597764222980/3`. |

The browser comparison checks results and selected proof metadata, including units, domain, version and error fields. The SDK can add transfer metadata. Numeric values in approximate JSON results allow a relative error of 10⁻¹⁰ without an absolute floor. Thirty numeric fields differed, with maximum relative discrepancy below 1.38 × 10⁻¹⁵. The receipt records every differing field. Exact results must agree.

The [first run](first-round.json) at `f2cbb57` and [second run](prior-22526c6/identity.json) at `22526c6` produced matching CLI, npm archive and request vector hashes. The Rust source trees matched. Crate hashes changed because the archives include the Git revision. The corrected build at `11c8cfc` changed the Rust sources, CLI, npm archive and proof vectors. The [comparison](identity.json) records both sets of inputs. All 191 operation descriptors stayed the same. No registry publication occurred.

**The first Rust consumer run during decimal corrections failed.** For a standard normal distribution on [−1, 1], the consumer returned 0.6826894921098856 and the rebuilt CLI returned 0.6826894921370861. The shared build directory still listed the earlier sources, omitting the new decimal query module. The [consumer harness](../../../scripts/objective-08/cli-sdk/rust.py) now compares all 85 packaged Rust source files under `src/` with the checkout and compiles each run in a fresh temporary target directory. The full rerun matched all CLI proofs under the original exact equality check.

## Reproduce

From a committed checkout with the project toolchain, dependencies, local Chromium and generated WASM available, run the following in PowerShell 7.4 or newer. The script builds a release CLI, checks the catalog, compiles the SDK, packages both crates, generates Rust API documentation and runs the clients. It writes generated data under `artifacts/objective-08/` and `target/`, and updates the CLI and SDK receipts in this directory.

```powershell
pwsh -NoProfile -File scripts/objective-08/cli-sdk/verify.ps1
```

With the [mathematical receipts](../mathematical-audit/README.md) available, `python -B scripts/objective-08/cli-sdk/identity.py` checks the Git objects, archive hashes and proof vector hashes for the review builds. The checkout must include the history of the recorded revisions. The browser tests used Chromium on Windows. Other host combinations require their own evidence.
