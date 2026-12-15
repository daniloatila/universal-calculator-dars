# Desenho do estudo de memória no Windows

[English](protocol.md) · [Dívida e critérios originais](../../objective-02/revision-02/memory-debt.pt-BR.md) · [Coleta](../../../scripts/objective-08/performance/sustained.mjs) · [Regras de análise](../../../scripts/objective-08/performance/protocol.mjs)

## Antes da coleta da candidata

Cada uma das duas coortes consecutivas usa nove processos independentes do aplicativo. A primeira cria nove diretórios de dados do WebView2. A segunda inicia processos novos com os nove diretórios correspondentes já aquecidos. Cada coorte intercala três controles, três sessões da Standard básica e três sessões mistas. Todas usam a seleção automática de perfil, configurações padrão e interface em inglês. As janelas ficam em diagonal com um canto exposto em cada uma. Antes do ensaio, a coleta verifica que as árvores não compartilham processos. A instalação do Windows, a carga da máquina e os caches do sistema são comuns a todas as sessões. Dividir a variação física da coorte por nove não estima o custo de uma calculadora isolada.

Cada processo começa conferindo que `0.1+0.2` retorna `0.3`. A coleta registra as leituras iniciais, minimiza e restaura todas as janelas uma vez, espera 15 segundos e mede seis janelas sem carga. Cada janela de cinco segundos recebe seis leituras do Windows com intervalo nominal de um segundo. As fases posteriores repetem o mesmo esquema.

### Lote fixo, 20 ciclos por processo

1. O **controle** preserva a primeira resposta. Recebe as mesmas ações de ciclo de vida e leituras de provas e diagnósticos sem novos cálculos.
2. A **Standard** confere `17*3` e `27*3` contra 51 e 81. Respostas sucessivas diferentes evitam validar resultados antigos. O histórico temporário deve atingir o limite de 32 entradas.
3. A sessão **mista** calcula uma superfície no Graph Lab, verifica um ponto da grade contra `sin(x)*cos(y)` com tolerância de 1e-12, confirma o desenho em canvas e importa JSON sintético no Data Lab. Os 1.024 valores de 1 a 1.024 devem somar 524.800 na coluna decimal. Cada ferramenta deve encerrar seu worker. Em seguida, a Standard repete as duas verificações do grupo básico.

O lote verifica a apresentação da prova da Standard e lê a capacidade WASM informada. A coleta usa uma janela por fase, na ordem abaixo.

| Fase | Estado mantido |
| --- | --- |
| loaded | Standard ativa com a resposta conferida |
| idle | Mesmo estado visível, sem novas entradas |
| minimized | Janela nativa original minimizada, sinal do aplicativo ativo, Standard suspensa e nenhum worker matemático |
| restored | Janela nativa visível, módulo ativo, mesma resposta canônica e mesma contagem de histórico |

A automação atua apenas no processo de teste e na janela identificada no início. Procurar novamente a janela principal durante a minimização pode selecionar uma janela secundária. O documento WebView também pode continuar indicando visibilidade quando a janela do Windows está minimizada. A coleta preserva essas observações separadas do sinal nativo. A carga mista aciona os comandos reais por cliques do DOM. Ela mede memória. Os [ensaios sequenciais](../performance/latency.pt-BR.md) medem o tempo de interação.

O repouso final usa 122 leituras apenas do Windows, com intervalo nominal de 15 segundos, por mais de 30 minutos reais sem consultar a interface ou injetar entradas. Uma última medição visível verifica os workers e os processos. Cada aplicativo sai normalmente e a coleta verifica se a árvore ficou vazia. O ambiente permanece sem os aplicativos do ensaio por 62 amostras, espaçadas em um segundo, antes e depois da coorte. Calibrações curtas usam o modo separado `pilot`, inelegível para o relatório do estudo.

## Critérios definidos antes da carga

Por contador e grupo de processos, calcule a mediana de cada janela de controle anterior à carga. Sobre as 54 medianas das janelas sem carga, aplique o maior valor entre 5 MiB (5.242.880 bytes) e três vezes o desvio absoluto mediano. Registre a tolerância antes do primeiro ciclo. Verifique separadamente a sensibilidade com as três réplicas simultâneas de controle e suas três janelas equivalentes de cinco ciclos em cada fase. Repita também a classificação após centralizar a linha de base de cada árvore para isolar a variação interna da sessão. A regra primária permanece fixa.

