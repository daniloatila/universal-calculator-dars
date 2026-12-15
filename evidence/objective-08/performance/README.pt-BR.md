# Desempenho da candidata 1.0.0 no Windows

[English](README.md) · [Pares alternados](candidate.json) · [Aberturas individuais](single.json) · [Auditoria da latência histórica](latency.pt-BR.md) · [Estudo prolongado de memória](../memory/README.pt-BR.md)

O commit `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` rodou como executável de distribuição em hardware físico com Windows x64 e WebView2 158.0.4370.61. Conferimos o binário antes e depois do uso contra o artefato 16807197979 da execução 49385710668. Nos ensaios sequenciais, a área útil padrão foi de 1120 × 820 pixels CSS, em escala 1. Os seis pares usaram processos novos com perfis independentes do WebView2. Três começaram pela 0.9.1 e três pela 1.0.0. Cada processo concluiu uma primeira resposta exata, 12 verificações do botão da Standard, 12 do teclado e mais 12 do botão com CPU desacelerada quatro vezes pelo CDP no perfil ultraleve.

| Medida em milissegundos | Mediana 0.9.1 | Mediana 1.0.0 | p95 1.0.0 | Máximo 1.0.0 |
| --- | ---: | ---: | ---: | ---: |
| Abertura até a resposta conferida | 458,95 | 486,50 | 520,98 | 520,98 |
| Botão com verificação do resultado | 46,55 | 29,78 | 57,17 | 61,90 |
| Enter com verificação do resultado | 12,68 | 12,54 | 48,83 | 50,73 |
| Evento do botão até o DOM | 4,80 | 4,75 | 5,10 | 6,80 |
| Ultraleve, 4×, com verificação | 67,12 | 66,60 | 82,08 | 88,62 |

As seis aberturas incluem criação do processo, conexão local de depuração, uma primeira medição nativa, preenchimento de `0.1+0.2`, clique e confirmação de `0.3`. O cache do sistema pode estar aquecido. As 216 interações da candidata ficaram abaixo de 100 ms. Os quantis agregam todas as observações de uma mesma ação. A mediana das seis diferenças pareadas do botão foi −4,913 ms até a confirmação e +0,025 ms entre o evento e o resultado canônico. O [ensaio com observadores](verification.json) mostra por que a variação da conferência não prova ganho de velocidade de cálculo. A desaceleração atua no alvo WebView conectado. Ela não reproduz uma máquina com pouca RAM nem garante a mesma limitação nos workers, no aplicativo nativo e na GPU.

## Núcleo e limites

O [WASM do pacote desktop](core.json) e o [WASM da compilação web local](core-web.json) rodaram no Node com a interface JavaScript identificada por hash. Os bytes do desktop vieram dos recursos Tauri do próprio executável. A compilação exigiu que o SHA-256 coincidisse com o recibo da origem. As duas compilações mantêm hashes separados. Cada ensaio usou 512 avaliações de aquecimento e 8.000 chamadas cronometradas, incluindo a leitura de JSON. Depois da medição, conferimos cada resultado exato e a resposta de cada prova. Os casos incluem soma decimal, fração periódica, precedência, inteiro acima do limite seguro do JavaScript, divisão, multiplicação, potência e subtração.

No recurso do executável, a mediana foi 0,006 ms, o p95 foi 0,009 ms e o máximo foi 2,978 ms. No recurso compilado localmente os tempos correspondentes foram 0,006, 0,008 e 0,396 ms. Nenhuma operação medida atingiu 10 ms. São chamadas do motor aquecido sem transporte de mensagens do worker nem renderização.

## Memória física e CPU

Em três aberturas separadas, cada fase recebeu 62 leituras nativas ao longo de 61 segundos. Medimos antes de abrir, com a janela visível após a primeira resposta conferida e após fechar. A cena visível usou a Standard no perfil balanceado, sem outro módulo ativo. A CPU mediana da árvore durante o primeiro minuto foi de 0,820% de um processador lógico. Em todas as aberturas, o worker matemático já havia encerrado ao fim do minuto. As [medições de 30 minutos](../memory/README.pt-BR.md) abrangem outro estado de estabilização.

| Observação | Mediana em bytes | MiB |
| --- | ---: | ---: |
| Memória privada residente visível da árvore | 135.245.824 | 128,98 |
| Participação do processo gráfico nessa memória | 61.599.744 | 58,75 |
| Commit privado visível | 199.454.720 | 190,21 |
| Soma dos conjuntos residentes, com possível repetição de páginas | 462.694.400 | 441,26 |
| Commit compartilhado | 92.868.608 | 88,57 |
| Variação do uso físico do sistema contra os controles | +209.944.576 | +200,22 |
| Contabilização proporcional ao final, mediana do limite inferior | 129.486.848 | 123,49 |
| Contabilização proporcional ao final, mediana do limite superior | 175.751.168 | 167,61 |

Todas as páginas compartilháveis das leituras finais atingiram o teto de sete no contador de compartilhamento do Windows. A própria memória privada residente superou a meta de 100.000.000 bytes. A variação observada do sistema ficou entre +194.332.672 e +212.560.896 bytes. Cada diretório WebView2 de teste, inicialmente vazio, terminou com aproximadamente 8,10 MB, incluindo caches do navegador. Esses tamanhos não identificam conteúdo do usuário. Ao fim do minuto os contadores dos processos registraram cerca de 7,8 MB lidos e 7,0 MB gravados por abertura, incluindo operações fora de arquivos.

O uso físico do sistema e a memória dos processos respondem a perguntas diferentes. A diferença ambiental é a mediana visível menos a média das medianas do ambiente antes da abertura e depois do fechamento. A consulta de páginas residentes não permite atribuir a propriedade exclusiva das páginas compartilhadas. Os [limites de contabilização](../memory/protocol.pt-BR.md) permanecem mesmo quando há uma faixa proporcional. Essas medições não comprovam a meta de RAM incremental.

## Reprodução

Use os [pré-requisitos históricos](latency.pt-BR.md), os executáveis revisados nas pastas de artefatos fora do Git e o WASM web e sua interface JavaScript gerados para a fonte indicada. O recibo local vem da verificação do artefato Windows. Troque cada identificador pelo informado pelo coletor. A mediana usa a média aritmética dos dois valores centrais quando a amostra é par. O p95 usa a posição ordinal arredondada para cima.

```powershell
$env:DARS_RECEIPT = 'artifacts/objective-08/windows-review-16807197979/verified-provenance.json'
node scripts/objective-08/performance/pairs.mjs candidate
node scripts/objective-08/performance/report-pairs.mjs candidate candidate-XXXXXX
node scripts/objective-08/performance/pairs.mjs single
node scripts/objective-08/performance/report-pairs.mjs single single-XXXXXX
node scripts/objective-08/performance/core.mjs desktop
node scripts/objective-08/performance/core.mjs web
```

A [medição anterior do núcleo](preliminary-core-web.json) pertence a outro commit e ficou fora do resumo da candidata.
