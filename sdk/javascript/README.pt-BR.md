# SDK DARS para navegador

Compile na raiz com `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` e `node scripts/build-sdk.mjs`. Na pasta `artifacts/objective-07/sdk/package`, execute `npm pack --ignore-scripts`. O pacote candidato permite instalação local. Hospede os arquivos e seus recursos na mesma origem, com o tipo MIME de WebAssembly. Um servidor local ou service worker pode disponibilizar os arquivos offline.

```js
import { openSession, serializeCalculationProof } from './sdk/index.js';
const sessao = openSession();
try {
  const prova = await sessao.evaluate('9007199254740993 + 1/3');
  console.log(prova.result, serializeCalculationProof(prova));
} finally {
  sessao.close();
}
```

Consulte as operações e os limites em `listCapabilities()`. Use `execute` para pedidos no esquema 1 e `dataset` para um Blob local. Um AbortSignal cancela o trabalho. `DarsError.code` descreve erros. Resultados exatos e entradas monetárias utilizam texto. Cada worker carrega seu WASM sob demanda. A sessão processa um cálculo por vez. Fluxos gráficos, voz e painel de IA pertencem ao aplicativo. `parseCalculationProofFile` permite ler uma prova histórica. O pacote acompanha declarações TypeScript. [English](README.md)
