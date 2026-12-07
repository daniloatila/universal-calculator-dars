# Reprodução da candidata

[English](reproduction.md) · [Instalação](../../docs/pt-BR/distribution.md) · [CLI e SDK](../../docs/pt-BR/cli-sdk.md)

1. Selecione o commit de código indicado na aceitação. Use o toolchain fixado em `rust-toolchain.toml` e o wasm-bindgen correspondente. No Windows, `. ./scripts/dev-env.ps1` seleciona o toolchain local quando disponível.
2. Execute `cargo test --locked`, `cargo build --release --locked -p dars-cli`, `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` e `npm run build --prefix apps/web`.
3. Execute `python tests/verify-distribution-cli.py target/release/dars.exe` no Windows, `npm test --prefix apps/web`, `node scripts/cli-catalog.mjs`, `node scripts/build-sdk.mjs` e `node tests/verify-browser-sdk.mjs`. Para usar o Chrome instalado defina DARS_BROWSER_CHANNEL=chrome.
4. Na pasta apps/web, execute `npm run test:e2e`, `node tests/distribution.mjs chrome` e `node tests/distribution-native.mjs`. Os testes web usam dados sintéticos e servidor temporário em loopback. O ensaio da interface nativa usa resposta IPC simulada com WASM real. O ensaio de instalação do Windows executa instaladores reais.
5. Reproduza os ensaios descritos em [updater](updater/) com a identidade de teste isolada. Confira o hash dos instaladores. Repare MSI e teste pacotes de lojas e dispositivos nos ambientes correspondentes.
6. Execute `python scripts/distribution/sbom.py evidence/objective-07/sbom/components.cdx.json --check`. Confira o commit da execução hospedada, os hashes dos pacotes e o estado de assinatura por plataforma. O publicador da demonstração confere repositório, branch, job e digest. A opção --publish é explícita.

Versões dos compiladores, SDKs e navegadores influenciam bytes e medições. As comparações de hashes da entrega descrevem os artefatos efetivamente conferidos.

O coletor de navegador lê o relatório JSON completo do Playwright, o log de Node, as verificações offline e os recibos dos quatro fluxos na área temporária do Objetivo 07. O coletor de CI lê a execução indicada do GitHub. O oráculo dimensional mantém os valores esperados da 0.6.2 e atualiza apenas a versão esperada do motor. A comparação Windows exige o código, a execução, o ID do artefato e o executável anterior verificado. [Navegador local](integrated-audit/browser-receipt.py) · [Suítes hospedadas](integrated-audit/collect.py) · [Oráculo de formatos](integrated-audit/current-formats.py) · [Comparação Windows](../../scripts/distribution/physical-windows.ps1)

## Pacotes originais e repetição dos testes hospedados

O registro de aceitação identifica a fonte dos pacotes. A revisão do roteiro de CI fica em um commit posterior na mesma branch. Para repetir a matriz completa, selecione a branch de revisão no GitHub Actions e use o primeiro comando. O segundo recupera o APK, o AAB e os pacotes Linux diretamente da execução original, confirma os hashes do arquivo de download e de cada pacote e repete os testes de interface. Os artefatos do Actions têm prazo de retenção. [CI por revisão](integrated-audit/verification-ci.json)

~~~shell
gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f distribution=true -f ios_intel=false
gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f package_review_run=47832592130
~~~

Para compilar WASM em dois checkouts ao mesmo tempo, configure CARGO_TARGET_DIR com um caminho absoluto diferente em cada um. Os módulos usam o mesmo nome de arquivo intermediário e opções de compilação diferentes no Cargo.

O pacote Apple da candidata está na execução 47834126992. O reensaio restaura esse aplicativo de simulador e o frontend da mesma origem, confere os hashes e usa o XCTest da Apple para operar o teclado do app e o do Safari. O relatório declara a disponibilidade por família e por instrumento. Ao comparar resultados entre execuções, confira também os 20 arquivos no manifesto e as anotações de capacidade do GitHub.

~~~shell
gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f ios_review_run=47834126992 -f ios_intel=false
python -B evidence/objective-07/integrated-audit/cross-run.py 50deaefb61cffbbd3b0a7f8369765798c5b0eda7 47832592130
~~~