A versão preliminar substituída usou apenas a tolerância centralizada antes da carga. O protocolo definitivo mantém esse cálculo como verificação secundária e usa as medianas sem ajuste como critério primário, conforme o registro original da dívida. Cada coorte definitiva recebe as tolerâncias antes da carga. Se um auxiliar efêmero sair durante a captura, preserve a tentativa interrompida e repita imediatamente a consulta. A série definitiva exige seis amostras completas por fase.

* **Recuperação** ocorre quando a mediana do repouso visível final não supera a mediana estabilizada antes da carga mais a tolerância. Acima desse limite, registre retenção no intervalo observado.
* **Variação limitada** ocorre quando as três medianas da mesma fase, nos ciclos 6–10, 11–15 e 16–20, abrangem no máximo a tolerância. Agregue as 30 leituras de cada fase em cada janela.
* **Crescimento sustentado** exige medianas estritamente crescentes, com a última acima da primeira além da tolerância, nas três sessões equivalentes para o mesmo contador e fase. Variação não monotônica além da tolerância permanece inconclusiva.
* **Atribuição de vazamento** exige rastreamento das alocações ou recursos, identificação do objeto ou recurso retido e verificação de uma correção reproduzível. Os contadores sozinhos não permitem essa atribuição.

## O que os contadores abrangem

Memória privada residente, commit privado, conjunto residente total e commit compartilhado são observações independentes do Windows. Somar os conjuntos residentes pode contar páginas compartilhadas várias vezes. A consulta coleta somente metadados das páginas. O [campo de compartilhamento do Windows](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-psapi_working_set_block) satura em sete. Nessas entradas, a cota proporcional fica entre zero e um sétimo dos bytes registrados. Os limites inferior e superior descrevem uma contabilização proporcional possível. Não indicam quais páginas compartilhadas desapareceriam sem o aplicativo. O ensaio de aberturas individuais também compara o uso físico do sistema com controles anteriores e posteriores.

As leituras de execução abrangem o heap do renderizador, buffers, contadores do DOM, capacidade linear WASM da Standard, tamanho do histórico temporário, texto da prova apresentada e tamanho dos resultados serializados. Não se somam aos contadores de processos do Windows. Os arquivos descrevem um perfil de teste com os caches do navegador. Os contadores de entrada e saída do Windows podem incluir comunicação entre processos. Memória do processo gráfico e memória de vídeo são distintas. A consulta gráfica via CDP registra a API de renderização e o estado da aceleração. Cada ciclo verifica o canvas e o encerramento dos workers após o uso de cada ferramenta. Não há dados pessoais, cópia do heap, modelo, API externa ou coleta de lixo forçada.

## Reprodução

Use os mesmos pré-requisitos de Windows, Node, PowerShell, recibo do executável e dependências do [ensaio de tempos](../performance/latency.pt-BR.md). A coleta exige um executável Windows verificado do Objetivo 08 e abre nove janelas de teste. Mantenha-as disponíveis. Substitua o identificador pelo informado na coleta local.

```powershell
$env:DARS_RECEIPT = 'artifacts/objective-08/windows-review-16807197979/verified-provenance.json'
node --test scripts/objective-08/performance/protocol.test.mjs
node scripts/objective-08/performance/sustained.mjs study
node scripts/objective-08/performance/report-memory.mjs sustained-XXXXXX
```

O diretório privado em `artifacts/objective-08/performance/` contém as medições brutas. Criar um arquivo vazio chamado `STOP` no diretório da execução atual solicita uma interrupção segura no próximo ponto de controle. Execuções incompletas ficam fora do relatório.

Um observador independente pode rodar em outra sessão PowerShell depois que cada coorte grava seu arquivo de abertura. Ele valida o caminho e o horário de criação do processo antes de manter um identificador de observação. Registra sinais periódicos e códigos de saída. Termina quando os aplicativos fecham ou expira o período de observação.

```powershell
pwsh -NoProfile -File scripts/objective-08/performance/witness.ps1 -RunLabel sustained-XXXXXX -Cohort fresh
pwsh -NoProfile -File scripts/objective-08/performance/witness.ps1 -RunLabel sustained-XXXXXX -Cohort warm
```

## Investigação do renderizador aquecido

