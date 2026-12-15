# Contributing to DARS

[Português brasileiro](docs/pt-BR/contributing.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md)

A useful contribution can be a reproducible mathematical counterexample, a translation correction, an accessibility improvement, a clearer example or a focused code change. Search existing issues first. Use artificial data in every public example. For sensitive reports, follow [SECURITY.md](SECURITY.md).

## Get oriented

1. Read the [architecture](docs/en/architecture.md), [calculation conventions](docs/en/mathematics.md) and [roadmap](ROADMAP.md) for the area you want to improve.
2. Follow the [build guide](docs/en/build.md). Start with a focused check such as `cargo test --locked -p dars-core`. The frontend tests need generated WASM and some use the release CLI.
3. Work on a branch with a single purpose. Keep unrelated lockfile updates and formatting changes separate. Preserve the original mission, acceptance history and identifiers of existing tests.

## Make the result reviewable

- **Mathematics.** Keep evaluation in Rust. Parse bounded inputs and return stable errors. Preserve exact values and label approximations. A useful regression includes the expected value from a separate calculation or reference, valid and invalid neighbors and a reason for any tolerance.
- **Interface.** Keep the original expression and normalized input available for review. Test keyboard operation, narrow widths and relevant locales, including right-to-left layout. Preserve the user's selected theme.
- **Data.** Document any new destination, payload, retention, permission or file operation. Opening an imported document should be safe before the user chooses to run it. Avoid adding background activity.
- **Dependencies.** Explain why each dependency is needed, review its license, update the relevant lockfile and verify the resulting package. Keep generated assets, local state and credentials out of version control.
- **Documentation.** Use English for identifiers, commits and primary documentation. Update the corresponding Brazilian Portuguese guide. Check relative links and run the examples you change.

## Submit a change

Run the applicable [maintenance checks](docs/en/maintenance.md). In the [pull request template](.github/PULL_REQUEST_TEMPLATE.md), describe the problem, implementation, commands run, environment and remaining limits. A concise before-and-after example is especially useful for a numerical correction. Include sanitized screenshots only where they clarify the change.

A reviewer should be able to reproduce the result without your machine, personal settings or private inputs. Record unavailable platforms explicitly. A merged contribution does not authorize a stable release, registry publication or distribution signing. The project uses the [Apache License 2.0](LICENSE). Submit only material you have permission to contribute.
