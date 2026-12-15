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

## Version 1.0.0 integration contract

Pin the executable, both Rust crates, the browser package and its worker assets to one build. The [schema-one catalog](../schemas/cli-capabilities-v1.json) lists 191 operations across 22 engines. Math Notebook, Formula Studio and Automation Studio combine those engines in the application. Use the pair `module` and `operation` for dispatch. Treat new operations as optional until discovered. Check `schema`, `engine_version` and `algorithm_version` when importing a record. A change to an algorithm or to a recorded input can invalidate replay. Keep the source and original proof for historical inspection. There is no compatibility guarantee across engine versions.

| Entry point | Contract |
| --- | --- |
| Standard | `eval` returns `exact` as text when available. `proof` adds metadata for replay. Preserve fractional text and large integers without conversion to JavaScript Number. |
| Universal | `input` is always text. Object operations require JSON encoded as that text. Nine Optimization solvers take an expression, while `linear_program` takes encoded JSON. Options are scalar strings, booleans or safe integers. |
| File | Use `dataset` with source bytes. Admission caps are 16 MiB, 200,000 rows, 64 columns and 1,200,000 cells. The working memory budget can reject a smaller import. |
| SDK session | The browser supports one active request per session. A second concurrent request can raise `queue_full`. AbortSignal cancels work. Call `close()` in a finally block. Input ceilings and execution deadlines appear in `listCapabilities()`. |

The usual tool input limit is 4 KiB. Finance scenario comparisons allow 18 KiB within the 24 KiB CLI request. JSON errors carry a stable `code`. A malformed encoding can yield `invalid_encoding`, an out-of-domain operand `domain`, and an unrepresentable probability `limit`. A mathematically inconclusive solver can still return a proof. Inspect the result's status before consuming its value. Approximate results may differ in low digits across hosts. A residual, working precision or tolerance alone gives no certified error interval. Use an explicit bound or the enclosed rational endpoints when present.

### Independent clients

In a Rust application, add path dependencies pointing to `crates/dars-core` and `crates/dars-universal` from this checkout, or to the two unpacked local crates. The returned values in this example are `27021597764222980/3` and `1000/3` mm.

```rust
fn main() {
    let value = dars_core::evaluate_json("9007199254740993+1/3");
    println!("{value}");
    let request = r#"{"schema":1,"module":"converter","operation":"convert","input":"1/3","options":{"from":"m","to":"mm"}}"#;
    println!("{}", dars_universal::evaluate_tool_json(request));
}
```

The [browser package guide](../sdk/javascript/README.md) describes the local archive and Vite plugin. This typed example runs in the browser with the worker assets available. Plain JavaScript can omit the type import and annotation.

```ts
import { openSession, type CalculationProof } from '@dars-calculator/sdk';

const session = openSession();
try {
  const proof: CalculationProof = await session.execute({
    schema: 1, module: 'optimization', operation: 'bisection',
    input: 'x^2-2', options: { lower: '0', upper: '2' },
  });
  const solution = JSON.parse(proof.result);
  if (solution.status === 'converged') console.log(solution.point, solution.residual);
} finally {
  session.close();
}
```

For Python, put the executable on PATH or pass an explicit executable path.

```python
import json, subprocess
from fractions import Fraction

process = subprocess.run(["dars", "eval", "-"], input=b"1/3+2/7", capture_output=True, timeout=5)
process.check_returncode()
assert Fraction(json.loads(process.stdout)["exact"]) == Fraction(13, 21)
```

The [standalone consumer tests](../scripts/objective-08/cli-sdk/) exercise all 191 operations through the CLI, packaged Rust crates and browser SDK.
