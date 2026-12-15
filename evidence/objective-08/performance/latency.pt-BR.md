# A variação da latência da Standard

[English](latency.md) · [Seis pares](history.json) · [Confirmação com observadores alternados](verification.json)

A [revisão anterior](../../objective-07/revision-01/REPORT.pt-BR.md) mediu 26,8 e 44,6 ms entre a entrada automatizada e a confirmação do texto. O teste completo voltou a demorar mais na 0.9.1. A espera adicional se concentrou na confirmação pelo Playwright de um resultado que, em geral, já estava no DOM.

## Comparação

No Windows x64 com WebView2 158.0.4370.61, abrimos um executável por vez, com perfil novo, alternando os pares AB e BA. Mantivemos a área útil de 1120 × 820 pixels CSS, escala 1, perfil balanceado padrão, idioma, conferências, hashes e preparação. A versão A era a 0.9.0 de `50deaefb61cffbbd3b0a7f8369765798c5b0eda7`. A B era a 0.9.1 de `d77e0da44f206489232efefea62de1b4d0d1a820`. Cada abertura incluiu um primeiro resultado exato, 12 multiplicações por três pelo botão Calcular e 12 por Enter. A tabela indica medianas em milissegundos, exceto o p95 identificado. A soma das medianas das etapas pode diferir da mediana do tempo total.

| Observação | 0.9.0 | 0.9.1 |
| --- | ---: | ---: |
| Abertura até o primeiro resultado conferido, seis vezes por versão | 497,90 | 497,88 |
| Mediana das seis medianas por sessão, critério original | 26,15 | 47,12 |
| Conjunto dos 72 cliques por versão | 29,25 | 47,09 |
| Cliques no p95 | 55,74 | 62,01 |
| Evento de clique até o atributo canônico do resultado | 4,70 | 4,80 |
| Evento de clique até o primeiro callback de animação após o resultado | 10,40 | 10,60 |
| Conjunto das 72 interações com Enter por versão | 15,42 | 13,67 |

A mediana das diferenças dentro dos pares foi +16,198 ms na interação completa e +16,091 ms na conferência do texto. Do evento ao DOM, a diferença foi +0,175 ms. O callback informa uma oportunidade de renderização. Não mede o instante de exibição pelo monitor. Conferimos cada valor contra a resposta esperada. Os dois executáveis também relataram pacote externo incompatível com o atualizador. Esses binários não exercitam o agendamento de rede com uma release assinada.

## Mudança apenas no observador

O Playwright 1.65.1 pode repetir a verificação após uma pequena espera se a primeira leitura ocorrer antes do resultado. No pacote `playwright-core` instalado, `Frame.expect` e `retryWithProgressAndBackoff` implementam essa repetição, com 20 ms como primeiro intervalo positivo. Abrimos outras 12 sessões independentes e repetimos a alternância entre as versões. Dentro de cada sessão, alternamos o método de confirmação a cada resultado. Os dois métodos conferiam os mesmos textos. O segundo leu diretamente o resultado e observou alterações somente enquanto o texto esperado estava ausente.

| Versão | Observação | Total p50 (ms) | Total p95 (ms) | Verificações de pelo menos 20 ms |
| --- | --- | ---: | ---: | ---: |
| 0.9.0 | Conferência do Playwright | 30,08 | 57,10 | 24/72 |
| 0.9.1 | Conferência do Playwright | 50,43 | 57,27 | 45/72 |
| 0.9.0 | Leitura direta e MutationObserver | 31,37 | 44,12 | 3/72 |
| 0.9.1 | Leitura direta e MutationObserver | 26,15 | 41,69 | 1/72 |

A direção da diferença se inverteu com o método de conferência. Os dados indicam influência da sincronização do teste. Não isolam por que a primeira leitura perdeu o resultado mais vezes na 0.9.1, nem permitem atribuir o efeito ao agendador. A Standard, o worker e o motor de cálculo não tiveram alterações de código entre as versões. O foco do Windows variou na primeira comparação. A janela esteve em primeiro plano em toda a linha de base visível de três sessões A e quatro B. Separadas pelo foco, as medianas do evento até o DOM ficaram entre 4,65 e 4,85 ms. As sessões compartilham a máquina física e caches do sistema. Os eventos de uma mesma sessão são medidas repetidas.

## Reprodução

Use PowerShell 7, dependências do lockfile web instaladas, Node 24, os dois executáveis Windows revisados e seus recibos [A](../../objective-07/windows/hosted-executable.json) e [B](../../objective-07/revision-01/windows/hosted-executable.json). Execute na raiz do repositório com sessão Windows interativa. Os scripts abrem janelas reais, criam perfis temporários e acessam cada WebView2 pela porta local efêmera de depuração. Substitua os rótulos pelos identificadores locais informados por cada coletor. As medições brutas e os perfis ficam em `artifacts/objective-08/performance/`, fora do Git. Os resultados publicados omitem caminhos, IDs de processos e conteúdo dos perfis.

```powershell
node scripts/objective-08/performance/pairs.mjs history
node scripts/objective-08/performance/report-pairs.mjs history history-XXXXXX
node scripts/objective-08/performance/verification.mjs
node scripts/objective-08/performance/verification.mjs verification-XXXXXX
```
