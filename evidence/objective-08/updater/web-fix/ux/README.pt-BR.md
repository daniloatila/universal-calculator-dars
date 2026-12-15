# Verificação da interface após a correção da atualização web

[English](README.md) · [Correção web](../README.pt-BR.md) · [Inventário dos arquivos](binding.json)

O ensaio usou Windows 11, Chrome 158.0.8127.109 e Playwright 1.65.1 em servidor local. A [verificação prévia](../pages-preflight.json) identifica a [compilação a2722b8](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49416426242). O teste leu os 114 arquivos, incluindo 22 módulos WASM, antes e depois da execução. Os dois inventários e a cópia isolada coincidiram com o SHA-256 `b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1`. Esta análise cobre a interface web. A [revisão do atualizador](../README.pt-BR.md) trata da primeira instalação e do aviso de atualização. Os pacotes nativos continuam em `11c8cfc`.

- A [auditoria](audit.json) registrou 75 análises do axe sem violações detectadas. Foram inconclusivas 75 observações sobre contraste e 29 comparações entre rótulo e nome acessível. Essas observações repetidas ainda exigem julgamento humano. Os 25 módulos em sete idiomas passaram por 525 verificações sem transbordamento horizontal da página. As 15 verificações de interação e exibição passaram, incluindo navegação por teclado, cálculo por toque, azul-marinho escuro na primeira abertura, movimento reduzido e cores forçadas. Consulte o [método e os limites](../../../accessibility/README.pt-BR.md).
- Os [sete catálogos](catalogs.json) têm 1.927 chaves e 29 ocorrências de parâmetros cada. Os [testes de importação e casas decimais](imports.json) cobriram cinco caminhos de importação, cinco casos de preservação do trabalho após entrada inválida, sete limiares de simulação localizados e catorze decisões de probabilidade. Não houve requisições externas nesses testes de importação. Consulte a [revisão de idiomas](../../../internationalization/README.pt-BR.md).
- A [comparação](comparison.json) encontrou resultados idênticos na auditoria, nas importações e nos catálogos ao excluir os dois identificadores de compilação. As [dez novas capturas de desktop](screens/manifest.json) mantiveram as dimensões das [capturas anteriores](../../../accessibility/screens.json). Quatro PNGs coincidiram byte a byte. Nos outros seis, a decodificação no Chrome e a comparação de todos os pixels RGBA nas dimensões originais mostraram diferença absoluta máxima de 1 na escala de 0 a 255. Veja o [Laboratório de gráficos em português](screens/pt-BR/graph-lab.png) e o [Data Lab em inglês](screens/en/data-lab.png).

## Reprodução

Use Node 24, as dependências web do repositório e um navegador instalado para Playwright. Na raiz do repositório, defina `$runtime` como o diretório extraído conforme o inventário da verificação prévia. Exclua o marcador `.nojekyll` do Pages. Os scripts usam os arquivos de produção diretamente e gravam apenas em `artifacts/objective-08/ux/web-fix`. A comparação lê os recibos e as capturas originais separadamente. A renderização pode variar conforme o navegador, as fontes e o sistema gráfico.

```powershell
$env:DARS_BROWSER_CHANNEL = 'chrome'
node scripts/objective-08/ux/web-tree.mjs $runtime a2722b8a5c0390441436f0a4c7748c14be114ad3 b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1
node scripts/objective-08/ux/compare-web.mjs
```
