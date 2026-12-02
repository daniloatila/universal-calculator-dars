# Objetivo 06 · Revisão corretiva do DARS 0.6.1

[English](REPORT.md) · [Critérios de aceitação](acceptance.json) · [Resultados dos testes](tests.json)

O DARS 0.6.1 conserva a moeda, a unidade e a incerteza de um valor quando outro cálculo o utiliza. A avaliação independente de **88/100** refere-se à **0.6.0**. A aprovação do Objetivo 06 pelo proprietário permanece pendente. A passagem para **READY_FOR_REVIEW** exige a regressão e os ensaios no Windows físico aprovados, as evidências publicadas e quatro jobs verdes do GitHub Actions tanto no código corrigido quanto no commit da entrega. Os Objetivos 01 a 05 conservam suas aprovações. Os Objetivos 07 e 08 continuam sem início. [Código corrigido](https://github.com/daniloatila/universal-calculator-dars/commit/bec5cc65086d28dc9dada2f8c76aefb11fc79e0d) · [CI do código](https://github.com/daniloatila/universal-calculator-dars/actions/runs/46886042025)

## O que mudou no cálculo

| Caso | Observado na 0.6.0 | Verificado na 0.6.1 |
| --- | --- | --- |
| 110 BRL e 110 USD | Depois de extrair `amount_exact`, a soma genérica retornava 220 e a igualdade retornava verdadeiro. O Scenario Comparator financeiro identificava corretamente a incompatibilidade. | Soma, subtração e as três comparações recusam a mistura das moedas. Com uma taxa sintética explícita de 5 BRL por USD, data de referência e fonte da taxa, 110 USD convertem-se em 550 BRL. Somar 110 BRL produz então 660 BRL. |
| Quadrado de `sqrt(2)` | Ao elevar o decimal apresentado ao quadrado, o Rust obtinha um racional exato ligeiramente superior a 2. O fluxo selecionava o ramo “maior que” para a grandeza original. | A prova do Rust registra o cálculo exato sobre o representante fornecido. O valor transferido conserva um intervalo certificado que contém 2. Esse intervalo deixa a igualdade exata indeterminada. A tolerância absoluta explícita de `1e-20` permitiu demonstrar a igualdade aproximada no ensaio. |

A reprodução conferiu o hash publicado dos arquivos de produção, executou os dois fluxos no editor original e exportou as provas. Os testes corretivos também cobrem campos aninhados, unidades, fórmulas, iteração, reprodução e a escolha explícita de usar os dígitos apresentados como novo escalar. [Provas originais](baseline.pt-BR.md) · [Provas da correção](automation-after.json) · [Regras de precisão](precision-propagation.pt-BR.md)

O Math Notebook mantém o tipo de um valor referenciado entre células, tabelas e registros salvos. O Formula Studio pode recalcular no Rust uma dependência irracional cuja expressão foi preservada. O Automation Studio registra a origem dos campos selecionados, o critério das decisões e as premissas de conversão. Uma prova de fluxo v1 abre para inspeção e exige migração explícita para habilitar novo cálculo. Com orçamento de 24.576 bytes, duas requisições excessivas foram recusadas antes de criar um worker. Um fluxo menor terminou na mesma sessão. [Contrato de valores](value-contract.pt-BR.md) · [Automação](automation.pt-BR.md) · [Compatibilidade](compatibility.pt-BR.md)

## Custo da correção

A mesma instalação do Edge executou as duas versões de produção com os mesmos dados sintéticos. Houve um aquecimento e cinco medições por fluxo e versão. A tabela mostra a mediana do tempo medido dentro do fluxo. Os quatro cálculos conservaram seus resultados matemáticos. O histograma estatístico passou a exportar as frequências como inteiros nativos. Na 0.6.1, o contador cumulativo de bytes inclui os metadados de transferência. A RAM física tem medição própria. [Comparação pareada e amostras](flow-benchmarks.json)

| Fluxo local | 0.6.0 | 0.6.1 |
| --- | ---: | ---: |
| Financeiro | 78,0 ms | 96,3 ms |
| Empresarial | 113,4 ms | 128,7 ms |
| Estatístico | 26,7 ms | 31,2 ms |
| Simulação com semente fixa | 35,1 ms | 46,7 ms |

A meta de menos de 100 MB de RAM física incremental no modo básico permanece aberta. O registro de desempenho abrange inicialização, latência do Standard, recálculo seletivo do caderno, tamanho das transferências, workers e encerramento dos processos. [Benchmarks](benchmarks.json) · [Método de medição no Windows](windows-method.pt-BR.md)

O executável x64 abriu e calculou no Windows físico. Na medição pareada, a abertura até o primeiro resultado conferido passou de 548,3 para 551,5 ms e o recálculo seletivo do caderno passou de 830,6 para 845,6 ms. A prova da automação financeira cresceu de 14.052 para 44.891 bytes com os novos metadados. Os dois aplicativos encerraram todos os seus processos observados. [Resultados no Windows](physical-windows-results.pt-BR.md) · [Identidade do pacote](windows-artifact.json)

## IA e limites da validação

A IA inicia desativada. As propostas revisadas podem solicitar expressões científicas, juros compostos, conversão de comprimento, estatística descritiva ou lei de Ohm. Essas são as cinco operações diretas desta revisão. O usuário autoriza a execução e o Rust calcula o resultado. Os três estúdios também aceitam propostas de documentos declarativos para revisão. No teste do OCR local, a imagem impressa continha `2+3` e o Rust retornou 5 após confirmação. No teste de voz, o Edge consultou a disponibilidade em sete idiomas, com o microfone fechado e sem reproduzir áudio. [Gateway e operações disponíveis](gateway.pt-BR.md) · [Observações do navegador](intelligence-browser.json)

Em 2 de dezembro, o diretório configurado de modelos do Ollama continha zero manifestos e zero arquivos de conteúdo (blobs). A inspeção do Windows não encontrou processo, serviço ou porta em escuta associado aos provedores. As portas padrão do Ollama e do LM Studio recusaram as consultas de inventário em IPv4 e IPv6. **A inferência com modelo treinado continua bloqueada por falta de um serviço local disponível.** Os ensaios dos protocolos usaram respostas controladas. Chamadas comerciais reais, ditado por microfone e reprodução acústica continuam sem validação. A investigação preservou a VPN, as políticas de rede e as proteções do Windows. [Diagnóstico dos serviços](local-services-diagnostic.json) · [Registro do modelo real](intelligence-real-model.json) · [Privacidade](privacy.pt-BR.md)

A regressão abrange 25 módulos, sete idiomas, tema azul-marinho escuro de fábrica, cinco perfis adaptativos, 1.050 comparações direcionais de idiomas dos módulos e outras 42 da IA. A primeira execução completa no Edge teve 265 aprovações e duas falhas nos testes de exportação. Os observadores de rede incluíram a interface interna de downloads do próprio navegador. Os mesmos testes e observadores passaram integralmente no Chrome instalado (267/267) e no Chromium do Linux (267/267). Os 261 testes herdados foram identificados por arquivo e nome. A regressão também passou nos 100 testes de Node e nas 17 verificações históricas do executável Windows. A medição LLVM cobriu 6.823 de 7.107 linhas dos motores científicos (96,00%). [Primeira rodada do Edge](edge-first-run.json) · [Registro de regressão](regression.pt-BR.md) · [Reprodução](reproduction.pt-BR.md)

Na primeira tentativa, o GitHub cancelou o job de macOS antes de alocar um runner ARM64. Os jobs de segurança, Windows e Ubuntu terminaram com sucesso nessa tentativa. O histórico de CI identifica a reexecução individual de macOS no mesmo commit. [Aviso de capacidade do GitHub](hosted-capacity.json) · [Histórico de jobs por tentativa](ci.json)
