# Distribuição web e PWA

[English](README.md)

## Executar a demonstração sintética

Abra a calculadora de desenvolvimento com o exemplo financeiro. O Automation Studio exibe um principal fictício de R$ 10.000, duas taxas mensais e doze períodos. Selecione **Executar** para comparar os cenários localmente. **Salvar prova** exporta a Calculation Proof. Abrir o link apenas seleciona o exemplo incluído no aplicativo. [Demonstração de desenvolvimento](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance) · [Receita](../../../apps/web/src/automation-examples/finance.json)

A entrada padrão abre o módulo Padrão com o tema azul-marinho. Para instalar, use a opção de instalação do navegador em uma origem segura. O diretório de hospedagem identifica o aplicativo instalado e define onde ele abre. Para remover, use o gerenciador de aplicativos ou a opção de desinstalação do navegador. Exporte o trabalho aberto antes de fechar. Limpar os dados do site também remove preferências explícitas e arquivos públicos preparados. [Manifesto](../../../apps/web/public/manifest.webmanifest) · [Identidade e escopo do manifesto](https://www.w3.org/TR/appmanifest/)

## Uso offline e atualização

A demonstração pública serviu o commit `50deaefb61cf`. O Chrome instalado executou o fluxo financeiro sintético, calculou 21 × 2 = 42 e buscou 2 motores WASM na origem do projeto. O service worker coincidiu com a cópia do CI. Um ensaio separado serviu os mesmos 114 arquivos de execução publicados e passou nos 9 testes de ciclo de vida do Chrome. A primeira visita em inglês ao módulo Padrão carregou um motor e 278.408 bytes em gzip. [Publicação](public-publish.json) · [Verificação pública](public-demo.json) · [Captura pública](public-demo.png) · [Teste offline dos arquivos publicados](published-artifact-chrome.json)

Abra o módulo e execute a operação desejada enquanto estiver online. Após o preparo, o motor correspondente e seus recursos ficam disponíveis offline. Em **Operações**, selecione a opção de usar somente recursos em cache para restringir as buscas. O módulo Padrão funciona após o preparo inicial. Na primeira visita em inglês à compilação feita separadamente no Windows, o teste observou 22 requisições distintas do aplicativo e um motor WASM. A compressão gzip individual dos recursos somou 278.432 bytes. Essa estimativa do servidor local exclui cabeçalhos. O recibo registra os tempos de navegação e cálculo daquela execução. [Recibo do Chrome](chrome.json)

Em **Operações → Verificar atualizações**, a aplicação consulta o service worker da própria origem quando está online. O worker mantém cada compilação em um cache separado e confere tamanho e SHA-256 dos arquivos em seu inventário. Antes de servir uma versão nova, ele prepara a interface inicial e os recursos correspondentes aos módulos usados anteriormente. Uma publicação incompleta preserva a versão executável anterior. Quando o aviso aparecer, termine ou exporte o trabalho, feche todas as abas e janelas do DARS e abra-o novamente. A atualização não recarrega outra aba. O cache guarda arquivos públicos e a preferência de uso offline. Documentos, expressões e provas ficam fora dele. A limpeza do site ou a liberação de espaço pelo navegador pode exigir novo preparo. A confiança web deriva da origem HTTPS e do registro do service worker. O ensaio não estabelece uma chave independente de assinatura do publicador. [Ciclo de vida](https://w3c.github.io/ServiceWorker/) · [Worker](../../../apps/web/offline-worker.js)

## Verificação

| Navegador e ambiente do ensaio | Resultado observado |
| --- | --- |
| Google Chrome instalado 158.0.8127.108 | Instalação verdadeira da PWA em perfil isolado, abertura em janela independente, resultado Rust 5 e desinstalação. Também passaram atualização offline, exportação, toque emulado e exemplo sintético. [Recibo](chrome.json) |
| Microsoft Edge instalado 158.0.4370.45 | Diagnóstico de instalabilidade sem erros. Passaram atualização, modo offline, exportação, toque e demonstração. [Recibo](msedge.json) |
| Firefox 159.0 do Playwright | Duas abas receberam o aviso. A aba anterior conservou o resultado e exportou a prova. A reabertura offline carregou a nova distribuição e o módulo financeiro preparado. [Recibo](firefox.json) |
| WebKit 27.2 do Playwright | Passaram recuperação do cache, finanças offline, fluxo sintético e toque em uma tela RTL com as dimensões simuladas de um iPad. [Recibo](webkit.json) |
| Apple Safari 27.2 em macOS 26.7.2 hospedado, Apple Silicon | O WebDriver da Apple acionou o teclado da calculadora para 6 × 7 e leu 42 tanto no texto do resultado quanto no valor canônico do DOM. A captura mostra o fundo e a barra de rolagem. [Recibo do Safari](../macos/aarch64-apple-darwin.json) · [Leitura da captura](../macos/safari-visual.json) |

O ensaio prepara uma compilação anterior identificável, entrega HTML novo incompleto e depois disponibiliza o conjunto correto. As duas abas conservam a geração original até o fechamento. O ensaio local observou zero origens externas do aplicativo. O teste do transporte nativo simulado cobre abertura, interface de bloqueio, reabertura offline, exportação, confirmação de salvamento, sete idiomas e RTL. A verificação de assinaturas e instalação nativa possui evidências próprias. [Interface nativa](native-ui.json) · [Updater nativo](../updater/) · [Captura da demonstração](chrome-demo.png) e [calculadora em RTL](webkit-rtl.png)

A configuração do Vite tem como alvos de sintaxe Chrome 111, Edge 111, Firefox 114, Safari 16.4 e iOS 16.4. As versões de navegador efetivamente medidas constam na tabela. A instalação, o espaço concedido e a permanência do cache dependem do navegador e da plataforma. A emulação de tela e toque não comprova compatibilidade de um dispositivo físico.

## Reprodução e hospedagem

1. Siga a compilação com dependências fixadas do Rust, WASM e frontend. Use HTTPS ou loopback para habilitar o service worker. Sirva o conteúdo completo de `apps/web/dist` em um único diretório, com barra final e tipo MIME correto do WebAssembly. [Guia de distribuição](../../../docs/pt-BR/distribution.md)
2. Em `apps/web`, execute `node tests/distribution.mjs chrome` para o Chrome instalado. A mesma rotina aceita `msedge`, `chromium`, `firefox` e `webkit`. Os navegadores gerenciados pelo Playwright exigem as respectivas compilações. Um segundo argumento opcional grava o recibo JSON. O servidor e os perfis de teste são temporários. [Ensaio de navegador](../../../apps/web/tests/distribution.mjs)
3. Execute `node tests/distribution-native.mjs` com o Chromium do Playwright ou defina `DARS_BROWSER_CHANNEL=chrome` para usar o Chrome instalado. Execute `npm test` para verificar que operações de várias etapas já iniciadas podem terminar durante o bloqueio de novos cálculos. [Teste de admissão](../../../apps/web/tests/update-policy.test.mts)
4. O publicador de candidatos confere o commit, o artefato autorizado do CI e o digest do arquivo. Ele prepara o diretório estático `candidate/` na branch `gh-pages`. A prévia omite `--publish`. O GitHub Pages usa a raiz dessa branch. O canal de atualizações nativas possui publicação própria. O GitHub pode guardar registros de conexão ao hospedar a demonstração. [Publicador](../../../scripts/distribution/publish-demo.py) · [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
