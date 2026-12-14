# DARS browser SDK

Build from the tagged or review source with `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` and `node scripts/build-sdk.mjs`. From `artifacts/objective-08/sdk/package`, run `npm pack --offline --ignore-scripts`. The candidate tarball is for local installation. Serve the package with its assets intact using the WebAssembly MIME type on the same origin as the host. A service worker or a local server can provide these files offline.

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

## Use in a Vite application

Install the local archive with `npm install ./dars-calculator-sdk-1.0.0.tgz`. Add the supplied plugin to your Vite configuration and keep the application's existing plugins.

```js
import { darsSdk } from '@dars-calculator/sdk/vite';
export default { base: './', plugins: [darsSdk()] };
```

Your browser entry can now use `import { openSession } from '@dars-calculator/sdk'`. During development the plugin serves the runtime under the configured base. During production builds it verifies the package's SHA-256 inventory and emits its workers and engines under `dars-sdk-1.0.0/`. Deploy that directory alongside the application's own assets. Only the engines used by the page download. For a plain HTML page or another bundler, copy the package's `index.js` and `assets/` together and import the entry by its served URL, as in the packaged `example.html`. Set your host's content security policy to allow same-origin workers and WebAssembly execution. The host retains control of its own installation, upgrades and offline caching.

`listCapabilities()` describes operations, units, input limits and deadlines. Pass a schema-one request to `execute`, a local Blob to `dataset`, and an optional AbortSignal to cancel work. `DarsError.code` describes rejected requests. Exact results and monetary inputs use strings. Module workers load their WASM on demand. One calculation runs at a time. Workflows, voice and the optional AI panel belong to the application. Historical proofs can be inspected using `parseCalculationProofFile`. It never runs a calculation. The distribution includes TypeScript declarations. [Português brasileiro](README.pt-BR.md)
