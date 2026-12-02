# Reprodução da revisão corretiva

Use os commits indicados no relatório e o toolchain fixado do repositório. Para a reprodução anterior, use a árvore de distribuição da 0.6.0 em um diretório separado. O verificador compara todos os arquivos com o hash de distribuição original antes de abrir o navegador.

```powershell
. ./scripts/dev-env.ps1
cargo build --release --locked -p dars-cli
node scripts/build-wasm.mjs
npm ci --prefix apps/web --ignore-scripts
npm run build --prefix apps/web
$env:DARS_BROWSER_CHANNEL='chrome'
$env:DARS_CHROME_EXECUTABLE='C:/Program Files/Google/Chrome/Application/chrome.exe'
npm test --prefix apps/web
npm run test:e2e --prefix apps/web
node tests/verify-web-offline.mjs
node scripts/verify-automation-flows.mjs
node --experimental-strip-types scripts/benchmark-value-transfer.mts
cargo test --release --locked -p dars-desktop --lib intelligence
```

A primeira rodada completa no Edge incluiu a interface interna de downloads em dois observadores de rede. Para reproduzir a rodada com os mesmos testes e observadores, use o canal Chrome e ajuste o caminho do executável à instalação existente. O ensaio inicial e as provas da automação usaram o Edge. O GitHub Actions em Linux usa o Chromium do Playwright. Os nomes de arquivo e de teste permitem conferir os 261 casos herdados. O diagnóstico de serviços inspeciona apenas locais próprios dos provedores e faz consultas com corpo vazio em loopback numérico.

Execute collect-browser.py snapshot com o SHA da fonte antes do ensaio completo. Na pasta local artifacts/objective-06/revision-01, guarde node.log, offline.log e o relatório JSON Playwright como playwright.json. Execute collect-browser.py collect com o mesmo SHA. O coletor de CI recebe o SHA e o número do run concluído. A coleta de regressão lê os recibos do CI, do navegador e do Windows físico. A repetição do benchmark requer os dois executáveis com hash confirmado. Para obtê-los, use o método Windows.

[Método Windows](windows-method.pt-BR.md) · [Testes corretivos](automation-after.json) · [Diagnóstico](../../../scripts/inspect-intelligence-local.ps1) · [Execução de origem](ci.json) · [Cobertura e matriz](collect-browser.py)

A comparação dos quatro fluxos usa duas distribuições de produção isoladas. `compare-flow-bundles.mjs` recebe as pastas da 0.6.0 e da 0.6.1, o SHA completo do código da 0.6.1 e o caminho do JSON de saída. [Código de medição](compare-flow-bundles.mjs) · [Amostras e hashes](flow-benchmarks.json)
