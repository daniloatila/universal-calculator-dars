# Resultados no Windows físico

[English](physical-windows-results.md)

O executável x64 verificado da execução `46886042025` abriu e calculou no Windows físico. As duas versões usaram WebView2 158.0.4370.45. [Identidade do pacote](windows-artifact.json) · [Método](windows-method.pt-BR.md)

| Métrica | 0.6.0 | 0.6.1 |
| --- | ---: | ---: |
| Abertura até resultado Padrão conferido (ms) | 548,3 | 551,5 |
| Mediana de 12 recálculos (ms) | 48,45 | 45,81 |
| Primeira execução do caderno (ms) | 833,1 | 849,0 |
| Recálculo seletivo após editar a taxa (ms) | 830,6 | 845,6 |
| Execução da automação financeira (ms) | 221,3 | 217,1 |
| Prova exportada do fluxo (bytes) | 14052 | 44891 |
| Bytes acumulados cobrados do orçamento do fluxo | 53560 | 257981 |
| Executável Windows (bytes) | 25769984 | 25963008 |
| ZIP de revisão (bytes) | 8337420 | 8381929 |
| Pico de workers simultâneos nos testes pareados de produtividade | 2 | 2 |
| CPU em repouso (% de um processador lógico) | 0,31 | 0,00 |
| Memória residente privada em repouso (MiB) | 112,2 | 117,8 |
| Memória privada comprometida em repouso (MiB) | 253,2 | 260,7 |
| Conjunto residente total em repouso (MiB) | 389,3 | 394,8 |
| Uso físico do sistema, repouso menos ambiente inicial (MiB) | 115,3 | 178,6 |
| Processos restantes após o encerramento | 0 | 0 |

A aplicação passou nas 17 verificações históricas do Windows, nos cinco exemplos financeiros offline e nos sete módulos científicos e de dados. A comparação financeira histórica foi reproduzida. O aplicativo empacotado registrou 25 módulos e conferiu os hashes dos 22 WASM pela leitura dos respectivos bytes. Os três módulos de produtividade e a inteligência desativada concluíram os casos locais. O transporte nativo também concluiu os ensaios consentidos com servidores sintéticos em loopback numérico. [Teste histórico](windows-regression.json) · [Candidata](windows-candidate.json) · [Transporte nativo](windows-intelligence-native.json)

A tabela apresenta a mediana das amostras da árvore de processos. Os conjuntos residentes incluem páginas compartilhadas. A memória comprometida privada pode incluir páginas fora da RAM. As variações do sistema inteiro refletem outras atividades e o ensaio inclui instrumentação. A meta de menos de 100 MB de RAM física incremental permanece em aberto. Nenhum servidor de modelos de IA foi iniciado. [Dados por fase em bytes](physical-windows-comparison.json)
