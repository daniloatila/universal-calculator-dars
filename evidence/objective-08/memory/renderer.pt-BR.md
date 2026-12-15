# Memória do renderizador e conexão de observação

[English](renderer.md) · [Critérios do estudo](protocol.pt-BR.md) · [Ensaio de 40 ciclos](renderer.json) · [Ensaio cruzado do observador](observer.json)

**A conexão de observação afetou a retenção de objetos.** A população adicional de nós do DOM e de inscrições em eventos caiu depois que a conexão original do Playwright foi encerrada e o renderizador fez a coleta de lixo. O processo nativo e o documento continuaram os mesmos. O commit do renderizador permaneceu elevado. Os ensaios não permitem atribuir todo esse commit ao observador nem confirmar vazamento do produto.

Os dois ensaios usaram o executável Windows do commit `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` com WebView2 158.0.4370.61. Eles ocorreram após o [estudo qualificado](README.pt-BR.md), em processos de teste novos, com perfis aquecidos e ciclos mistos mais curtos. Apenas esses diagnósticos solicitaram coletas explícitas de lixo do V8. Seus dados permanecem fora do estudo de 30 minutos.

## Vinte e quarenta ciclos

Seis sessões completaram 40 ciclos cada. Três receberam solicitações de coleta nos ciclos 20 e 40, com a conexão de observação original ainda aberta. As três restantes passaram o mesmo intervalo sem solicitação. Depois de 20 ciclos, todas mostraram 17.571 nós totais do DOM e 600 conectados. Solicitar uma coleta nesse momento não reduziu o total.

Após 40 ciclos e a segunda intervenção, as três sessões tratadas registraram 33.691 nós totais por sessão. As demais registraram 34.029–34.641. As seis mantiveram 600 nós conectados. A ferramenta desconectou e reconectou cada aplicativo, verificou a origem temporal do documento e solicitou uma coleta nos seis. Os contadores convergiram para 1.451 nós e 275 inscrições em eventos JavaScript por sessão. O commit privado do renderizador ficou entre 44,87 e 48,27 MB antes da carga repetida e entre 86,33 e 90,37 MB após a última coleta. A memória comprometida e os objetos vivos têm ciclos de vida distintos.

## Controle do efeito de uma coleta adicional

A repetição usou outras seis sessões aquecidas com 20 ciclos cada. Os dois grupos receberam todas as solicitações de coleta. Variou apenas o momento da reconexão do observador. Os valores indicam os totais de nós e inscrições em eventos JavaScript por sessão. Os três participantes de cada grupo coincidiram em todas as etapas da tabela.

| Após uma coleta comum | Sessões 1, 4 e 5 | Sessões 2, 3 e 6 |
| --- | ---: | ---: |
| Conexões originais | 17.571 / 1.375 | 17.571 / 1.375 |
| Primeiro grupo reconectado | 1.451 / 275 | 17.571 / 1.375 |
| Segundo grupo também reconectado | 1.451 / 275 | 1.451 / 275 |

Uma coleta adicional na conexão original manteve as contagens. Encerrar a conexão original antes da coleta reduziu a população medida em 16.120 nós e 1.100 inscrições por sessão. O heap em uso após a reconexão dos dois grupos ficou em 7,35–7,40 MB. O commit privado do renderizador continuou entre 81,61 e 90,64 MB, acima dos 44,70–48,08 MB iniciais. O ensaio separa a população de objetos dependente da conexão da memória ainda comprometida. Atribuir sua origem ao WebView2, ao Playwright ou ao aplicativo exigiria evidência adicional das alocações.

## Preservação do estado da calculadora

Nos dois ensaios, a quantidade de nós conectados ao DOM permaneceu em 600 após atingir o limite do histórico. As consultas de eventos mostraram 195 inscrições na árvore do documento e 19 na janela. As sessões CDP de diagnóstico liberaram o grupo de objetos identificado e foram desconectadas após cada consulta. A Standard manteve a resposta conferida de 81 e 32 entradas de histórico. Nos 360 lotes adicionais, a prova apresentada ocupou 468 bytes UTF-8, a capacidade linear WASM ficou em 1.179.648 bytes, cada superfície produziu 8.828 bytes e cada resultado do Data Lab ocupou 781 bytes. Nenhum worker ou processo observado permaneceu após o encerramento. Nenhuma configuração de produção foi alterada para forçar a coleta, recarregar o documento ou limpar o histórico.
