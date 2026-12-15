# Security review of the 1.0.0 candidate

[Português brasileiro](security.pt-BR.md) · [Reporting policy](../../SECURITY.md) · [Scope and hashes](security-audit/audit.json) · [Component inventory](security-audit/components.cdx.json)

Reviewed `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` on Windows x64 on 2026-12-14. The [repeatable audit](../../scripts/objective-08/security.py) used the locked Rust graph with cargo-audit 0.23.0, refreshed RustSec metadata (1,645 advisories), rejection of yanked crates, both npm lockfiles and actionlint. No matching vulnerability was reported by those scans. Warnings are tracked separately. They are not a guarantee about unexamined generated, system or installer code.

| Advisory | Dependency and evidence | Decision |
| --- | --- | --- |
| [RUSTSEC-2026-0543](https://rustsec.org/advisories/RUSTSEC-2026-0543.html) | `chrono 0.4.45` occurs in resolution metadata via `serde_with`, absent from the all-target dependency tree in this build. | Maintenance warning. Recheck if features change. Keep the resolver's lockfile intact. |
| [RUSTSEC-2024-0370](https://rustsec.org/advisories/RUSTSEC-2024-0370.html) | `proc-macro-error 1.0.4` through `glib-macros` and `gtk3-macros`. Used during host compilation. | Unmaintained build dependency. Retain checksums and minimal CI permissions. Track upstream migration before accepting a new GTK dependency. |
| [RUSTSEC-2024-0429](https://rustsec.org/advisories/RUSTSEC-2024-0429.html) | `glib 0.18.5` has an unsound `VariantStrIter`. A literal search for the iterator and `array_iter_str` in the locked Rust sources found only glib's own three source files. | No downstream caller identified. Keep this path out of application code and repeat on dependency changes. Macro expansion, FFI and generated code limit this negative result. Upgrade the compatible GTK stack together and retest on Linux. |

## Boundaries exercised

- [Inputs and files](security-audit/input-review.md) trace CSV, JSON, XLSX, shared formulas, automation, notebooks and imported proofs. [Invalid import tests](internationalization/imports.json) cover strict text decoding and retention of earlier results. The Rust parser handles math. A proposal cannot supply host code to run.
- [Privacy](privacy.md) covers provider grants, cancellation, credentials, OCR and persistence. The webview CSP starts with `default-src 'none'` and restricts connections and workers to self. The Tauri capability list is empty. Registered native commands remain privileged and require their own argument validation.
- External Actions are pinned by commit. Normal checks use read access. The dedicated attestation job needs OIDC and attestation write permission. The candidate workflows contain no authorized production signing credentials. A successful build does not establish code signing.
- [Updater ledger](updater/updater-regression.json) maps signed metadata, target binding, replay, minimum versions, tampering, interruptions, process coordination, export, offline recovery and isolated installation. [Scheduler tests](updater/web/scheduler.json) distinguish a failed transfer with a cached block from a successful check carrying an installer warning. The first uses backoff. The second keeps the four-hour interval.
- [Production gate](release-readiness/signing.md) remains closed. Both official roots are empty. Do not export ephemeral keys, treat a checksum as an identity or weaken OS protections. Re-run vulnerability scans and verify the final signed bytes before any stable release.

The [repeat audit](security-audit/web-fix.json) at `a2722b8` confirmed the same three lockfile hashes, warning set and zero matching Rust and npm vulnerabilities. It checked the workflows present in that revision. The [web policy regression](updater/web-fix/README.md) covers an offline choice made while an update was pending.

The final check covered the [package source](security-audit/recheck/audit.json), [corrected web source](security-audit/recheck/web-fix.json) and [verification workflow at d299956](security-audit/verification.json) with 1,650 RustSec advisories at `e38d1f9`. Each returned zero vulnerability matches for Rust and both npm graphs. The same three warnings remain. A trial version of the collector reused a dependency name when choosing where to save the result. We separated the report name, made the output directory creation explicit and reran all three checks. The earlier receipts remain available.

## Repeat the three checks

Use a disposable, full-history clone with the evidence branch fetched from origin. The audit script is part of the delivery. Restore just that file into the earlier checkout. Git keeps it as an untracked file across the three revisions. Use Python 3.11 or later, the project toolchain, npm, cargo-audit 0.23.0 and actionlint 1.7.12 on PATH. Allow network access for the locked dependencies, RustSec database and npm audit. The three revisions share their lockfiles. Record the database revision on each run because advisories may change.

```sh
git switch --detach a2722b8a5c0390441436f0a4c7748c14be114ad3
git restore --source=origin/codex/objective-08-global-audit --worktree -- scripts/objective-08/security.py
cargo fetch --locked
python -B scripts/objective-08/security.py --web-fix
git switch --detach 11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8
python -B scripts/objective-08/security.py
git switch --detach d2999567a21e89eff7187e3b9f6bdd3fe1d17328
python -B scripts/objective-08/security.py --verification
```
