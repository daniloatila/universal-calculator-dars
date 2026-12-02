# Reprodução da candidata

[English](reproduction.md) · [Instalação](../../docs/pt-BR/distribution.md) · [CLI e SDK](../../docs/pt-BR/cli-sdk.md)

1. Selecione o commit de código indicado na aceitação. Use o toolchain fixado em `rust-toolchain.toml` e o wasm-bindgen correspondente. No Windows, `. ./scripts/dev-env.ps1` seleciona o toolchain local quando disponível.
2. Execute `cargo test --locked`, `cargo build --release --locked -p dars-cli`, `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` e `npm run build --prefix apps/web`.
3. Execute `python tests/verify-distribution-cli.py target/release/dars.exe` no Windows, `npm test --prefix apps/web`, `node scripts/cli-catalog.mjs`, `node scripts/build-sdk.mjs` e `node tests/verify-browser-sdk.mjs`. Para usar o Chrome instalado defina DARS_BROWSER_CHANNEL=chrome.
4. Na pasta apps/web, execute `npm run test:e2e`, `node tests/distribution.mjs chrome` e `node tests/distribution-native.mjs`. Os testes web usam dados sintéticos e servidor temporário em loopback. O ensaio da interface nativa usa resposta IPC simulada com WASM real. O ensaio de instalação do Windows executa instaladores reais.
5. Reproduza os ensaios descritos em [updater](updater/) com a identidade de teste isolada. Confira o hash dos instaladores. Repare MSI e teste pacotes de lojas e dispositivos nos ambientes correspondentes.
6. Execute `python scripts/distribution/sbom.py evidence/objective-07/sbom/components.cdx.json --check`. Confira o commit da execução hospedada, os hashes dos pacotes e o estado de assinatura por plataforma. O publicador da demonstração confere repositório, branch, job e digest. A opção --publish é explícita.

Versões dos compiladores, SDKs e navegadores influenciam bytes e medições. As comparações de hashes da entrega descrevem os artefatos efetivamente conferidos.
