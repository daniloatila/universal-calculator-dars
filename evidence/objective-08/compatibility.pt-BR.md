# Compatibilidade entre plataformas e limites conhecidos

[English](compatibility.md) · [Método de coleta](platform-compatibility/distribution/README.pt-BR.md) · [Tentativas hospedadas](platform-compatibility/hosted-attempts.json)

A revisão cobre o [DARS 1.0.0 na fonte 11c8cfc](https://github.com/daniloatila/universal-calculator-dars/commit/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8). A demonstração de desenvolvimento é o único canal público de distribuição observado nesta etapa. Nenhuma plataforma recebeu declaração de suporte oficial.

A matriz vincula os pacotes nativos e seus testes web à fonte `11c8cfc`. A linha de publicação web descreve a [implantação em 98fe12f](https://github.com/daniloatila/universal-calculator-dars/commit/98fe12f61e3e1b2af279addbc57ca9404a3c7622). Outros testes identificaram um aviso indevido durante a primeira instalação no WebKit e uma preferência por uso offline ignorada quando o novo worker já aguardava ativação. A [correção exclusiva da web e o inventário final](updater/web-fix/README.pt-BR.md) documentam a compilação posterior. Os registros abaixo preservam os pacotes, testes de navegador e publicações observados durante a revisão nativa.

## Leitura dos resultados

Cada linha descreve um alvo ou canal. Um pacote pode atender a vários alvos. A compilação produz código executável. O empacotamento gera o arquivo ou instalador. O teste registra a execução observada no ambiente identificado. Instalação, atualização e distribuição pública exigem evidências próprias. Os artefatos temporários do GitHub Actions servem à revisão. A falta de confirmação indica que a ação correspondente ficou sem comprovação. As versões mínimas configuradas não foram validadas de forma independente no sistema operacional mais antigo.

A [matriz em JSON](platform-compatibility/platform-matrix.json) identifica ambiente, arquitetura, runtime, formato, responsável pela atualização e evidências de cada linha. O [manifesto principal](platform-compatibility/artifact-manifest.json) contém 21 hashes SHA-256 distintos. Nenhum coincidiu com os 21 hashes hospedados da 0.9.1. A repetição preservou os 19 arquivos dos trabalhos originais bem-sucedidos. A atestação da segunda tentativa cobriu os 21 arquivos.

| Alvo | Compilado | Empacotado | Testado | Instalado | Atualizado | Distribuído | Suporte oficial |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows x64 | Sim | Sim | Sim | Sim | Sim | — | — |
| Windows ARM64 | Sim | Sim | Sim | Sim | — | — | — |
| Linux x64 | Sim | Sim | Sim | Sim | — | — | — |
| Linux ARM64 | Sim | Sim | Sim | Sim | — | — | — |
| macOS Intel x64 | Sim | Sim | Sim | Sim | — | — | — |
| macOS Apple Silicon ARM64 | Sim | Sim | Sim | Sim | — | — | — |
| Emulador Android | Sim | Sim | Sim | Sim | — | — | — |
| Celular ou tablet Android | Sim | Sim | — | — | — | — | — |
| Simulador iOS | Sim | Sim | Sim | Sim | — | — | — |
| Dispositivo iOS | Sim | Sim | — | — | — | — | — |
| Simulador iPadOS | Sim | Sim | Sim | Sim | — | — | — |
| Dispositivo iPadOS | Sim | Sim | — | — | — | — | — |
| Chrome | Sim | Sim | Sim | — | Sim | — | — |
| Edge | Sim | Sim | Sim | — | Sim | — | — |
| Playwright Firefox | Sim | Sim | Sim | — | Sim | — | — |
| Playwright WebKit | Sim | Sim | Sim | — | Sim | — | — |
| Safari macOS | Sim | Sim | Sim | — | — | — | — |
| Safari iPhone | Sim | Sim | Sim | — | — | — | — |
| Safari iPad | Sim | Sim | Sim | — | — | — | — |
| PWA | Sim | Sim | Sim | Sim | Sim | — | — |
| Janela móvel ou de tablet | — | — | Sim | — | — | — | — |
| ChromeOS | — | — | — | — | — | — | — |
| Navegador móvel Android | — | — | — | — | — | — | — |
| Navegador de tablet ou híbrido | — | — | — | — | — | — | — |
| Demonstração pública de desenvolvimento | Sim | Sim | Sim | — | — | Sim | — |
| Total de linhas | 21 | 21 | 19 | 10 | 6 | 1 | 0 |

## Windows físico

O [ensaio isolado com NSIS](updater/windows/physical-upgrade.json) usou identidade de produto separada e material temporário de assinatura. O computador físico x64 executou a 0.9.1, instalou a 1.0.0 pela atualização autenticada, removeu o aplicativo e o reinstalou. O cálculo offline `0,1 + 0,2 = 0,3` passou antes e depois da atualização e após a reinstalação. Cada cálculo fez zero requisições externas. Seis documentos mantiveram seus hashes, incluindo um caderno com nome de arquivo Unicode. A [proveniência dos instaladores](updater/windows/physical-provenance.json) identifica os arquivos locais utilizados. Os resultados valem para a instalação isolada do usuário atual. As raízes de atualização de produção e a identidade do editor reconhecida pelo sistema continuam como requisitos distintos.

O [incidente anterior de compilação no Windows](platform-compatibility/windows-build.json) ocorreu no script de compilação antes da medição do aplicativo. O código de saída foi `0xc0000374 STATUS_HEAP_CORRUPTION`. A consulta ao log de aplicativos cobriu os eventos 1000, 1001 e 1002 nos três minutos anteriores e posteriores ao horário estimado de saída. Não foram encontrados eventos relacionados. As recompilações usaram três tarefas do Cargo e não reproduziram a falha. Nenhum despejo de memória foi coletado. A causa permanece desconhecida.

O [executável da verificação contínua do Windows](integrated-audit/windows/hosted-executable.json) passou em 17 verificações históricas no [computador físico](integrated-audit/windows/physical-regression.json), com observação dos 25 módulos. A execução offline abrangeu sete módulos científicos e cinco financeiros. O SHA-256 desse executável difere daquele no ZIP portátil. A execução do ZIP continua sem comprovação.

Os hashes SHA-256 do instalador histórico usado no computador físico e da [linha de base hospedada](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) são diferentes. A automação hospedada recompilou o instalador isolado da 0.9.1 a partir da fonte auditada `e7088da`. O recibo mantém os dois hashes para permitir a verificação independente dos ensaios.

## Desktops hospedados

Os executores Windows x64 e ARM64 instalaram o pacote NSIS em caminho Unicode, conferiram a versão do executável, abriram o processo e removeram o aplicativo. O ciclo do MSI incluiu instalação, reparo e remoção. A inspeção do ZIP portátil confirmou a arquitetura do executável PE e a licença. A execução a partir desse ZIP continua sem comprovação. No executor x64 havia um processo WebView2 ativo sem endpoint de depuração. A atualização hospedada verificou a transição dos pacotes. O ensaio físico acima fornece o resultado interativo.

O Ubuntu x64 e ARM64 calculou `6*7` em instalação DEB e no AppImage extraído. A [repetição independente](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49388606176) reutilizou esses arquivos e o APK do Android. Os dois alvos Linux retornaram `42` nos dois formatos. Contêineres Fedora 44 nos executores Ubuntu instalaram, verificaram e removeram os RPMs. O ambiente gráfico de uma instalação independente do Fedora ficou sem teste.

Os executores macOS montaram o DMG em modo de leitura, copiaram o aplicativo, conferiram sua identidade e iniciaram o processo. O ZIP separado do aplicativo foi inspecionado. O Safari 27.2 em Apple Silicon usou o teclado visível e confirmou o resultado canônico `42` para `6*7`. O incidente anterior no Mac Intel ocorreu no simulador de iOS, um alvo distinto.

A [execução principal](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) precisou de uma segunda tentativa. O GitHub informou que não conseguiu alocar um executor Apple Silicon para o [primeiro trabalho em macOS ARM64](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574/job/152001206805). A [repetição](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574/job/152014919160) teve sucesso. O processo também repetiu a atestação. O [inventário inicial](platform-compatibility/retained-attempt-1.json) preserva 19 arquivos com atestações individuais em oito grupos de artefatos bem-sucedidos. A vinculação permanece com a execução original mesmo quando o GitHub atribuiu novos identificadores de exibição aos trabalhos herdados.

### Tamanho dos instaladores Linux

O [inventário em bytes](platform-compatibility/appimage-size.json) usa MB decimais. A meta é ficar abaixo de 30 MB, excluindo runtimes externos. Os dois AppImages incorporam o ambiente de execução no arquivo entregue e excedem o limite. Os DEBs e RPMs ficam abaixo dele e exigem bibliotecas compatíveis do sistema.

| Arquivo entregue ou componente incorporado | x64 (MB) | ARM64 (MB) |
| --- | ---: | ---: |
| AppImage | 86,85 | 84,72 |
| DEB | 8,63 | 8,53 |
| RPM | 8,63 | 8,53 |
| Executável do DARS no AppImage, descompactado | 26,51 | 26,05 |
| Executável do DARS, tamanho compactado informado | 7,53 | 7,39 |
| WebKitGTK, tamanho compactado informado | 31,16 | 30,53 |
| JavaScriptCoreGTK, tamanho compactado informado | 9,94 | 9,29 |
| Dados ICU, tamanho compactado informado | 11,15 | 11,17 |
| GTK 3, tamanho compactado informado | 2,76 | 2,73 |

O 7-Zip 26.02 leu o diretório SquashFS/Zstandard de cada arquivo atestado. O tamanho informado apenas para o WebKitGTK já supera a meta nas duas imagens. O executável do DARS inclui os recursos incorporados ao aplicativo. Seu hash difere daquele extraído em memória do DEB correspondente. O sistema de arquivos pode reutilizar blocos e eliminar duplicatas, portanto somar ou subtrair tamanhos compactados individuais não prevê o tamanho de outro pacote. Os arquivos permaneceram intactos. Para uma transferência menor em sistema compatível, os formatos testados com gerenciador de pacotes foram DEB e RPM.

## Navegadores e operação offline

[Chrome](updater/web-pwa/chrome.json), [Edge](updater/web-pwa/msedge.json), [Playwright Firefox](updater/web-pwa/firefox.json) e [Playwright WebKit](updater/web-pwa/webkit.json) executaram a candidata estática no Windows. Os recibos vinculam os testes aos mesmos 114 arquivos de execução. Os testes cobrem atualização incompleta, duas abas abertas, exportação de registro de cálculo, reutilização offline do motor financeiro já visitado e toque em uma janela simulada em árabe. O Chrome também instalou, abriu e removeu o PWA em um perfil isolado. A [transição entre compilações da mesma versão](updater/web-pwa/cache-transition.json) substituiu o worker anterior da 1.0.0 pelo novo em servidor local. A cobertura offline vale para a estrutura inicial do aplicativo e os recursos exercitados.

Os arquivos da [árvore publicada](updater/web-pwa/public-publish.json) em [98fe12f](https://github.com/daniloatila/universal-calculator-dars/commit/98fe12f61e3e1b2af279addbc57ca9404a3c7622) coincidiram byte a byte com os arquivos de execução hospedados. A [verificação pública no Chrome](updater/web-pwa/public-demo.json) concluiu um exemplo financeiro sintético e obteve `42` para `21*2` na [demonstração de desenvolvimento](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance). A observação corresponde à publicação registrada. O conteúdo do endereço pode mudar após nova publicação.

As [verificações de importação](internationalization/imports.json) cobrem cinco fluxos com UTF-8 válido e corrompido. A [revisão da interface](accessibility/README.pt-BR.md) cobre navegação por teclado, toque emulado, suspensão e retomada de módulos e inspeção de gráficos. WebKit no desktop e telas móveis simuladas têm cobertura diferente do Safari da Apple e das telas físicas de toque.

## Emulador Android

O emulador x86_64 executou a API 35 e o Android System WebView 124. Ele instalou o APK, retornou `42` para `6*7`, abriu e fechou o teclado, restaurou a área de conteúdo, voltou à tela inicial, retomou a sessão e desinstalou o aplicativo. As amostras de contraste das barras de status e navegação alcançaram 18,38 e 15,68. O APK e o AAB continham binários ARM64 e x86_64 e o mesmo certificado Android Debug. O APK passou na verificação de assinatura v2. O AAB passou na verificação de conteúdo com aviso de certificado autoassinado.

## Incidente histórico do simulador Intel

No [ensaio inicial em Intel](../objective-07/revision-01/ios-ipados/intel-supplement/initial.json), o iPhone SE voltou ao primeiro plano com o mesmo identificador de processo. O Vision detectou zero rótulos da calculadora. As 2.304 amostras RGB nos 80% centrais da captura tinham uma única cor. A [segunda execução](../objective-07/revision-01/distribution/replays/49317655121/ios-ipados/observation.json) usou o mesmo pacote do simulador e os mesmos arquivos web. A imagem mostrou quatro rótulos e 44 cores nas amostras. O iPad mostrou cinco rótulos e 29 cores nas duas execuções. A causa da falha inicial permanece desconhecida. A presença do processo, por si só, não comprova a renderização da interface.

### Observações em Apple Silicon para 11c8cfc

O [ensaio inicial no iOS](platform-compatibility/ios-ipados/ios-ipados.json) e a [repetição independente](platform-compatibility/distribution/replays/49390925350/ios-ipados/observation.json) usaram os simuladores iPhone 16e e iPad Air de 11 polegadas (M3) no iOS 26.2. Cada um abriu os Ajustes durante 3, 1 e 8 segundos e voltou ao aplicativo. O mesmo processo permaneceu ativo e o Vision detectou os controles na primeira captura das 12 retomadas. A repetição também exerceu toques no teclado do aplicativo e no Safari nos dois simuladores. As quatro sequências confirmaram `6`, `6*`, `6*7` e o resultado acessível `42`. Há um intervalo antes de cada captura. Interrupções visuais mais curtas podem passar sem detecção.

Na primeira execução, o Safari retornou `42` nos dois dispositivos ao ativar os botões visíveis pelo DOM. Um comando de toque do WebDriver excedeu o tempo limite na tecla 6 nas duas sessões. Na repetição, o controlador do Safari não conseguiu criar nenhuma das sessões. As quatro sequências de toque confirmadas acima usaram o XCUITest, que funcionou de forma independente do WebDriver.

### Observações em Intel para 11c8cfc

O [suplemento Intel](platform-compatibility/intel/artifact-manifest.json) agrega três arquivos verificados. São o aplicativo para simulador x86_64, um IPA sem assinatura para dispositivo ARM64 e outro arquivo da aplicação web. A [comparação das arquiteturas](platform-compatibility/apple-simulators.json) encontrou hashes diferentes nos arquivos compactados e conteúdo de execução idêntico. A [conciliação dos pacotes](platform-compatibility/reconciliation.json) mantém esses arquivos separados dos 21 pacotes principais.

Na [primeira execução](platform-compatibility/intel/ios-ipados/ios-ipados.json), o iPhone SE e o iPad do cenário histórico retomaram com o mesmo processo nas seis tentativas. A imagem do iPhone tinha quatro rótulos reconhecidos e 70 cores nas amostras. A do iPad tinha seis rótulos e 29 cores. As [medições de retomada](platform-compatibility/apple-resume.json) registraram as primeiras observações do iPhone em 45,20, 49,34 e 10,33 segundos após o retorno. Os intervalos incluem atrasos do simulador hospedado e o custo de obter a captura. Eles não isolam a latência do aplicativo nem descartam uma tela em branco transitória anterior. Os registros dos quadros anteriores incluem hashes e leitura de texto. Apenas o último quadro por aparelho está disponível para inspeção independente dos pixels.

Na primeira execução do Safari, o controlador não conseguiu criar uma sessão no iPhone. A sessão inicial do iPad e as duas sessões da segunda tentativa de repetição retornaram `42` por ativação pelo DOM. Os três testes de toque pelo WebDriver excederam o tempo limite na tecla 6. As [observações por dispositivo](platform-compatibility/apple-simulators.json) separam o resultado pelo DOM, a entrada pelo WebDriver e o XCUITest.

A [primeira tentativa de repetição](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152060387994) excedeu o tempo de espera ao consultar a lista de artefatos no GitHub. O trabalho parou antes de baixar o aplicativo. Por isso, não forneceu evidência sobre o comportamento do simulador.

A [segunda tentativa de repetição em Intel](platform-compatibility/intel/distribution/replays/49403785707/attempt-2.json) preservou [sete capturas e um recibo](platform-compatibility/intel/distribution/replays/49403785707/ios-ipados/observation.json). Ambos os dispositivos mantiveram seus processos e mostraram os controles nas três retomadas de cada um. Com as observações iniciais, foram 12 retomadas confirmadas no Intel e 24 nas duas arquiteturas.

O [trabalho](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152066238957) terminou com sucesso no GitHub, mas a suíte do iPhone registrou saída 65 do Xcode. A [asserção do teste](../../scripts/distribution/ios-xcui/Tests/CalculatorTouchTests.swift#L33) informou que não era possível tocar a tecla 6 no Safari. O aplicativo nativo do iPhone e as duas interfaces do iPad confirmaram a sequência do XCUITest. Com os quatro resultados em Apple Silicon, foram sete verificações confirmadas em oito interfaces nas primeiras repetições concluídas. A [captura do Safari no iPhone](platform-compatibility/intel/distribution/replays/49403785707/ios-ipados/safari-iPhone.png) mostra `6*7` e `42` após ativação pelo DOM. A fileira que contém o 6 aparece escurecida junto à borda inferior. A imagem não representa o instante exato da falha no toque. Essa tentativa não gerou captura do XCUITest para o Safari desse iPhone.

A [terceira tentativa em Intel](platform-compatibility/intel/distribution/replays/49403785707/attempt-3.json) usou os mesmos arquivos do simulador e da web. O [trabalho](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152101448811) também terminou com sucesso no GitHub, com a mesma saída 65 do Xcode e falha da asserção na tecla 6 no Safari do iPhone. O [recibo](platform-compatibility/intel/distribution/replays/49403785707/attempt-3/ios-ipados/observation.json) e a [captura do Safari](platform-compatibility/intel/distribution/replays/49403785707/attempt-3/ios-ipados/safari-iPhone.png) mostram um cálculo separado pelo DOM com resultado `42`. As duas tentativas de toque pelo WebDriver excederam o tempo limite no 6. O XCUITest confirmou outra vez o aplicativo nativo do iPhone e as duas interfaces do iPad. Nas duas arquiteturas, sete das oito combinações de aparelho e aplicativo têm sequência de toques confirmada. A falha no Safari do iPhone SE em Intel se repetiu nas duas execuções concluídas. As seis retomadas adicionais mantiveram os processos e mostraram rótulos no primeiro quadro observado, totalizando 30 de 30 na versão `11c8cfc`.

O [ensaio em telas de pouca altura](accessibility/short-screen.pt-BR.md) cobriu seis condições de exibição em dois navegadores no Windows para cada revisão web. A ativação pelo DOM e o XCUITest usaram abas distintas no Safari. O teste local identificou um aviso de atualização indevido em cinco das seis primeiras visitas do WebKit na versão `11c8cfc`. A compilação corrigida `a2722b8` abriu sem esse aviso nas 12 sessões novas. Em 375 × 667 ainda foi necessário rolar a página para alcançar o teclado. Essa observação não determina a causa da falha de toque no Intel hospedado.

A [repetição específica no Safari Intel](accessibility/safari-se.json) com a web corrigida concluiu todos os toques e exibiu 42 no histórico e no visor em [duas](accessibility/dars-first.png) [capturas](accessibility/dars-settled.png). Outra execução leu o resultado e terminou com um [quadro escuro](accessibility/safari-se-readback.png). A causa permanece em aberto. As duas execuções preservam a contagem da matriz original dos pacotes.

## Dispositivos físicos e assinatura

Não houve acesso a Android, iPhone, iPad, Chromebook ou tablet híbrido físicos para esta revisão. Os resultados no emulador Android cobrem o APK de teste. A entrega do AAB pela loja e a instalação em dispositivo físico seguem sem comprovação. Os testes nos simuladores Apple cobrem um aplicativo para simulador. Um IPA para dispositivo exige identidade e provisionamento adequados. Testes físicos, assinatura, aprovação das lojas, notarização e verificação das chaves de produção exigem evidências distintas. Um hash identifica os bytes. Uma atestação verificada vincula os bytes ao processo que os gerou. A confiança no editor nativo depende da verificação da assinatura e das políticas do sistema operacional.
