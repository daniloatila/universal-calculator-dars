# Revisão da interface e da acessibilidade

[English](README.md) · [Evidência](audit.json) · [Revisão dos idiomas](../internationalization/README.pt-BR.md)

A fonte `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` passou por 75 verificações do axe sem violações reportadas. Nenhuma das 525 observações de layout apresentou rolagem horizontal da página. O Chrome 158.0.8127.109 executou a compilação web de produção no Windows.

## Escopo e resultados

A versão candidata abre em azul-marinho escuro mesmo quando o navegador solicita o modo claro. O usuário ainda pode escolher outro tema. O layout anterior comprimia o seletor de módulos na mesma linha dos botões de controle em telas estreitas. A nova versão reserva uma linha para a busca, preserva o seletor nativo com grupos e dá nomes acessíveis aos controles compactos. O teclado da calculadora padrão cabe nas telas testadas de [375 × 812 com toque emulado](pt-BR-touch.png) e [1280 × 800 no desktop](en-standard-1280.png). A [interface em árabe a 320 pixels](ar-standard-320.png) conserva a ordem visual do teclado.

A revisão inicial revelou bordas de campos com pouco contraste e diferenças entre rótulos visíveis e nomes acessíveis nos controles de memória, potência, limpeza, histórico e células do caderno. A análise de resultados inconclusivos do axe também encontrou elementos sem função semântica com rótulos incompatíveis para valores ausentes nos gráficos. Os novos controles usam verbos traduzidos ou ícones. O histórico descreve o resultado separadamente, as ações do caderno expõem os identificadores das células e os dados indisponíveis têm alternativa textual. O [Laboratório de gráficos](graph-lab.png) diferencia as curvas e legendas pelo traço. O controle por teclado expõe as coordenadas do ponto selecionado.

## Verificações e interpretação

- O navegador examinou os 25 módulos em sete idiomas. Cada uma das 175 combinações passou por larguras de 1280 e 320 pixels CSS com texto padrão e 640 pixels CSS com tamanho de fonte raiz dobrado. Em `surfaces`, cada tupla traz a largura da tela, o percentual de fonte e o excesso horizontal da página em pixels. Tabelas podem ter rolagem própria.
- A matriz do axe inclui cada módulo em inglês e o Padrão nos demais idiomas nas duas larguras extremas. Também cobre configurações e área de trabalho em cinco combinações de tema e preferência do sistema, erro de cálculo, histórico e gráfico com duas curvas. As regras incluem níveis A e AA até a WCAG 2.2 conforme implementados no axe. Cada verificação identifica regras inconclusivas.
- O cálculo do contraste usa luminância relativa sRGB. A amostra inclui os extremos do gradiente, painéis, campos, superfícies elevadas e teclas. Para erros, usa os fundos do painel e do visor. O script também confere a preferência por movimento reduzido e o foco visível em cores forçadas.
- O percurso por teclado verifica o atalho para a área de trabalho, configurações, Escape, Tab, Ctrl+K, setas da busca, composição de texto, encerramento e retomada do módulo, recuperação após divisão por zero, histórico e seleção de pontos no gráfico. A árvore de acessibilidade do navegador expõe o resultado como região de anúncio sem interrupção. A interação por toque faz uma multiplicação, verifica altura mínima de 44 pixels nas teclas e controles do módulo e encontra ferramentas sem exigir acentos latinos ou espaçamento exato.

A referência foi a [WCAG 2.2](https://www.w3.org/TR/WCAG22/), incluindo [contraste não textual](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [foco não encoberto](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) e [tamanho mínimo do alvo](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). Houve inspeção visual das capturas. O Playwright forneceu os eventos de teclado, a emulação de toque e a ampliação da fonte. A fala de leitores de tela nativos, o toque físico, o zoom do navegador e todos os estados interativos ainda exigem verificação complementar. A revisão não certifica conformidade integral com a WCAG.

### Investigação das regras inconclusivas

As menores relações de contraste da amostra foram 10,69 no texto principal, 6,66 no secundário, 6,80 nos erros, 5,85 no contorno de foco e 3,06 nas bordas dos campos. Veja os temas [claro](theme-light-dark.png) e [OLED](theme-oled-light.png). Os 15 avisos de sobreposição vieram do painel de configurações e dos dois controles de módulo atrás dele nas cinco combinações de tema. No teste de teclado, Tab saiu das configurações e fechou o painel. Os demais avisos envolvem gradientes e rótulos simbólicos como raiz quadrada e setas dos gráficos. A revisão comparou exemplos visuais com os nomes acessíveis. O registro preserva as contagens inconclusivas, inclusive observações repetidas do mesmo controle.

## Reprodução

Com as dependências web, os arquivos Rust/WASM gerados e um navegador local do Playwright, execute `npm --prefix apps/web run build` e depois `node scripts/objective-08/ux/audit.mjs` na raiz do repositório. Esta execução usou `DARS_BROWSER_CHANNEL=chrome` e a compilação Vite isolada em `artifacts/objective-08/ux/dist` com a opção `--isolated`. O script inicia e encerra uma prévia local e grava registros e capturas em `artifacts/objective-08/ux`. A opção `--quick` pula o axe e gera outro arquivo. A evidência publicada exige a execução completa.

Use `node scripts/objective-08/ux/capture.mjs` com as mesmas opções para reproduzir as [dez capturas de desktop](screens.json) com os exemplos internos e casos de regressão aritmética. Os arquivos são gravados em `artifacts/objective-08/ux/screens`. As imagens em [inglês](../../../docs/images/objective-08/en/) e [português brasileiro](../../../docs/images/objective-08/pt-BR/) preservam a saída original do navegador em 1×.

Os [testes de tela curta](short-screen.pt-BR.md) cobrem rolagem e toques por coordenadas. A [revisão web](../updater/web-fix/ux/README.pt-BR.md) repetiu a auditoria de interface após a correção do registro.
