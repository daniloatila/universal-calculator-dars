# DARS 0.9.0 · Distribuição e atualizações

[English](REPORT.md) · [Critérios](acceptance.json) · [Testes](tests.json) · [CI da revisão](https://github.com/daniloatila/universal-calculator-dars/actions/runs/47835287741)

**Objetivo 07/08 · READY_FOR_REVIEW.** A demonstração pública e o executável Windows medido vieram do código auditado `50deaefb61cffbbd3b0a7f8369765798c5b0eda7`. A matriz integrada usou o verificador `18ffcc2fa19d`. Cada pacote nativo traz a própria revisão e o hash no manifesto. O proprietário aprovou a 0.6.2 com 95/100. A `main` recebeu a entrega aprovada e, em um commit posterior autorizado, a atualização de `pin-project-lite` para 0.2.19 no lockfile. O Objetivo 08 permanece em NOT_STARTED. [Governança](platform-audit/governance.json)

O frontend de demonstração veio do artefato identificado pelo digest `sha256:a3a28ff5f6704316dfc268caaeba89cd0baa49b0c96a162747ed7f212fdf4bd0`. O Chrome executou o fluxo financeiro sintético e calculou 21 × 2 no endereço público. Em uma visita inicial ao pacote publicado, a Standard trouxe um motor WASM, em 22 requisições e 278408 bytes comprimidos por recurso e somados. [Abrir a demonstração](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance) · [Resultado no endereço público](web-pwa/public-demo.json) · [Ciclo de atualização da PWA](web-pwa/published-artifact-chrome.json)

## O que passou

- A atualização NSIS com identidade de ensaio levou uma instalação física Windows de **0.8.99 para 0.9.0**. Foram conferidos o executável instalado, os seis documentos, a preferência visual, a credencial sintética protegida e o encerramento dos processos. Após a interrupção de um estágio, o gerenciador validou novamente o pacote e concluiu a instalação offline. [Recibo físico](updater/physical-upgrade.json) · [34 cenários](updater/tests.json)
- A regressão local reconheceu cada um dos **272 testes** da 0.6.2. As provas cobriram **25 módulos**, **1.050 comparações em sete idiomas** e **42 pares adicionais de IA**. Os testes de interface incluíram cinco perfis adaptativos, RTL e azul-marinho escuro como padrão. O CLI expõe 191 operações de 22 motores, com reprodução e erros estruturados. Uma aplicação Vite independente instalou o SDK por arquivo e preservou a fração exata 27021597764222980/3. [Regressão](regression.pt-BR.md) · [CLI](cli/verification.json) · [SDK](sdk/verification.json)
- O inventário CycloneDX registra 562 componentes do build e 1.558 dependências direcionadas. O inventário do SDK verifica 45 arquivos de runtime. A auditoria Rust reteve os avisos de chrono, proc-macro-error e glib. Cobertura de linhas medida no Linux: ciência **96.0%**, finanças **97.26%**. A execução de origem teve 13 jobs aprovados entre 18. A verificação da distribuição registra 13/15 jobs aprovados entre os aplicáveis. Os reensaios dos pacotes preservam os hashes dos arquivos originais. [CI e reensaios](integrated-audit/verification-ci.json) · [Verificações por arquivo](integrated-audit/cross-run.json). [Dependências](supply-chain/README.pt-BR.md) · [Inventário do SDK](sbom/sdk.cdx.json) · [CI](integrated-audit/source-ci.json)

## Alcance por plataforma

Uma marca corresponde à operação registrada no ambiente identificado. A matriz completa especifica pacote, CPU, runtime, atualizador responsável e pré-requisitos externos. [Matriz](platform-matrix.json) · [Instalação e desinstalação](../../docs/pt-BR/distribution.md)

| Alvo | Compilado | Testado | Instalação | Atualização | Distribuição pública |
| --- | --- | --- | --- | --- | --- |
| [Windows x64](windows/x86_64-pc-windows-msvc.json) | sim | sim | sim | sim | — |
| [Windows ARM64](windows/aarch64-pc-windows-msvc.json) | sim | sim | sim | — | — |
| [Linux x64](linux/x86_64-unknown-linux-gnu.json) | sim | sim | sim | — | — |
| [Linux ARM64](linux/aarch64-unknown-linux-gnu.json) | sim | sim | sim | — | — |
| [macOS Intel x64](macos/x86_64-apple-darwin.json) | sim | sim | sim | — | — |
| [macOS Apple Silicon ARM64](macos/aarch64-apple-darwin.json) | sim | sim | sim | — | — |
| [Android emulator](android/android.json) | sim | sim | sim | — | — |
| [Android phone/tablet](android/android.json) | sim | — | — | — | — |
| [iOS simulator](ios-ipados/ios-ipados.json) | sim | sim | sim | — | — |
| [iOS device](ios-ipados/ios-ipados.json) | sim | — | — | — | — |
| [iPadOS simulator](ios-ipados/ios-ipados.json) | sim | sim | sim | — | — |
| [iPadOS device](ios-ipados/ios-ipados.json) | sim | — | — | — | — |
| [Chrome](web-pwa/chrome.json) | sim | sim | — | sim | — |
| [Edge](web-pwa/msedge.json) | sim | sim | — | sim | — |
| [Playwright Firefox](web-pwa/firefox.json) | sim | sim | — | sim | — |
| [Playwright WebKit](web-pwa/webkit.json) | sim | sim | — | sim | — |
| [Safari macOS](macos/aarch64-apple-darwin.json) | sim | sim | — | — | — |
| [Safari iPhone](ios-ipados/ios-ipados.json) | sim | sim | — | — | — |
| [Safari iPad](ios-ipados/ios-ipados.json) | sim | sim | — | — | — |
| [PWA](web-pwa/chrome.json) | sim | sim | sim | sim | — |
| [Mobile/tablet viewport](web-pwa/chrome.json) | — | sim | — | — | — |
| ChromeOS | — | — | — | — | — |
| Android mobile browser | — | — | — | — | — |
| Hybrid / tablet browser | — | — | — | — | — |
| [Public web development demo](web-pwa/public-publish.json) | sim | sim | — | — | sim |

## Evidência que fundamenta a revisão

Os quatro jobs obrigatórios de código passaram. Na primeira tentativa da matriz integrada, o GitHub cancelou dois jobs após várias tentativas de atribuir um Mac ARM. A revisão conferiu os mesmos arquivos por SHA-256 em outras execuções. O conjunto inclui 18 pacotes da revisão 50deaef e dois arquivos Apple da a67c586, cada um com atestação SLSA própria. Nos simuladores de iPhone e iPad, o XCTest tocou 6 × 7 e leu 42 pela acessibilidade no aplicativo instalado e no Safari. O teste isolado do iPad usou o mesmo ZIP do simulador. [Tentativa integrada](integrated-audit/distribution-47835287741-attempt-1.json) · [Verificador e recibos](integrated-audit/cross-run.json) · [Ensaios Apple](ios-ipados/README.pt-BR.md)

## Medições e limites de lançamento

A auditoria de 7 de dezembro identificou dois avisos RustSec na dependência serde_json 1.0.154 da 0.6.2 aprovada. A candidata usa a versão corrigida 1.0.157. A main fixa a dependência também no manifesto desktop. [Auditoria da main](supply-chain/main-audit-2026-12-07.json) · [Auditoria da candidata](supply-chain/audit.json)

A comparação pareada usou executáveis identificados da 0.6.2 e da 0.9.0 com o mesmo WebView2 em Windows físico. As medições separam RAM física do sistema, memória residente privada, commit privado, CPU, inicialização e latência até o resultado. A meta de menos de 100 MB de RAM física incremental e a retenção prolongada do WebView2 continuam em acompanhamento. [Medições](benchmarks.json) · [Dívida de memória](memory-debt.pt-BR.md)

A autenticação de atualização foi exercitada com chaves efêmeras de ensaio. As raízes oficiais dependem da custódia do proprietário. Assinatura reconhecida pelo Windows, teste com Smart App Control ativo, Developer ID, notarização, provisionamento de dispositivos e publicação em lojas dependem de recursos externos. As restrições de cada navegador, emulador e simulador constam da matriz. A validação de um modelo treinado, dos provedores comerciais, das cinco operações diretas de IA e dos fluxos acústicos continua para antes da 1.0.0. [Assinatura](signing-policy.pt-BR.md) · [Privacidade](privacy.pt-BR.md) · [Compatibilidade](compatibility.pt-BR.md)

[Reproduzir os testes](reproduction.pt-BR.md) · [Conferir os artefatos](artifact-manifest.json) · [Verificar a proveniência](provenance/README.pt-BR.md) · [Alterações](changes.pt-BR.md)
