# Memória no Windows da candidata 1.0.0

[English](README.md) · [Protocolo e interrupções](protocol.pt-BR.md) · [Dados de decisão](retention.json) · [Perfis novos](fresh.json) · [Perfis aquecidos](warm.json)

[Decisão sobre a RAM incremental](decision.pt-BR.md) · [Controles do renderizador e observador](renderer.pt-BR.md) · [Medições individuais](../performance/README.pt-BR.md)

**A dívida de memória continua aberta.** No commit `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8`, as três sessões mistas aquecidas preencheram o critério de crescimento sustentado durante a carga. O commit privado também atingiu esse critério após a restauração. Depois de 30 minutos de repouso, o commit privado continuou acima do nível estabilizado nas seis sessões mistas. Os contadores do Windows, isoladamente, não confirmam vazamento de objetos.

## Execução

O executável Windows x64 conferido veio da execução 49385710668, artefato 16807197979, SHA-256 `62a396db0c3dc0b5123ad083db2ce3f729b5832fbbd030a16cb85f45568626f9`. Cada um dos 18 processos completou 20 ciclos e um repouso real de pelo menos 1.815 segundos. Em todas as 360 minimizações a Standard ficou suspensa e sem worker matemático. As 360 restaurações preservaram a resposta e o histórico. Em cinco envios das sessões mistas aquecidas, o botão Calcular estava inicialmente desabilitado. A coleta aguardou a prontidão antes de enviar a ação. Foram conferidos os 480 cálculos da Standard nos lotes, 120 superfícies e 120 somas exatas do Data Lab. Os 762 workers observados encerraram. A ferramenta principal e um observador independente registraram código de saída zero em todos os aplicativos. Nenhum descendente observado permaneceu. Nenhuma das 11.736 leituras primárias das árvores exigiu substituição de contador ausente.

O Windows e o WebView2 divergiram sobre a visibilidade nas 360 observações minimizadas. A janela nativa estava minimizada enquanto o documento continuava indicando visibilidade. O sinal enviado pelo aplicativo e o estado do módulo refletiram corretamente a minimização. Os repousos finais tiveram 122 observações nativas por sessão sem chamadas à interface. A CPU das árvores ficou entre 0,023% e 0,050% de um processador lógico nesses intervalos. A carga pode ser diferente logo após uma entrada.

## Recuperação e retenção

Os números abaixo indicam a diferença entre a mediana do repouso visível final e a linha de base visível estabilizada, em MB decimais. Cada grupo apresenta suas três sessões na ordem das réplicas. A diferença negativa indica redução. O critério de recuperação usa a tolerância de cada contador registrada antes da carga.

| Perfis e carga | Variações de commit privado | Variações de memória privada residente | Recuperação do commit / residente |
| --- | --- | --- | --- |
| Controle novo | +6,62 · +3,34 · +4,92 | −4,70 · −7,75 · −5,89 | 2/3 · 3/3 |
| Standard nova | +14,56 · +16,06 · −10,31 | +11,67 · +14,26 · −11,86 | 1/3 · 1/3 |
| Mista nova | +59,62 · +48,73 · +18,22 | +34,74 · +40,58 · −5,51 | 0/3 · 1/3 |
| Controle aquecido | +6,73 · −1,32 · +5,24 | −6,79 · −3,70 · +2,84 | 2/3 · 3/3 |
| Standard aquecida | +18,05 · +15,63 · +13,41 | +13,46 · −0,23 · +1,14 | 0/3 · 2/3 |
| Mista aquecida | +34,02 · +20,66 · +55,60 | +9,61 · −2,86 · +33,99 | 0/3 · 1/3 |

Os controles também retiveram algum commit após abrir diagnósticos, apresentar a prova e alternar workers. O histórico da Standard chegou a 32 entradas enquanto o controle manteve uma. O limite permaneceu até o ciclo 20. A meta de 100.000.000 bytes de RAM física é avaliada separadamente nas aberturas individuais. As sessões simultâneas compartilham os caches e a pressão de memória do sistema.

## Origem do crescimento repetido

Nos ciclos 6–10, 11–15 e 16–20, o commit privado da árvore mista aquecida cresceu nas três réplicas. Da primeira à última janela, o aumento na carga foi de 13,07, 10,50 e 7,71 MB. Na restauração foi de 15,91, 11,65 e 12,74 MB. Ambos superam a tolerância primária de 5 MiB e os respectivos limites derivados dos controles simultâneos, 5,24 e 8,27 MB decimais. Os conjuntos residentes privado e total também apresentaram crescimento repetido na carga. Os auxiliares repetiram o padrão em todos esses casos. O processo principal não atingiu o critério, tampouco a árvore nova, os controles ou as duas cargas da Standard. Uma fase sem repetição pode ainda ter variação ou retenção.

| Réplica mista | Commit do renderizador na carga, perfil novo (MB) | Commit do renderizador na carga, perfil aquecido (MB) |
| --- | --- | --- |
| 1 | 75,05 → 79,74 → 82,20 | 75,32 → 80,84 → 84,14 |
| 2 | 76,73 → 81,53 → 84,37 | 74,76 → 78,88 → 82,29 |
| 3 | 75,48 → 79,96 → 81,72 | 74,92 → 79,88 → 80,79 |

Depois do repouso, o commit do renderizador ficou entre 27,05 e 30,26 MB acima da base nas seis sessões mistas. A variação do commit do processo gráfico foi de −9,65 a +31,43 MB. A API Intel Direct3D 11 indicou aceleração de composição, rasterização e canvas. A consulta aos contadores de desempenho do Windows retornou `0xc0000bc8`. As medições localizam as alocações por processo sem quantificar a utilização do motor gráfico ou a VRAM.

A memória linear do worker da Standard durante os lotes básicos e mistos ficou em 1.179.648 bytes. O texto da prova apresentada permaneceu em 468 bytes UTF-8. Cada JSON sintético de 14.254 bytes produziu um resultado canônico de 781 bytes no Data Lab. Cada superfície produziu 8.828 bytes e todos os lotes mistos voltaram à Standard sem canvas. Não houve crescimento nessas medidas. O encerramento dos workers e os tamanhos limitados não comprovam a liberação de cada buffer nativo. Nas sessões mistas aquecidas, o heap do renderizador em uso após o repouso ficou em aproximadamente 9,3–10,1 MB, com 17.904–17.921 nós do DOM e 1.677–1.907 inscrições em eventos registradas pelo CDP. O [diagnóstico separado do renderizador](renderer.pt-BR.md) verifica a possibilidade de liberar esses objetos.
