# Distribution security

[Português brasileiro](security.pt-BR.md) · [Threat model](threat-model.md) · [Key recovery](key-recovery.md)

The Windows NSIS update path verifies a signed channel delegation, a signed release policy and the exact target descriptor. The downloaded bytes must match the authenticated size and SHA-256. The staged file is verified again and held against replacement during installer launch. Release-floor decisions survive a restart in a local journal. In-progress work, document export and recovery remain available under the authenticated policy. [Contract](update-contract.md) · [Fault and installation receipts](updater/)

Production public keys require independent provisioning. Test signing is restricted to the rehearsal. The public candidate has no authority to require a stable update. Platform code-signing, Apple notarization and GitHub build attestations have separate trust roots and scopes. [Signing policy](signing-policy.md) · [Platform observations](signing/)

The compiler and bundler use pinned toolchains and lockfiles. CI restores shared frontend resources by checksum, builds on named architectures and retains per-artifact sizes, hashes and source identities. The dependency audit records its database revision and retained warnings. [Supply chain](supply-chain/) · [SBOM](sbom/components.cdx.json)

Before a stable policy can be signed, an authorized release operator must validate the final bytes for each target in that policy, the installer lifecycle and the corresponding OS identity, and check all assets are available at their permanent URLs. Independent review and approval precede enabling the stable release.
