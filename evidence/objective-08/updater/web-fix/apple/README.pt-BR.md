# Verificações do Safari na compilação web corrigida

[English](README.md) · [Revisão da atualização web](../README.pt-BR.md) · [Conciliação](reconciliation.json)

## Arquivos e escopo

A [compilação Apple Silicon](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49416426242) e a [repetição](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49421767235) usam a fonte `a2722b8a5c0390441436f0a4c7748c14be114ad3`. O [manifesto](artifact-manifest.json) identifica a aplicação web estática, o pacote para simulador iOS e o IPA sem assinatura para dispositivos. O coletor verificou os três hashes SHA-256 e as atestações de compilação do GitHub. Esses arquivos servem apenas para esta revisão web. A [matriz nativa](../../../compatibility.pt-BR.md) e sua contagem de pacotes continuam vinculadas a `11c8cfc`.

O [recibo de implantação](../public-publish.json) vincula a revisão `f1b60d0` do Pages aos mesmos 114 arquivos e 22 módulos WASM do frontend usado na repetição. O SHA-256 agregado é `b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1`. O Safari acessou os arquivos de produção extraídos por um servidor local. A [demonstração pública](../public-demo.json) e as [verificações da interface](../ux/README.pt-BR.md) tiveram ensaios próprios.

## Observações

O [ensaio inicial](ios-ipados/ios-ipados.json) usou os simuladores de iPhone 16e e iPad Air de 11 polegadas (M3) com iOS 26.2. O Safari exibiu a sequência `6`, `6*`, `6*7` e retornou `42` nos campos visível e canônico do [telefone](ios-ipados/captures/ios-ipados/safari-iPhone.png) e do [tablet](ios-ipados/captures/ios-ipados/safari-iPad.png). O script acionou os botões visíveis pelo DOM. Um teste posterior de toque pelo WebDriver excedeu o tempo limite na tecla 6 nos dois simuladores, sem leitura da expressão.

O [recibo da repetição](distribution/replays/49421767235/ios-ipados/observation.json) separa duas formas de entrada. No Safari do iPhone, a sessão do WebDriver chegou a `42` por ativação pelo DOM e depois excedeu o prazo no teste de toque da tecla 6. O WebDriver não conseguiu criar uma sessão no iPad. O XCUITest executou de forma independente a sequência completa de toques no [Safari do iPhone](distribution/replays/49421767235/ios-ipados/xcui-iPhone-safari.png), no [Safari do iPad](distribution/replays/49421767235/ios-ipados/xcui-iPad-safari.png), no [aplicativo do iPhone](distribution/replays/49421767235/ios-ipados/xcui-iPhone-native.png) e no [aplicativo do iPad](distribution/replays/49421767235/ios-ipados/xcui-iPad-native.png). As quatro verificações confirmaram as expressões intermediárias e o resultado acessível `42`. Os dois testes do Xcode terminaram com código 0.

Os dois ensaios alternaram para Ajustes por intervalos de 3, 1 e 8 segundos em cada dispositivo. Nas 12 retomadas do aplicativo, o processo permaneceu ativo e o primeiro quadro observado mostrou ao menos quatro rótulos. As observações ocorreram de 3,81 a 18,02 segundos após o retorno. Incluem a demora da captura e não descartam uma tela em branco transitória. O coletor verificou os hashes de quatro imagens iniciais e sete da repetição. A repetição não determina a causa da falha anterior no Intel nem comprova o comportamento de uma tela sensível ao toque física, a assinatura de produção ou a aprovação pelas lojas.

## Reprodução

O ensaio usou Python 3.14.10 e PowerShell com System.Drawing no Windows. A verificação online usa Git e GitHub CLI com [acesso de leitura aos arquivos e atestações](../../../platform-compatibility/distribution/README.pt-BR.md). Execute na raiz. Com acesso aos arquivos originais do GitHub Actions, use o primeiro comando para verificar as entradas e obter os recibos. O segundo usa os registros e imagens preservados localmente e os confere entre si e com a implantação. Uma nova verificação das atestações depende dos arquivos originais.

```powershell
python -B -X utf8 evidence/objective-08/updater/web-fix/apple/verify.py --replay 49421767235
python -B -X utf8 evidence/objective-08/updater/web-fix/apple/verify.py
```
