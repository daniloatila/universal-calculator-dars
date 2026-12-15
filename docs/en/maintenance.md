# Maintainer guide

[Português brasileiro](../pt-BR/maintenance.md) · [Build](build.md) · [Contributing](../../CONTRIBUTING.md) · [Support](../../SUPPORT.md)

## Reproduce a reported defect

1. Record the revision, OS, browser or WebView, module, operation, locale and profile. Preserve the smallest synthetic input that reproduces the problem. For dates, include the zone and ambiguity setting. For simulations, include the seed and sample count.
2. Identify the relevant layer using the [architecture diagrams](architecture.md). For mathematical discrepancies, run the same canonical request in the CLI and an isolated WASM engine. Compare both with an independent reference. A locale-only failure may originate in entry normalization or display.
3. Add a regression with its own identifier. Retain the original failure and the expected result or error. Include invalid domains and nearby valid inputs. Rebuild affected artifacts before retesting.
4. For public evidence, record the source revision, tool versions, method, result, remaining limits and artifact hashes. Keep raw logs and generated material under ignored paths. Redact account, device and local directory identifiers.

## Check a change

Follow [Build](build.md) first. Select the relevant checks from this table. Use `target/release/dars.exe` on Windows and `target/release/dars` on Linux or macOS.

| Change | Local check |
| --- | --- |
| Core arithmetic and boundaries | `cargo test --locked -p dars-core` |
| Advanced evaluators | `cargo test --locked -p dars-universal --lib` and the appropriate [independent reference](../../tests/) |
| Rust style and warnings | `cargo fmt --all -- --check` and `cargo clippy --locked --all-targets -- -D warnings` |
| Capability registry | `node scripts/cli-catalog.mjs` and [package consumer checks](../../evidence/objective-08/cli-sdk/README.md) |
| Web contracts | `npm run typecheck --prefix apps/web` and `npm test --prefix apps/web` |
| UI or localization | Rebuild web assets, then `npm run test:e2e --prefix apps/web`. Review both directions, narrow widths, keyboard access and source notation. |
| Desktop integration | Rebuild the web distribution before `cargo test --locked -p dars-desktop`. Confirm native behavior on each platform claimed. |
| Performance | Preserve the workload, build mode, hardware, cold or warm state and complete sample set. Retain adverse results. Compare equivalent operations and precision. |

The root workspace's default members exclude the desktop crate. Check the [CI workflow](../../.github/workflows/ci.yml) for platform-specific tasks, independent reference dependencies and current job definitions. A successful compilation only establishes that an artifact was produced.

## Dependencies and recovery

- Inspect `Cargo.lock`, `apps/web/package-lock.json`, the Rust feature set and the pinned WASM binding version. Review upstream changes, license impact, dependency provenance, build scripts and permission changes before adoption. Keep unrelated upgrades separate.
- If a locked package becomes unavailable, retain the failing resolution and identify the smallest compatible replacement. Review the lockfile diff and regenerate affected interfaces. Repeat dependency, license, SBOM and regression checks for the changed inputs. Record any unavailable advisory source.
- For a stale preview, stop the local preview server, rebuild WASM and web assets in order, and verify the reported build on a separate test profile. Preserve user data and exported records. A clean checkout can distinguish stale output from a source defect.
- If a candidate fails a verification step, preserve the failed receipt, identify the last verified source and reproduce the failure. Keep the previous package available for comparison. Changes to update-channel trust, production signing and public distribution follow the separate [distribution process](../distribution.md).

## Close the review

Check that package versions, embedded engine versions and the documented API agree. Confirm changed translations, links and runnable examples. Review the file inventory for generated content, credentials and private inputs. Record migration or replay limitations and update technical notes in both languages. Keep source review, artifact generation, installation tests and release authorization distinct.
