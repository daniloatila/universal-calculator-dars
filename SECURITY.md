# Security policy

[Português brasileiro](docs/pt-BR/security-policy.md) · [Privacy](PRIVACY.md) · [Candidate audit](evidence/objective-08/security.md)

## Scope

The current review covers the 1.0.0 candidate on `codex/objective-08-global-audit`. There is no supported stable 1.x distribution yet. Identify the exact source commit and package hash when comparing builds. A development installer, checksum or CI attestation does not establish production trust.

## Report a suspected vulnerability

1. Check the repository's [Security tab](https://github.com/daniloatila/universal-calculator-dars/security). Use **Report a vulnerability** if GitHub offers a private form. Private reporting was unavailable at the review date.
2. If no private form appears, request a confidential channel from the maintainer. A public issue should contain only that request. Withhold technical details, files, personal data and secrets until a private channel has been agreed.
3. Share the affected revision, operating system, impact, preconditions and a minimal synthetic example privately. Do not upload working credentials, private proofs or system dumps. Revoke an exposed key at its provider.

Maintainers should reproduce the issue in isolation, document affected versions, add a regression, review the patch and coordinate disclosure. Review every affected artifact and update channel. Keep distribution paused if authenticity or safe recovery is in doubt.

## Safe handling

Treat imported recipes, AI output and shared proofs as untrusted. Check formulas, units, data sources and versions before replay. Export your work before installing an update. If the OS rejects an installer, stop and verify its provenance and signature. Keep system protections enabled. The [release procedure](evidence/objective-08/release-readiness/signing.md) separates test material from production keys.
