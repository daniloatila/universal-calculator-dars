# SDK DARS para navegador

Compile na raiz com `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` e `node scripts/build-sdk.mjs`. Na pasta `artifacts/objective-08/sdk/package`, execute `npm pack --offline --ignore-scripts`. O pacote candidato permite instalação local. Hospede os arquivos e seus recursos na mesma origem, com o tipo MIME de WebAssembly. Um servidor local ou service worker pode disponibilizar os arquivos offline.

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

## Uso em um aplicativo Vite

Instale o arquivo local com `npm install ./dars-calculator-sdk-1.0.0.tgz`. Acrescente o plugin distribuído com o SDK aos plugins existentes na configuração do Vite.

```js
import { darsSdk } from '@dars-calculator/sdk/vite';
export default { base: './', plugins: [darsSdk()] };
```

A entrada do navegador pode usar `import { openSession } from '@dars-calculator/sdk'`. No desenvolvimento, o plugin serve o runtime no caminho-base configurado. Na compilação de produção ele confere o inventário SHA-256 e emite os workers e motores em `dars-sdk-1.0.0/`. Publique essa pasta junto aos demais arquivos do aplicativo. O navegador baixa apenas os motores utilizados pela página. Em HTML puro ou com outro empacotador, copie `index.js` e `assets/` do pacote para a mesma pasta e importe a entrada pela URL servida, como em `example.html`. Configure a política de segurança de conteúdo do aplicativo para permitir workers na mesma origem e execução do WebAssembly. O aplicativo hospedeiro controla sua própria instalação, suas atualizações e seu cache offline.

Consulte as operações e os limites em `listCapabilities()`. Use `execute` para pedidos no esquema 1 e `dataset` para um Blob local. Um AbortSignal cancela o trabalho. `DarsError.code` descreve erros. Resultados exatos e entradas monetárias utilizam texto. Cada worker carrega seu WASM sob demanda. A sessão processa um cálculo por vez. Fluxos gráficos, voz e painel de IA pertencem ao aplicativo. `parseCalculationProofFile` permite ler uma prova histórica. O pacote acompanha declarações TypeScript. [English](README.md)
