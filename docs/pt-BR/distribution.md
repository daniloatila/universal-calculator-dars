# Instalação da candidata de desenvolvimento 0.9.0

[English](../distribution.md) · [Evidências por plataforma](../../evidence/objective-07/platform-matrix.json)

Escolha o pacote correspondente ao sistema, processador e canal de instalação. Cada pacote retido pelo CI inclui um manifesto com tamanho, SHA-256 e revisão do checkout. Para conferir uma atestação emitida pelo GitHub para um arquivo, execute `gh attestation verify ARQUIVO --repo daniloatila/universal-calculator-dars`. A [matriz](../../evidence/objective-07/platform-matrix.json) registra a instalação e a execução observadas em cada ambiente.

## Windows

O instalador NSIS `-setup.exe` instala para o usuário atual. Salve ou exporte os documentos, feche a calculadora e abra o instalador. A opção `/S` executa a instalação silenciosa. Para escolher uma pasta, coloque `/D=…` no final, com o caminho absoluto e sem aspas, mesmo que contenha espaços. Para remover, use **Configurações → Aplicativos → Aplicativos instalados**. A opção padrão do desinstalador preserva os dados do aplicativo. A reinstalação repõe os arquivos do programa. Em instalações MSI, use `msiexec /i "pacote.msi"` para instalar, `msiexec /fa "pacote.msi"` para reparar e `msiexec /x "pacote.msi"` para remover. Uma instalação MSI por máquina pode exigir privilégio administrativo. Para usar a versão portátil, extraia o executável e a licença do ZIP em uma pasta do usuário.

