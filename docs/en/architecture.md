# DARS architecture

[Português brasileiro](../pt-BR/architecture.md)

The monorepo shares each Rust evaluator across the web interface, the native desktop shell and the CLI. The interface owns editing and presentation. Rust owns parsing, domains, mathematical results and errors.

```mermaid
flowchart LR
    Desktop["Tauri desktop"] --> Frontend["React / TypeScript"]
    Browser["Browser"] --> Frontend
    SDK["Browser SDK"] --> Session["Capability session"]
    Frontend --> Session
    Session --> Wasm
    Session --> ToolWasm
    Frontend --> Wasm["Standard worker / dars-wasm"]
    Frontend --> ToolWasm["Selected advanced worker / dars-tool-wasm"]
    Wasm --> Core["dars-core"]
    ToolWasm --> Tools["dars-universal"]
    Cli["dars CLI"] --> Core
    Cli --> Tools
```

## Components

| Path | Responsibility |
| --- | --- |
| `crates/dars-core` | Bounded parser, structured evaluation, exact and approximate numeric representations, stable errors |
| `crates/dars-wasm` | WebAssembly export for the Rust evaluator |
| `crates/dars-universal` | Bounded advanced evaluators and shared calculation record envelope |
| `crates/dars-tool-wasm` | Separately built WebAssembly target for each advanced workspace |
| `crates/dars-cli` | CLI evaluation, file input, capability discovery and explicit proof replay |
| `apps/web` | Registry and controls for 25 workspaces, editing, temporary state, localization and result presentation |
| `apps/desktop` | Tauri host for locally bundled assets, native integration and update services |
| `tests/` and `benchmarks/` | Independent reference checks and reproducible measurements |

## Evaluation interface

The CLI and the basic Wasm `evaluate_json` export accept a canonical expression string and return one of two JSON objects.

```json
{"ok":true,"exact":"3/10","approximate":"0.3"}
```

```json
{"ok":false,"code":"division_by_zero"}
```

An exact result uses a reduced rational string or an integer string. Approximate-only results have a null `exact` field. Numerical fields are strings, so calculation never depends on JavaScript's floating-point conversion. The UI is responsible for localized display. Stable error codes let different clients report the same mathematical failure in their own language.

The Standard worker uses `evaluate_value_json(expression, bindings_json)` and `combine_values_json(left, right, subtract)`. Successful responses add a `value` string containing an opaque Rust representation of a reduced rational or a certified interval with rational endpoints. The UI passes it back unchanged for memory arithmetic and session references. This preserves the original numeric value when the displayed decimal rounds and keeps `%` interpretation inside expression evaluation. An empty left value in `combine_values_json` represents zero. Both exports use the same stable error response.

For an expression containing `@n` references, the UI supplies only the values referenced by that expression. The binding object has at most 256 entries with positive canonical 32-bit unsigned integer keys. Each stored value is limited to 10,000 bytes and the binding JSON is limited to 2,565,122 bytes. The opt-in `standard-record` CLI operation accepts explicit bindings from a record. The standard one-argument CLI evaluates an expression without session state. [Calculation record contract](../../evidence/objective-03/calculation-proof/contract.md)

## Worker lifecycle

The following limits describe the Standard supervisor. The effective operating profile can lower the queue capacity. Advanced jobs use the separate scheduler described in [Operations](operations.md).

The adapter dispatches one request at a time after the worker signals readiness, with at most eight active and queued requests in total. Worker startup has a 15-second deadline, and a dispatched request has a five-second deadline. Cancelling a queued request removes it from the queue. Cancelling an active request terminates its worker and starts a replacement. Replies from a superseded worker cannot settle current work.

Startup failures, worker faults, malformed responses and timeouts trigger recovery. The adapter can make two consecutive automatic retries, each after 250 ms. A valid job response resets that retry count. When retries are exhausted, the engine reports that it is unavailable and reload can start it again. Standard checks whether a pending operation still belongs to the current expression before updating the result or memory. It also checks whether history was cleared since dispatch before adding an entry.

Evaluators are isolated from I/O and the host environment. Each workspace receives a narrow evaluation adapter and owns its session-local state. An advanced workspace loads its own WASM and retires its dedicated worker after completion or cancellation. The selected workspace may retain its draft across suspension, within session memory limits. [Workspace verification](../../evidence/objective-03/PLAN.md)

See [Standard calculation semantics](standard.md) for the expression grammar, rounding, and resource bounds. See [ADR 001](../adr/0001-shared-calculation-core.md) for the architectural decision.

Objective 02 documents activation scopes, worker retirement and the data boundary. [Operational contract](operations.md)

The seven scientific workspaces use isolated public worker entry points, a bounded byte channel for Data Lab and deterministic simulation batches. [Scientific architecture decision](../adr/0002-scientific-computation.md)

## From a request to a calculation record

The [capability catalog](../../apps/web/src/capability-catalog.ts) connects 191 operations to 22 engines. Standard uses one Rust crate and the other 21 engines use feature-selected builds of `dars-universal`. The three productivity workspaces compose existing operations. The [browser SDK](../../sdk/javascript/index.ts) exposes a detached capability session. It does not control the host application's updates.

```mermaid
sequenceDiagram
    participant UI as Workspace or SDK
    participant Session as Capability session
    participant Worker as Local worker
    participant Rust as Rust via WASM
    UI->>Session: Request with schema, inputs and options
    Session->>Session: Validate operation and budget
    Session->>Worker: Dispatch accepted request
    Worker->>Rust: Parse and evaluate
    alt Completed
        Rust-->>Worker: Proof or stable error
        Worker-->>Session: Structured reply
        Session-->>UI: Validated result
    else Cancelled or expired
        Session->>Worker: Terminate and invalidate job
        Session-->>UI: Cancellation or deadline status
    end
```

A calculation record describes the mathematical result. A [CLI replay envelope](../cli-sdk.md) also records the source needed for an explicit recomputation. Data Lab keeps source bytes separate from its recipe. A verified replay requires the matching source digest and settings.

## Composition and data boundaries

```mermaid
flowchart TD
    N["Math Notebook"] --> G["Dependency order and changed cells"]
    F["Formula Studio"] --> V["Versioned definitions and unit checks"]
    A["Automation Studio"] --> P["Bounded steps and typed references"]
    G --> C["Registered local capabilities"]
    V --> C
    P --> C
    D["Selected file"] --> L["Data Lab worker"]
    L --> R["Proof and typed values"]
    C --> R
    R --> H["Session state"]
    H --> E["Explicit local export"]
```

A notebook invalidates dependent cells after edits. Formula registration verifies a pinned dependency graph. Automation retains units and uncertainty across declared steps. [Productivity decision](../adr/0003-productivity.md) · [Mathematical conventions](mathematics.md)

The Tauri host mediates native capabilities, credential use, optional provider traffic and signed-update checks. The calculation crates do not open provider connections. Intelligence proposals require a separate local calculation, and an explanation remains separate from its result. The [distribution guide](../distribution.md) describes the update-channel and platform assumptions. [Maintenance](maintenance.md) covers dependency and regression checks.
