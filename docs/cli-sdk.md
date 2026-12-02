# Command line and SDKs

[Português brasileiro](pt-BR/cli-sdk.md) · [JavaScript example](../sdk/javascript/README.md)

Build the offline executable with `cargo build --locked --release -p dars-cli`. Run `dars --help`, `dars --version` or `dars capabilities`. The last command returns a schema-one catalog of supported modules and operations. The CLI does not require a server, an account or a model.

| Command | Contract |
| --- | --- |
| `dars "1/3+1/6"` or `dars eval -` | A Standard expression as an argument or UTF-8 stdin. Exact rationals are text. |
| `dars proof "1/3"` | Schema-one replay envelope with source, kind and Calculation Proof. Redirect stdout to a local file. |
| `dars tool -` or `dars tool-record -` | A schema-one module request on stdin. The record includes the original request for explicit replay. |
| `dars replay -` | Feed the exported envelope on stdin. The CLI recomputes and compares its proof, returning a stable error for a mismatch or another engine version. Preserve the original file. |
| `dars dataset SETTINGS_JSON` or `dataset-replay DESCRIPTOR_JSON` | Selected source bytes on stdin, with optional `--page OFFSET LENGTH`. The Rust Data Lab enforces the resource budget. |
| `dars standard-record EXPRESSION BINDINGS_JSON` | Existing Standard engine format with explicit stored-value bindings. |

```sh
dars proof '9007199254740993+1/3' > fraction.json
dars replay - < fraction.json
printf '%s' '{"schema":1,"module":"scientific","operation":"evaluate","input":"sqrt(81)","options":{}}' | dars tool-record -
```

On PowerShell use `Get-Content -Raw -Encoding utf8 fraction.json | dars replay -`. Standard stdin is limited to 4 KiB, tool stdin to 24 KiB and replay envelopes to 256 KiB. Exit 0 means success, 1 means the engine or input contract rejected a request, and 2 means malformed command usage. Results and stable calculation errors are JSON on stdout. Usage guidance goes to stderr. Ctrl+C interrupts the foreground process. Redirected files are managed by the invoking shell. Graphical workflows, microphone, AI and OS credentials remain application-specific.

## Rust

Use the workspace crates as path dependencies. `dars_core::evaluate` returns `Evaluation` (exact text or certified approximation, or a typed Error). `evaluate_value_record_json` accepts a Standard expression and a JSON binding table. `dars_universal::evaluate_tool_json` accepts the schema-one JSON request and returns a proof or a stable error. Inspect each proof's exactness, precision, tolerance and rounding. Generate local API documentation with `cargo doc --locked -p dars-core -p dars-universal --no-deps`.

## Python

The standard library can invoke the CLI and parse UTF-8 JSON via `subprocess.run` and `json.loads`. Preserve exact result strings or use `fractions.Fraction`. Native Python bindings would add interpreter and platform ABI packaging for the same Rust operations. The candidate uses the subprocess interface. Python is optional. No package registry publication is part of this candidate.

Run the Rust example with `cargo run --locked -p dars-core --example exact-proof`. The browser package contains an interactive `example.html` and a typed `example.ts`.
