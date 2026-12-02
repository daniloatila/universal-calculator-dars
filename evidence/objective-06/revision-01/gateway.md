# DARS Intelligence 0.6.1

[Português brasileiro](gateway.pt-BR.md) · [Proposal schema](../../../schemas/intelligence-proposal.schema.json)

Intelligence starts disabled. A user can review a proposal, authorize its mathematical execution and replay the resulting document locally. A provider can also propose an inert document for the Notebook, Formula Studio or Automation Studio. Each studio validates its own document when opened. [Proposal reader](../../../apps/web/src/intelligence-contract.ts)

| Accepted direct calculation | Inputs accepted from a proposal | Rust output used in the portable result |
| --- | --- | --- |
| Scientific expression | The v1 expression grammar, up to 512 characters | Expression result and proof, including symbolic results |
| Compound interest | Decimal principal and effective rate, 1–1,200 periods, month or year, one supported currency | Final capital and interest as exact fractions where supplied |
| Length conversion | Decimal quantity and two units from mm, cm, m, km, in and ft | The converted quantity and target unit |
| Descriptive statistics | 1–32 dimensionless decimal strings and explicit population/sample selection | Exact mean, median, minimum and maximum; the proof retains all other statistics |
| Ohm's law | DC voltage in V or mV and positive resistance in ohm or kohm | Current in A and power in W |

Schema 1 continues to accept expressions, interest, questions, declines, explanations and draft documents. Schema 2 registers the three additional pairs of module and operation through explicit parameter contracts. Each case maps to one known engine request. The desktop gateway cannot select files, install tools or authorize calculation. Extra fields, mismatched units, mixed text and JSON, and unregistered combinations fail before execution. A failed proposal permits a new request for supported JSON. [Contract tests](../../../apps/web/tests/intelligence.test.mts)

The v2 result contains the reviewed interpretation, canonical request, engine proof, projection state and individual numeric values with their proof fields and algorithms. The interest proposal supplies the meaning of a period separately from Rust's period-count arithmetic. Symbolic results retain the engine representation. Opening either version reads the interpretation for a fresh calculation and does not trust the historic result. A separate explanation request includes the actual computed result, units, numerical limitations and reviewed interpretation in its payload preview. Returned prose is tagged unverified. [Browser evidence](intelligence-browser.json)

## Provider availability

At 09:29 Brasília time on December 2, 2026, the four inventory GETs to 127.0.0.1 and ::1 on the normal Ollama and LM Studio ports were refused. Windows reported no matching process, service, listener, application registration or executable on the checked paths. The configured local Ollama store contained zero manifest files and zero blobs. The conventional LM Studio model locations were absent. No prompt or credential was sent. The diagnostic scope excludes unconfigured hosts, portable installations elsewhere and WSL. The result does not identify the VPN as a cause. [Diagnostic](local-services-diagnostic.json) · [Real-model status](intelligence-real-model.json)

On physical Windows, Chrome 158.0.8127.108 reported downloadable on-device recognition for English, Brazilian Portuguese, Spanish, French, Simplified Chinese and Hindi, and unavailable recognition for Arabic. Edge reported unavailable recognition in all seven locales. Each full run found two local synthesis voices for Brazilian Portuguese and zero for the other six locales. A local voice inventory does not measure acoustic output. The tests left the microphone closed and audio playback off. Each browser recognized the printed PNG expression locally and used Rust to calculate the reviewed expression. [Chrome observations](intelligence-browser.json) · [Edge observations](intelligence-browser-edge.json)

## Request lifecycle

Only local generation allows a configurable total deadline up to 120 seconds. The initial selection remains 15 seconds. Inventory and local model preflight have a 10-second ceiling, and a numeric local connection has a four-second connection ceiling within the selected time. External generation retains its 30-second ceiling. The UI shows the selected total before consent, elapsed time during the call, and cancellation. The total includes any cold load, inference and response-body receipt. The non-streaming protocols do not expose a live boundary between these stages. A trained model did not participate in this audit, so no adequate cold-load deadline or timing was measured. Ollama can return load and evaluation durations after completion. [Ollama chat response](https://docs.ollama.com/api/chat) · [Ollama inventory](https://docs.ollama.com/api/tags) · [LM Studio inventory](https://lmstudio.ai/docs/developer/rest/list)

The native broker tests cover replacement of the destination, provider, content and local credential, grant expiry and reuse, offline mode, cancellation, redirect denial, local protocol and authentication errors. They use isolated, synthetic credentials and numeric loopback servers. Commercial provider accounts, billing and external inference remain unverified. [Native tests](../../../apps/desktop/src/intelligence_tests.rs) · [Read-only Windows diagnostic](../../../scripts/inspect-intelligence-local.ps1)
