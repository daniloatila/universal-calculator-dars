# DARS browser SDK

Build from the tagged or review source with `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` and `node scripts/build-sdk.mjs`. From `artifacts/objective-07/sdk/package`, run `npm pack --ignore-scripts`. The candidate tarball is for local installation. Serve the package with its assets intact using the WebAssembly MIME type on the same origin as the host. A service worker or a local server can provide these files offline.

```js
import { openSession, serializeCalculationProof } from './sdk/index.js';
const session = openSession();
try {
  const proof = await session.evaluate('9007199254740993 + 1/3');
  console.log(proof.result, serializeCalculationProof(proof));
} finally {
  session.close();
}
```

`listCapabilities()` describes operations, units, input limits and deadlines. Pass a schema-one request to `execute`, a local Blob to `dataset`, and an optional AbortSignal to cancel work. `DarsError.code` describes rejected requests. Exact results and monetary inputs use strings. Module workers load their WASM on demand. One calculation runs at a time. Workflows, voice and the optional AI panel belong to the application. Historical proofs can be inspected using `parseCalculationProofFile`. It never runs a calculation. The distribution includes TypeScript declarations. [Português brasileiro](README.pt-BR.md)
