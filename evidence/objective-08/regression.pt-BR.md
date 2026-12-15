# Regressão e revisão independente

[English](regression.md) · [Registro](tests.json) · [Identificação dos testes locais](integrated-audit/case-ids.json) · [Reprodução](reproduction.pt-BR.md)

O [mapeamento histórico](integrated-audit/tests.json) preserva dez suítes e 602 posições. Cada entrada registra a quantidade original, uma suíte atual aprovada e o recibo. Algumas contagens de navegador integram uma suíte maior. Repetir um vetor em CLI, WASM e SDK verifica fronteiras diferentes. As contagens não devem ser somadas em um total geral.

| Verificação | Evidência |
| --- | --- |
| Núcleo, CLI, nativo, workers e navegador | [Referência no Windows físico](integrated-audit/historical-native.json), [regressão do executável](integrated-audit/windows/physical-regression.json), [Chrome e offline](integrated-audit/browser.json), [Ubuntu](integrated-audit/regression.json) |
| Matemática avançada e finanças | 2.355 posições independentes de matemática, 305 verificações CLI/WASM, 577 casos financeiros independentes, 306 projeções, 36 reproduções de simulação e 23 grupos de dados. [Resultado hospedado](integrated-audit/regression.json) · [Formatos](integrated-audit/current-formats.json) |
| Vetores independentes | 925 resultados nativos e 925 WASM com as mesmas entradas. 913 idênticos e 12 dentro das comparações numéricas documentadas. [Métodos](mathematical-audit/README.pt-BR.md) · [29 verificações de caderno, fórmulas e automação](mathematical-audit/workspaces.json) |
| Interfaces | [CLI e SDKs](cli-sdk/README.pt-BR.md), [sessão de capacidades](integrated-audit/session.json), 17 planos dimensionais válidos e 13 recusados. |
| Idiomas e interação | 272/272 identidades mantidas no navegador, 132 testes Node, 1.050 comparações de módulos e 42 de Inteligência. [Catálogos](internationalization/README.pt-BR.md) · [Interface e acesso](accessibility/README.pt-BR.md) |
| Atualizações | [34 cenários históricos e 20 corretivos](updater/updater-regression.json). Uma resposta assinada real em loopback e um HTTP 503 provocado na agenda testada complementam uma simulação de interface no navegador. [Transporte](updater/web/ci-frontend/periodic.json) · [Exportação](updater/web/lock-export.json) |

## Mudanças após a segunda revisão

Uma revisão separada da implementação reproduziu quantis discretos incorretos e erros em intervalos estreitos em `22526c6`. A primeira correção passou nesses controles. Outra verificação independente em `e6e3ad6` encontrou cancelamento numérico na lognormal, arredondamento de parâmetros de forma e perda da prova anterior antes de validar a importação. Os [achados](findings.json) vinculam as correções às evidências atuais. A [observação intermediária de temporização](integrated-audit/review-controls.json) e a reutilização de compilação antiga do SDK permanecem documentadas. Essa revisão interna é separada da aceitação independente do proprietário.

Os testes de interação desktop são funcionais. Podem coincidir com perfis de medição prolongada e não substituem a comparação controlada de tempos. A [cobertura](coverage.json) separa os conjuntos de fontes. A [compatibilidade](compatibility.pt-BR.md) distingue verificação do arquivo de execução de um pacote instalado.

A [revisão web](updater/web-fix/README.pt-BR.md) preservou os nomes das suítes. Acrescentou verificações da ausência de aviso na primeira abertura e da preservação da última escolha offline confirmada na troca de worker. A versão anterior falhou na segunda verificação no Chrome. As novas execuções permanecem separadas das contagens iniciais.

A [execução web hospedada](integrated-audit/web-source-ci.json) passou nas quatro verificações de `a2722b8`. O [registro de regressão](integrated-audit/web-regression.json) manteve os resultados da execução dos pacotes. A etapa de cobertura científica inclui as verificações adicionais. Para reproduzir, execute `python -B evidence/objective-08/integrated-audit/collect-regression.py hosted a2722b8a5c0390441436f0a4c7748c14be114ad3 49416428515`.
