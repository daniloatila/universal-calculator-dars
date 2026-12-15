# Reprodução da auditoria da candidata 1.0.0

[English](reproduction.md) · [Pré-requisitos](../../docs/pt-BR/build.md) · [Identificação da fonte](release-readiness/source-identity.json)

Use a branch de evidências para os scripts e `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` para os pacotes. A [correção da web](updater/web-fix/README.pt-BR.md) usa `a2722b8a5c0390441436f0a4c7748c14be114ad3`. Compare os caminhos do produto ao usar uma revisão posterior. O commit documental pode alterar guias, scripts de verificação e recibos. Guarde os resultados brutos na pasta ignorada `artifacts/objective-08/`. Registre mudanças de ferramentas, versão do navegador, alvo e entradas ausentes. Use dados sintéticos. Mantenha as políticas de produção desativadas, não associe modelos e preserve as proteções do sistema.

## Fonte e suítes locais

```sh
git diff --exit-code a2722b8a5c0390441436f0a4c7748c14be114ad3 -- apps crates Cargo.lock Cargo.toml rust-toolchain.toml
cargo fmt --all -- --check
cargo build --locked --release -p dars-cli
npm ci --prefix apps/web --ignore-scripts
node scripts/build-wasm.mjs
npm run build --prefix apps/web
cargo test --locked --workspace
cargo clippy --locked --workspace --release --all-targets -- -D warnings
node -e "require('node:fs').mkdirSync('artifacts/objective-08',{recursive:true})"
npm test --prefix apps/web > artifacts/objective-08/node.log
npm run test:e2e --prefix apps/web
node -e "require('node:fs').copyFileSync('apps/web/test-results/report.json','artifacts/objective-08/chrome.json')"
node tests/verify-simulation-targets.mjs target/release/dars.exe
node scripts/verify-automation-flows.mjs artifacts/objective-08/flows.json
node scripts/verify-capability-session.mjs artifacts/objective-08/session.json
node tests/verify-web-offline.mjs > artifacts/objective-08/offline.log
node apps/web/tests/distribution-native.mjs
```

O Windows usou Chrome com `DARS_BROWSER_CHANNEL=chrome` e três tarefas do Cargo. Em Unix, ajuste o nome do executável da CLI. Use perfil de teste limpo e navegadores já disponíveis. A suíte independente em Python usa NumPy e SciPy. Execute `python -B tests/verify-simulation.py target/release/dars.exe`. Os testes de credenciais e instaladores exigem ambiente isolado. O teste de desktop em perfil de lançamento usou `cargo test --locked --release -p dars-desktop --lib -- --include-ignored` com dados sintéticos.

- [Vetores matemáticos, propriedades metamórficas, entradas malformadas e tolerâncias entre alvos](mathematical-audit/README.pt-BR.md) · [Comandos dos clientes e do catálogo](cli-sdk/README.pt-BR.md)
- [Identidades de navegador](integrated-audit/case-ids.json) · [Posições históricas](integrated-audit/tests.json) · [Acessibilidade](accessibility/README.pt-BR.md) · [Idiomas e importações](internationalization/README.pt-BR.md)
- Execute `cargo llvm-cov --locked -p dars-core --json --output-path artifacts/objective-08/core-verified.json` e `cargo llvm-cov report --text --output-dir artifacts/objective-08/verified-lines`. O controle anterior antecede os testes de integração adicionais. Compare os cinco arquivos-fonte e mantenha todas as linhas no denominador.
- Siga os [comandos para cada revisão](security.pt-BR.md) para atualizar as bases de avisos. Registre a revisão e a data. Confira os avisos locais com `python -B scripts/objective-08/notices.py --check`. Valide a navegação com `python -B scripts/objective-08/links.py`.
- `node scripts/objective-08/voice-ocr.mjs` testa imagens sintéticas e inventaria os recursos da plataforma. Acrescente `--play-local-result` apenas para reprodução de voz local autorizada. O inventário e os testes de provedores dispensam chaves pessoais reais.

## Artefatos hospedados, instalados e publicados

O [fluxo da fonte](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385710668) é separado da [geração de pacotes](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) e dos [simuladores Intel](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385714375). Uma recompilação inicia uma nova série de evidências. Os artefatos temporários expiram. Confira fonte, tentativa, arquitetura, identificador, hash do arquivo compactado e hash do executável antes de abrir.

