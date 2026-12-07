# Verifying a candidate artifact

[Português brasileiro](README.pt-BR.md) · [Artifact manifest](../artifact-manifest.json) · [Source CI](../integrated-audit/source-ci.json) · [Distribution guide](../../../docs/distribution.md)

Start with a file's platform, package type, source commit and Actions run. The GitHub API lists the artifact ID, size, archive digest and expiration. The package receipt records the SHA-256 of each file inside the archive. The collector checks every file before extracting platform metadata. A PE, ELF or Mach-O header provides independent evidence of the shipped CPU architecture. The smoke-test record identifies which installation and lifecycle operations actually ran.

For a GitHub-attested candidate file, run `gh attestation verify <file> --repo daniloatila/universal-calculator-dars` and check the source commit and workflow identity in the verified predicate. Compare the SHA-256 of the local file with the corresponding subject digest. Hosted CI applies OIDC only to the dedicated attestation job in the review branch. The signed release policy, operating-system trust and notarization have separate authorities. [Signing policy](../signing-policy.md)

Each current native package has an `attestation_receipt` in the manifest when the verified subject matches its run, commit, name and SHA-256. Historical package receipts have their own list. Use `restore-native.py RUN TARGET [TARGET ...]` to verify the downloaded archive and every member, then `verify-native.py RUN` to check the SLSA statements against the expected source, hosted workflow and OIDC issuer. [Verification scripts](verify-native.py)

The staged update rehearsal uses generated test signing keys and a separate product identity. Its local NSIS binaries come from a Windows build. The source-bound GitHub Windows review executable and the shared frontend compiled by Linux have their own hashes. Toolchains, generated paths and packaged metadata can change output bytes. The measurements refer to the files named in each receipt. [Physical update inputs](../updater/physical-provenance.json) · [GitHub Pages publication](../web-pwa/public-publish.json)

GitHub can expire development artifacts. The archived checksums, source references and test evidence remain in this review tree. The public demonstration points to a development build under the project's Pages path. The permanent signed release channel requires separately authorized assets.