O diagnóstico complementar roda separadamente após a coleta qualificada. Usa mais seis perfis isolados, aquecidos com um lote misto completo. Para cada perfil, abre um processo novo do Windows, usa o mesmo gráfico, JSON e duas respostas da Standard e executa 40 ciclos mais curtos de minimização e restauração. Os tempos reduzidos e as coletas intencionais deixam esses registros fora do ensaio primário.

Nos ciclos 20 e 40, todos devem terminar a atividade dos workers. As sessões 1, 4 e 5 recebem então uma solicitação explícita de coleta do V8. As sessões 2, 3 e 6 passam o mesmo intervalo sem essa solicitação. O navegador pode fazer coletas espontâneas nos dois grupos. O observador verifica os nós conectados do DOM, total de nós informado pelo CDP, inscrições em eventos do documento e da janela, commit privado do renderizador, heap JavaScript, buffers, texto da prova e limite de 32 entradas do histórico. As consultas de eventos usam uma sessão CDP separada. Elas liberam o grupo de objetos de diagnóstico e desconectam a sessão. A ferramenta então encerra a conexão inteira de observação, reconecta ao mesmo processo e documento e solicita uma última coleta nos dois grupos. Confere a origem temporal do documento, o resultado e o histórico após a reconexão. Não há cópia do heap.

Os critérios abaixo orientam a interpretação.

* Queda após coleta solicitada com histórico e resultado inalterados identifica objetos liberáveis. Esse indício isolado não identifica seu proprietário original.
* Queda restrita à desconexão do observador é compatível com retenção pelo depurador. Mudança após desconexão e coleta juntas não permite separar as causas sem evidência adicional.
* Crescimento repetido do DOM alcançável, inscrições ativas ou heap após a coleta e além do limite do histórico justificaria rastreamento de objetos. O commit do processo pode permanecer alto após a liberação de objetos. Os valores residentes e comprometidos permanecem separados das contagens de objetos.

```powershell
$env:DARS_RECEIPT = 'artifacts/objective-08/windows-review-16807197979/verified-provenance.json'
node scripts/objective-08/performance/sustained.mjs renderer
node scripts/objective-08/performance/renderer.mjs report renderer-XXXXXX
```

Um ensaio cruzado adicional isola o papel da conexão do observador. Seis novas sessões aquecidas executam 20 ciclos mistos abreviados e todas recebem uma coleta. Somente as sessões 1, 4 e 5 se reconectam antes de uma segunda coleta comum. As sessões 2, 3 e 6 mantêm a conexão original até a etapa seguinte, quando apenas essas três se reconectam antes da terceira coleta comum. Queda restrita ao grupo reconectado, seguida de convergência após a reconexão do outro grupo, constitui evidência de efeito dependente da conexão. O desenho não identifica um objeto específico do protocolo como responsável.

```powershell
node scripts/objective-08/performance/sustained.mjs renderer candidate observer
node scripts/objective-08/performance/renderer.mjs report renderer-XXXXXX
```

## Interrupções preservadas

* A [versão preliminar substituída](preliminary.json) em `22526c69` completou 20 ciclos por sessão. Um auxiliar efêmero do WebView2 não pôde ser lido na quarta amostra da fase de carga do ciclo 6 da sessão 3. A consulta retornou o erro 87 do Windows. As demais cinco observações completas descrevem essa fase. As nove árvores ficaram visíveis por 67 leituras de repouso e ausentes nas 55 seguintes. O desaparecimento ocorreu aproximadamente entre 17h33min16 e 17h33min31 de 14 de dezembro de 2026, no horário de São Paulo. Um ensaio independente do instalador terminou nesse intervalo. As medições não estabelecem causalidade. Não foi possível capturar a última leitura de execução e o código de saída. Essa versão não teve rodada aquecida e não fundamenta conclusões de recuperação.
* A [primeira tentativa](attempt-01.json) em `11c8cfcc` completou 18 ciclos por sessão. No ciclo 19, a primeira multiplicação não produziu o valor esperado de 51 em cinco segundos. A área de resultado exibia o zero inicial sem atributo canônico. O clique direto do DOM não registrou se o botão estava habilitado. Na troca de módulo, o campo pode aceitar um rascunho antes da prontidão do worker e o botão desabilitado ignora o clique. O observador confirmou que os nove aplicativos saíram com código zero no encerramento. A repetição verifica o campo e o botão habilitado, registra a espera, envia um clique e exige a resposta canônica exata. As amostras das duas interrupções ficam separadas dos resultados finais.
