# Getting help with DARS

[Português brasileiro](docs/pt-BR/support.md) · [User guide](docs/en/user-guide.md) · [Installation](docs/distribution.md) · [API](docs/cli-sdk.md)

## Start with the symptom

| Symptom | First check |
| --- | --- |
| A decimal or function fails to parse | Check the selected language. Enter ungrouped numbers. In Brazilian Portuguese use `root(-32;5)`. The canonical CLI form is `root(-32,5)`. |
| Two answers appear different | Compare the exact view, source values, units, rounding and domain. Inspect the [mathematical conventions](docs/en/mathematics.md). |
| An advanced workspace is unavailable offline | Check **Operations** and local diagnostics. A browser needs the relevant engine and language assets cached. The packaged build includes local assets. |
| An import fails | Keep the original. Try a small synthetic file with the same format and verify encoding, delimiter, schema and memory budget. |
| Replay fails | Preserve the first record. Check the exact engine version and record format. Data Lab also needs the original source bytes. |
| Work is slow or cancelled | Inspect the active profile and workload. Try fewer rows, plot points or simulation samples in a copy. This changes the workload and may change the result. |
| A platform blocks an installation | Record the package name, version and warning text. Consult the [distribution notes](docs/distribution.md). Keep platform protections enabled. |

## Ask for help

For a reproducible non-sensitive defect, search existing issues and use the [bug report](.github/ISSUE_TEMPLATE/bug_report.md) in the repository's Issues area when available. For a missing capability, describe the use case in a [feature request](.github/ISSUE_TEMPLATE/feature_request.md). Questions about building or modifying the code belong with the [contribution guide](CONTRIBUTING.md).

Include the version or commit, platform, module, language, short synthetic input, expected result and actual result or error code. For a numerical concern, provide an independent reference and explain the precision needed. Recreate the problem with artificial data before sharing a screenshot or proof. An exported record can contain the full original input.

For a suspected security problem or exposed private data, use the [security reporting guidance](SECURITY.md). Keep sensitive details out of public issues, comments and screenshots. Never include credentials, personal financial data, private files or raw system logs.

## Support scope

The current review concerns the 1.0.0 candidate. Check the exact build and platform evidence for your environment. A source build, a tested installer and a signed production release can have different availability. Historical records may be inspection-only. The project offers no guaranteed response time, long-term support period or individual financial, tax or engineering advice.
