# Distribution privacy

[Português brasileiro](privacy.pt-BR.md) · [Native update destinations](update-contract.md)

DARS computes with Rust on the device. The public development demo serves static HTML, CSS, JavaScript, icons, language files, workers and WASM from the repository's GitHub Pages origin. A request to the public host discloses ordinary connection metadata to GitHub. The app has no analytics, advertising, persistent device identifier, account requirement or remote math service. The [browser observations](web-pwa/) include the origins observed for the tested scenarios.

The experimental native updater checks a fixed GitHub Releases location only for eligible packages with provisioned trust. It retrieves release metadata and the compatible asset. Imported documents and AI output cannot supply a release URL. Offline mode reads the local update decision. Release and CDN requests contain no calculator inputs, outputs, documents, credentials or custom device identifiers. Store-managed installations and package-manager-owned files use their platform's distribution mechanism.

The portable CLI and browser SDK perform mathematics locally. A host embedding the SDK controls how it handles results. Opening a static page may contact the asset host. An installed copy with local dependencies computes without network access. Existing opt-in Intelligence permissions, per-request disclosure and credential storage continue to apply separately.
