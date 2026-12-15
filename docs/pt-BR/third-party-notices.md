# Avisos de terceiros

[English](../../THIRD_PARTY_NOTICES.md) · [Licença do DARS](../../LICENSE) · [Texto integral dos avisos](../../evidence/objective-08/security-audit/notices/NOTICES.txt) · [Índice em JSON](../../evidence/objective-08/security-audit/notices/inventory.json)

O código do DARS na [candidata 1.0.0](https://github.com/daniloatila/universal-calculator-dars/tree/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8) usa Apache-2.0. Os componentes de terceiros mantêm direitos autorais e termos próprios. O índice relaciona cada [componente CycloneDX](../../evidence/objective-08/security-audit/components.cdx.json) à sua função, aos termos declarados quando disponíveis e ao texto correspondente ou à lacuna documentada. Pesquise no arquivo de avisos pelo identificador do pacote ou pelo valor `text_sha256`. Os nomes e avisos de direitos autorais permanecem nos idiomas originais.

## Componentes da aplicação e da compilação

| Observação no Windows x64 | Escopo |
| --- | --- |
| 8 componentes do projeto | Seis pacotes Rust do DARS e duas raízes de projetos npm. |
| 318 componentes Rust externos nos caminhos de dependências normais selecionados | União dos grafos de desktop, dispositivos móveis, CLI e SDK Rust no Windows e recursos combinados de WASM. Um grafo pode incluir código que a otimização elimina. |
| 162 outros componentes Rust no arquivo de versões | Incluem scripts de compilação, macros, testes, dependências opcionais e outros alvos. O código gerado também pode incorporar material dos fornecedores. |
| 4 pacotes npm associados ao código de execução | React 19.3.1, React DOM 19.3.1, Scheduler 0.28.0 e Vite 8.3.8. A compilação local contém sequências de texto características dos quatro. O Vite gera um auxiliar de pré-carregamento. O restante da ferramenta fica separado. |
| 28 outros pacotes npm instalados | Ferramentas de desenvolvimento, acessibilidade, testes, compilação e empacotamento. |
| 42 entradas opcionais do npm ausentes nesta máquina | O índice preserva a licença declarada e a SBOM mantém o valor de integridade. Colete os textos locais se fornecer essas ferramentas para outro ambiente. |

A compilação web local contém 22 binários WASM, 69 arquivos JavaScript e 18 CSS. Não foram encontrados arquivos de fontes separados, regras CSS `@font-face` ou referências CSS `url()`. O SVG, os dois PNGs e o manifesto correspondem às [entradas públicas](../../apps/web/public/). Os ícones PNG e ICO de desktop usam o [gerador do projeto](../../scripts/generate-icons.mjs). A busca por marcadores cobre esta compilação. Confira separadamente cada pacote distribuído.

## Origem e exceções

- A conferência inclui 480 pacotes Cargo por SHA-256 e 32 pacotes npm instalados pelo hash registrado no arquivo de versões. O extrator conserva licenças, direitos autorais e atribuições, inclusive avisos internos do OpenSSL, das tabelas Unicode e do tracing. Ele agrupa textos idênticos após normalizar quebras de linha e espaços. O índice mantém os hashes originais e os dos textos normalizados. O índice da biblioteca padrão Rust 1.100.0 aparece em texto, com blocos de licença repetidos identificados pelo hash.
- Vinte e nove pacotes Rust usam [arquivos complementares](../../evidence/objective-08/security-audit/notices/upstream.json) das revisões indicadas nos próprios arquivos Cargo. O índice aponta para essas revisões. O extrator confere os identificadores Git dos arquivos sem rede. A [nota de licença do objc2](https://github.com/madsmtm/objc2/blob/7b1abfd750a2cacaea71d6a56ecfb83cb7de560b/LICENSE.md) explica as opções e registra incerteza sobre as interfaces geradas a partir dos SDKs da Apple. Revise os termos dos SDKs e as atribuições antes da distribuição para Apple.
- Para cada pacote Rust, a URL `source` aponta para a versão exata do código publicado. Confira seu SHA-256 com a SBOM. Isso inclui os fontes MPL-2.0 de cssparser, dtoa-short, option-ext e selectors nos caminhos normais selecionados. As duas versões de selectors incluem o cabeçalho MPL e remetem ao texto completo fornecido por cssparser. Preserve as informações de acesso ao código e as alterações nos arquivos cobertos conforme a [Mozilla Public License 2.0](https://www.mozilla.org/en-US/MPL/2.0/). Mantenha os termos combinados, inclusive ambas as licenças de dpi e os termos Unicode de unicode-ident.
- Os dois pacotes GNU de importação WinAPI e as interfaces Windows x64 do Rolldown e da CLI Tauri não incluem licenças próprias na raiz. As referências cruzadas apontam para os projetos relacionados. Confirme os termos exatos antes de redistribuir essas ferramentas ou objetos separadamente.
- As interfaces WebView2 incluem bibliotecas do carregador. O conjunto traz o [aviso do Microsoft.Web.WebView2 1.0.3800.47](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3800.47/License) para o SDK indicado no [gerador original](https://github.com/wravery/webview2-rs/blob/edc2caf886175ccaebe86078c9cfe1ae2a187328/crates/update-bindings/src/main.rs). A versão declarada, sozinha, não comprova identidade binária. Compare o carregador real e qualquer ambiente de execução fornecido à parte com os termos da plataforma. A aplicação depende de um [ambiente WebView2 compatível](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) na máquina.

## Antes da distribuição estável

Inclua a licença do projeto, este documento, os avisos indexados e um endereço durável para os fontes nos downloads pertinentes e na aplicação web. Confira os arquivos efetivamente empacotados, bibliotecas nativas, conteúdo dos instaladores, projetos móveis gerados e dependências de plataforma, incluindo entradas do Gradle e do Xcode fora desses dois ecossistemas. Revise modificações locais, direitos dos SDKs e atribuições ausentes. Esta revisão preparou os avisos no repositório. Os arquivos não foram incorporados às compilações existentes e a revisão não constitui liberação jurídica.

## Reprodução

Use a [configuração de compilação](build.md), cache local do Windows contendo os fontes Cargo dos alvos, ambos os projetos npm e a documentação da versão fixada do Rust. Gere os arquivos web de produção antes da conferência. Mantenha disponíveis os [textos originais de referência](../../evidence/objective-08/security-audit/notices/upstream.json). Na revisão auditada, execute em PowerShell a partir da raiz.

```powershell
. ./scripts/dev-env.ps1
python -X utf8 -B scripts/objective-08/notices.py --check
```

Use `--npm-cache CAMINHO` para indicar outro diretório. O [extrator](../../scripts/objective-08/notices.py) usa grafos Cargo com versões fixadas e sem rede, lê os arquivos em memória e compara os dois resultados byte a byte. Mudanças nas dependências instaladas ou ausência de arquivos em cache exigem um inventário separado. Revise as diferenças ao regenerar sem `--check`.

O modo de conferência também aceita as duas alterações exatas de modo offline da [correção web](../../evidence/objective-08/updater/web-fix/README.pt-BR.md) em `a2722b8`. O inventário e o arquivo de avisos coincidiram byte a byte nessa revisão. Use `11c8cfc` ao regenerar os arquivos sob a identidade dos pacotes.
