# Where DARS processes your data

[Português brasileiro](docs/pt-BR/privacy.md) · [Report a problem](SECURITY.md) · [Audit scope](evidence/objective-08/privacy.md)

A fresh session uses the dark navy theme, offline mode and disabled Intelligence. The calculator requires no account. The 25 modules run with local Rust engines. There is no bundled AI model, analytics SDK or advertising pixel.

| Activity | Destination | What remains |
| --- | --- | --- |
| Calculate, graph, import or compare | Current application and local workers | Session state. Opening a file does not automatically share it. The original file stays where you selected it. |
| Choose language, theme or performance profile | Local app or browser preferences | Explicit choices persist until changed or app/site data is removed. |
| Save, download, copy or print | Chosen file, OS clipboard or print service | Documents, proofs and exports can contain source data and assumptions. Files, clipboard history, backups and synced folders follow your device settings. |
| Open the web version | Static host, including GitHub Pages for the demo | Normal browser requests expose connection metadata to the host. The browser can cache application assets and check for a newer service worker. A clear-site-data action can remove offline assets. |
| Permit native updates | GitHub release metadata and approved release-asset hosts for supported channels | The client sends GET requests with version/channel and target information where needed. It keeps signed public state, staged installers and recovery records locally. No documents, keys or calculation payloads are sent. Official signing roots are empty in this candidate. |
| Open a compatible local model inventory | Reviewed numeric loopback address and port | A one-time inventory request contains no prompt. Credentials require a separate choice. Local server logging follows its own configuration. |
| Ask for a proposal or explanation | Reviewed provider, model, purpose and request body | An explicit grant covers one transmission. External providers require online mode. The provider controls its own processing and logs. A response is data for review. Only Rust calculates the result. |
| Store an API key | Native session or explicitly selected Windows Credential Manager | Stored credentials can outlive a session. Remove them through the native settings. No key-reading operation is exposed to the webview. |
| Recognize text or use voice | Local image recognition and supported on-device speech services | Microphone input needs explicit permission. Device voices and recognition availability vary. Do not assume a downloadable language is installed. |

The native adapters have fixed routes for OpenAI, Anthropic and Gemini, or numeric loopback for Ollama, LM Studio and compatible servers. The candidate makes no automatic substitution when a provider is unavailable. See [provider routing](apps/desktop/src/intelligence.rs) and the [update network policy](evidence/objective-08/updater/network-policy.json).

To end a shared session, save only the files you need, close the app, remove any saved credential and clear the appropriate local preferences, clipboard and downloads. Do not delete authenticated update state to bypass an update. An offline selection controls application traffic. It cannot stop independent host, browser or operating-system services.
