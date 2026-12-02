# Regressão da versão 0.6.0 para a 0.6.1

[English](regression.md)

O código `bec5cc65086d28dc9dada2f8c76aefb11fc79e0d` passou em 267 testes no Google Chrome instalado 158.0.8127.108, incluindo os 261 testes de Chrome da versão anterior, identificados por arquivo e título. Todos os 100 testes Node passaram. O executável Windows passou nas 17 verificações históricas no WebView2 físico 158.0.4370.45. [Google Chrome](browser.json) · [Windows](windows-regression.json) · [CI](https://github.com/daniloatila/universal-calculator-dars/actions/runs/46886042025)

A primeira execução física no Edge 158.0.4370.45 passou em 265 de 267 testes. As duas verificações de exportação capturaram recursos internos de download do Edge. Ambas as listas de falhas continham apenas URLs edge://. O Chrome repetiu a suíte completa com os mesmos testes e observadores de requisições. [Edge](edge-first-run.json)

As 602 verificações históricas abrangem o cálculo, a interface e os sistemas operacionais. Estão incluídas nas suítes atuais, que exercitam algumas operações em mais de uma camada. [0.6.0](../integrated-audit/regression.json)

| Verificações históricas | Posições | Evidência |
| --- | ---: | --- |
| Testes Rust Standard e de valores estruturados | 16 | [ci.json](ci.json) |
| Oráculo CLI com Fraction e Decimal | 157 | [regression.json](regression.json) |
| Oráculo estruturado em WASM | 291 | [regression.json](regression.json) |
| Paridade Standard entre CLI e WASM | 20 | [regression.json](regression.json) |
| Testes Node | 57 | [browser.json](browser.json) |
| Equivalentes Chromium em dispositivo físico | 27 | [browser.json](browser.json) |
| Navegador de produção offline | 10 | [browser.json](browser.json) |
| WebView2 do Windows físico | 17 | [windows-regression.json](windows-regression.json) |
| Testes hospedados de credenciais do Windows | 2 | [ci.json](ci.json) |
| Testes hospedados de capacidades do Windows | 5 | [ci.json](ci.json) |

As referências independentes coincidiram em 2.355 casos de matemática avançada e 577 casos financeiros. O motor nativo e o WASM coincidiram em outras 305 comparações matemáticas. A comparação de cenários financeiros passou em 84 casos independentes, 84 entre plataformas e 79 reexecuções de provas. As 36 configurações de reexecução de simulação com semente reproduziram suas referências. A revisão do Data Lab passou em 23 grupos e comparou 31 requisições entre o nativo e o WASM. [JSON](regression.json)

O navegador Chromium instalado verificou dez comportamentos offline, cinco exemplos financeiros e sete científicos. Os 25 módulos passaram pelas 42 mudanças direcionais entre idiomas. As 1.050 comparações dos módulos foram repetidas. O painel de IA reproduziu o exemplo financeiro em outros 42 pares direcionais. [JSON](locale-transition-matrix.json)

Os quatro fluxos salvos reproduziram as provas de finanças, negócios, estatística e simulação com semente. Duas requisições excederam o limite de bytes antes de criar um worker. Outros testes atingiram os limites de linhas e iterações e verificaram cancelamento e recuperação. O navegador exercitou os cinco perfis adaptativos, os sete idiomas e o tema escuro padrão em sistemas configurados nos modos claro e escuro. [Automation](automation-after.json) · [JSON](regression.json)

A cobertura de linhas medida pelo LLVM no Linux atingiu 96,00% (6823/7107) nos motores científicos. Optimization cobriu 906/967 linhas. As 61 linhas ainda descobertas incluem saídas defensivas de iteração e leitura de coeficientes, acompanhadas desde a revisão anterior. A medição atual discrimina os totais e as linhas cobertas por arquivo. [LLVM](coverage.json)