Os três formatos dependem de um WebView2 compatível já instalado. Os pacotes incluem zero bytes de runtime WebView2 e o instalador está configurado para dispensar o download desse componente. Quando faltar, obtenha o runtime da Microsoft antes de usar o computador offline. Os cálculos usam os arquivos empacotados e os 22 motores WASM sob demanda. Os instaladores não incluem modelos. [Distribuição do WebView2](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) · [Empacotamento Windows do Tauri](https://v2.tauri.app/distribute/windows-installer/)

A candidata Windows ainda carece de certificado Authenticode de produção. Uma instalação em máquina com Smart App Control ativo depende de assinatura confiável e de verificação sob a política dessa máquina. [Orientação oficial da Microsoft](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control)

O instalador interativo NSIS oferece inglês, português brasileiro, mandarim simplificado, hindi, espanhol, árabe e francês. O MSI gerenciado da candidata usa a interface WiX em inglês dos EUA. A instalação silenciosa ocorre sem exibir essas caixas de diálogo.

## Linux

Em uma distribuição compatível, instale o DEB com `sudo apt install "./nome.deb"`. Consulte o identificador com `dpkg-deb -f "./nome.deb" Package` e remova com `sudo apt remove ID_DO_PACOTE`. Para RPM, use o gerenciador nativo da distribuição, como `sudo dnf install "./nome.rpm"` e `sudo dnf remove ID_DO_PACOTE`. Os jobs compilam com as bibliotecas do Ubuntu 24.04, incluindo GTK 3 e WebKitGTK 4.1. A distribuição precisa atender às dependências efetivas do pacote. O arquivo desktop integra a instalação ao menu de aplicativos.

Dê permissão de execução ao AppImage com `chmod u+x "./nome.AppImage"` e abra-o em uma sessão gráfica compatível. O sistema ainda fornece o kernel, os serviços gráficos e de exibição. O FUSE permite a montagem; a execução por extração tem evidência específica. Feche o aplicativo e confira o novo arquivo antes de substituir um AppImage. Os pacotes DEB e RPM são atualizados pelo respectivo gerenciador. O Flatpak exigiria manifesto, runtime, portais, permissões e canal próprios; o escopo validado consta da matriz. [DEB](https://v2.tauri.app/distribute/debian/) · [RPM](https://v2.tauri.app/distribute/rpm/) · [AppImage](https://v2.tauri.app/distribute/appimage/)

## Apple e Android

Escolha o DMG para Intel ou Apple Silicon. Abra a imagem, copie o aplicativo para uma pasta Aplicativos permitida e ejete a imagem. Exporte documentos antes de substituir o aplicativo. Remover o pacote de aplicativo preserva os documentos salvos separadamente. O alvo configurado começa no macOS 13. A distribuição pública por download exige assinatura Developer ID, notarização e verificação sob Gatekeeper. Os pacotes separados por processador reduzem o tamanho do download. Um binário universal exigiria sua própria compilação e verificação. [Developer ID](https://developer.apple.com/help/account/certificates/create-developer-id-certificates) · [Notarização](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

O APK Android usa API 26 como mínimo configurado. Os APKs de revisão usam identidade de desenvolvimento. Para instalar um APK compatível em emulador autorizado, use `adb install -r ARQUIVO.apk`. O AAB é destinado à distribuição pela loja. Atualizações Android exigem identidade do aplicativo, progressão de versão e assinatura compatíveis. A remoção de um aplicativo móvel pode apagar dados privados; exporte primeiro. Para iOS e iPadOS, o mínimo configurado é 17. O aplicativo de simulador exige a arquitetura do simulador. A instalação física de um IPA de dispositivo depende de assinatura e provisionamento autorizados. Atualizações de código de aplicativos de loja são distribuídas pela loja. As versões móveis não oferecem armazenamento persistente de chaves comerciais. [Assinatura Android](https://developer.android.com/studio/publish/app-signing) · [App Store](https://v2.tauri.app/distribute/app-store/) · [Google Play](https://v2.tauri.app/distribute/google-play/)

## Compilar e verificar

Na branch de revisão do Objetivo 07, o mantenedor pode iniciar a matriz hospedada com `gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f distribution=true`. Os pushes executam a verificação comum. O fluxo manual conserva os pacotes de revisão e seus hashes e usa a identidade do workflow para atestar os artefatos disponíveis. A publicação estável exige um processo separado.

Use a versão do Rust de `rust-toolchain.toml`, Node 24.19 e os lockfiles do projeto. Na raiz, instale o wasm-bindgen com `node scripts/install-wasm-bindgen.mjs`, execute `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` e `npm run build --prefix apps/web`. Instale o empacotador com `npm ci --prefix scripts/distribution --ignore-scripts`. O auxiliar de wasm-bindgen confere o checksum correspondente à plataforma. Em um host sem binário previamente fixado, use o CLI Cargo da versão correspondente ou os mesmos recursos web verificados do workflow. Escolha uma pasta nova para a saída.

```text
python scripts/distribution/package.py windows x86_64-pc-windows-msvc artifacts/windows-review
python3 scripts/distribution/package.py linux aarch64-unknown-linux-gnu artifacts/linux-review
python3 scripts/distribution/package.py macos x86_64-apple-darwin artifacts/macos-review
```

Para as ferramentas locais do projeto no Windows, carregue `. ./scripts/dev-env.ps1`. O Windows exige o MSVC C++ da arquitetura escolhida. O Linux precisa das bibliotecas de desenvolvimento e dos utilitários listados no workflow. macOS e iOS usam Xcode; Android usa SDK, NDK e JDK compatível. O Tauri pode buscar as ferramentas de empacotamento em suas fontes oficiais. Um build sem cache exige acesso à rede. Os jobs móveis geram os projetos nativos pelos templates do Tauri fixado e geram os ícones a partir do DARS. As ferramentas de compilação ficam fora da calculadora distribuída. [Workflow](../../.github/workflows/distribution.yml) · [Pré-requisitos do Tauri](https://v2.tauri.app/start/prerequisites/) · [Alvos Rust](https://doc.rust-lang.org/rustc/platform-support.html)
