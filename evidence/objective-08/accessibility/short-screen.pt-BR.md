# Toques com pouca altura visível

[English](short-screen.md) · [Arquivos originais](short-screen-original.json) · [Arquivos corrigidos](short-screen.json) · [Evidências da Apple](../compatibility.pt-BR.md)

Na [segunda tentativa Intel](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152066238957), o teste de Safari no iPhone SE parou na tecla 6. A verificação do Safari pelo WebDriver já havia obtido 42 pelos eventos da página. As duas verificações usaram abas diferentes. Uma captura posterior ao cálculo não localiza a tecla na outra aba no momento da falha.

No Windows, o [teste](../../../scripts/objective-08/ux/short-screen.mjs) serviu por loopback os mesmos 114 arquivos de execução de cada revisão. Chrome e Playwright WebKit usaram tela móvel com densidade de 2×. As dimensões foram 375 × 667, o mesmo tamanho com uma margem inferior conservadora de 88 pixels, 375 × 548, 375 × 480, 320 × 460 e 667 × 303. A margem é uma condição do teste. Nenhum desses ambientes simula a barra real do Safari.

Na execução original do WebKit, cinco das seis primeiras visitas mostraram um aviso indevido de atualização. Em 375 × 667, o centro da tecla 6 ficava em y = 870 pixels CSS e passou para 694 após a correção. Ainda é preciso rolar a tela nessa altura. O Chrome usou gestos sintéticos e o WebKit rolou por script. Ambos conferiram o centro por `elementFromPoint`, exigiram altura mínima de 44 pixels CSS por tecla e tocaram nas coordenadas visíveis, sem clique por seletor.

Nenhuma das 12 sessões corrigidas exibiu o aviso na primeira abertura. Todas leram `6`, `6*` e `6*7` e confirmaram `42` na tela e no valor canônico. O toque não precisou de rolagem automática. Os ensaios não estabelecem a causa da falha no Intel nem certificam toque em um iPhone físico.

Com as duas árvores do Pages no Git, as dependências de navegador do projeto e o Chrome instalado, execute os comandos a seguir. Os hashes das árvores são conferidos antes do uso. Um clone com histórico raso pode precisar dos commits do Pages.

```sh
node scripts/objective-08/ux/short-screen.mjs --original
node scripts/objective-08/ux/short-screen.mjs
```

## Verificação específica do iPhone SE

O [histórico dos executores](safari-attempts.json) separa um erro de compilação, o prazo esgotado ao listar simuladores e uma execução sem registro do XCTest. Nenhum desses ensaios forneceu confirmação de toque. O [coletor específico](../../../scripts/objective-08/ux/safari-page.py) confere o commit do Pages e os 114 arquivos antes de servi-los no simulador descartável. Ele registra as coordenadas da tecla e da área visível, usa movimentos verticais menores, exige uma tecla acessível ao toque e confere as expressões intermediárias antes de aceitar 42. As tentativas ficam separadas da atualização e da distribuição nativa.

O [primeiro registro completo de coordenadas](safari-se-tip.json) localizou a tecla 6 em x = 189 e y = 691, com largura 81 e altura 44 em uma tela de 375 × 667 pontos. As oito leituras foram idênticas. A [captura](safari-se-tip.png) mostra uma dica de favoritos do Safari sobre a parte inferior da tela. O gesto começava perto de x = 45 e y = 480, na borda dessa dica. A tecla nunca apareceu como acessível ao toque nesse ensaio. Essa observação localiza um obstáculo nessa execução. A matriz nativa anterior não preservou um quadro equivalente no momento da falha, o que impede afirmar uma causa comum.

A [execução seguinte](safari-se-readback.json) fechou a dica de favoritos pelo botão identificado e iniciou os gestos mais acima na tela. O topo da tecla 6 passou de y = 691 para 491 pontos. O XCTest tocou os quatro controles e encontrou `6`, `6*`, `6*7` e `42` na árvore de acessibilidade. A [última imagem](safari-se-readback.png) mostra apenas o fundo escuro da página no Safari. O teste permitia um gesto adicional para baixo caso a resposta estivesse fora da área de toque. Essa execução não registrava se o gesto ocorreu nem capturava a tela antes da decisão. A leitura da árvore de acessibilidade não comprova a exibição do resultado nesse quadro.

## Repetição cronometrada com os mesmos arquivos web

A primeira tentativa parou ao iniciar a acessibilidade. O [quadro do simulador](safari-se-ax.png) mostra a calculadora e a dica do Safari. Nenhum teste de toque chegou a ser executado. Uma [repetição do mesmo commit de verificação](safari-se.json) no simulador Intel com iOS 26.2 concluiu os quatro toques. O botão identificado fechou a dica. Após um gesto, o topo da tecla 6 passou de y = 691 para y = 491. Outro gesto revelou a tecla de cálculo.

| Observação | Resultado |
| --- | --- |
| [Antes de rolar de volta](dars-readback.png) | O histórico exibe `6*7` e `42`. O visor principal fica acima da área visível em y = −56. |
| [Primeiro quadro após o gesto para baixo](dars-first.png) | O visor principal mostra `42` em y = 344. |
| [Amostra posterior](dars-settled.png) | A nova captura começou 4,90 segundos após o fim da captura anterior. O visor ainda mostra `42`. O [último quadro](safari-se.png) tem o mesmo hash. |

As observações são pontuais. A primeira captura demorou 4,76 segundos e alterou o ritmo do teste. A causa da tela escura e a dos toques que falharam anteriormente seguem sem comprovação. Esse teste do Safari é distinto do incidente anterior na retomada do aplicativo nativo e da validação em aparelho físico.

Para repetir, use um executor Intel descartável com o mesmo modelo de simulador. O primeiro comando exige permissão de execução do fluxo. Após o término, substitua `RUN` no segundo comando pelo número da execução enquanto o artefato estiver disponível. O coletor confere o arquivo e cada quadro antes de salvar cópias locais. O [histórico das tentativas](safari-attempts.json) e as imagens permanecem disponíveis após a expiração do artefato.

```sh
gh workflow run ci.yml --ref codex/objective-08-global-audit -f ios_review_run=pages -f ios_intel=true
python -B scripts/objective-08/ux/record-safari-page.py RUN
```