- O [coletor Windows](../../scripts/distribution/physical-windows.ps1) usa `-ArtifactId 16807197979 -RunId 49385710668 -RunAttempt 1 -Commit 11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8 -Phase all` e `-BaselineExe` apontando ao binário verificado da 0.9.1. O executável hospedado e o ensaio físico NSIS são compilações distintas. [Entradas e verificação NSIS](updater/native/physical-receipt.py) · [Instalação física](updater/windows/physical-upgrade.json)
- A [agenda de rede](updater/update-scheduling.pt-BR.md) usa `python -B scripts/distribution/verify-update-schedule.py artifacts/objective-08/browser-final`. Combina verificador Rust e servidor local reais com IPC de teste e avanço do relógio. Execute `python -B evidence/objective-08/updater/native/reconcile.py` após produzir os recibos de assinatura de teste, Windows e navegador.
- O [teste dos bytes da PWA](updater/web-pwa/test-exact.py) recebe a fonte, o identificador da geração e a pasta extraída de `cf873b8224921ead42032a205f4af5ec05d19c5e:candidate`. A [migração de mesma versão](updater/web-pwa/verify-cache-transition.py) compara uma árvore real anterior do Pages com a árvore preparada localmente. A [conferência pública](updater/web-pwa/public-publish.json) vincula a árvore publicada e os recursos. Não é necessário fazer nova publicação.
- Use `integrated-audit/historical.py SOURCE`, `integrated-audit/collect-regression.py browser SOURCE`, `formats SOURCE` e `hosted SOURCE RUN` nesta pasta com Python após gerar os resultados locais. Execute `integrated-audit/verify-regression-ledger.py SOURCE` por último. Recupere as entradas privadas correspondentes ou volte a gerá-las. A falta de entradas limita a reprodução. Não copie sucessos de outra execução.

## Renderização e memória

Execute `node scripts/objective-08/history-control.mjs` com a compilação Vite atual. O controle desativa o reaproveitamento das mesmas linhas sem alterar o código-fonte da aplicação. Conserve todos os pares alternados. [Renderização](performance/standard-render.json) · [Protocolo original](../objective-02/revision-02/memory-debt.pt-BR.md) · [Índice de medições](benchmarks.json)

Separe os períodos de medição prolongada e de latência das compilações. Identifique as limitações artificiais como simulações. A memória privada comprometida ou a soma de páginas compartilhadas não estabelece a RAM física incremental.

## Conciliar os resultados

A execução adicional no Ubuntu usou o commit de verificação `e5a7704e145213e9b4c58e7b5fcec1a2ce55d069`. Execute `python -B scripts/objective-08/math/coverage.py target/release/dars.exe` para repetir localmente as 179 requisições complementares. Para medir linhas, use a etapa de cobertura científica do [CI](../../.github/workflows/ci.yml) no Ubuntu. A [comparação](integrated-audit/extra-coverage.json) registra os totais de linhas e os arquivos dos dois ensaios.

Com o histórico Git, acesso de leitura pela CLI do GitHub e os registros das duas execuções ainda disponíveis, execute os comandos abaixo na raiz do repositório. Os dois últimos scripts usam registros locais. Use uma cópia de trabalho descartável para gerar novamente as evidências.

```sh
python -B scripts/objective-08/coverage-receipt.py 49403820726
python -B scripts/objective-08/benchmarks.py
python -B scripts/objective-08/consolidate.py
```

Para conferir o [manifesto](release-manifest.json) no Git sem recompilar, execute `python -B scripts/objective-08/verify-manifest.py HEAD` com o histórico completo. A verificação cobre as evidências e capturas. Confira os pacotes baixados separadamente com o [inventário de artefatos](platform-compatibility/artifact-manifest.json).

Os coletores históricos que exigem a árvore exata do aplicativo devem usar a revisão dos pacotes com os scripts de evidência disponíveis. Em particular, o teste original `apps/web/tests/distribution.mjs` é o de `11c8cfc`. A versão revisada detecta uma falha real naquele worker. Consulte a [comparação web](updater/web-fix/README.pt-BR.md) para o controle negativo e a migração entre compilações da mesma versão.
