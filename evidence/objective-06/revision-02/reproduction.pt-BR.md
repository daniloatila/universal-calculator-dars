# Como reproduzir a correção dimensional

[English](reproduction.md)

Use a distribuição web de produção preservada da 0.6.1 ou uma compilação que reproduza seu hash publicado. O código original é `bec5cc65086d28dc9dada2f8c76aefb11fc79e0d`. Os 111 arquivos da distribuição original compõem o SHA-256 `1cc76bae7026736c653ca6f5ecec117af4cb0947ddbe119a5cf2ab7ac8d563d9`. O reprodutor confere esse hash antes de servir os arquivos em loopback numérico. [Identidade publicada](../revision-01/browser.json)

Parta da raiz do repositório com as dependências fixadas e o Chrome instalado. Atribua a `$previousDist` e `$currentDist` os diretórios separados de produção da 0.6.1 e da 0.6.2. Use em `$source` o SHA completo de implementação do relatório atual. As primeiras duas execuções gravam os recibos no mesmo diretório. O script de desempenho lê os hashes publicados no próprio diretório e salva o resultado da repetição no arquivo indicado pelo último argumento.

```powershell
$env:DARS_BROWSER_CHANNEL='chrome'
$out='artifacts/objective-06/revision-02/reproduction'
node scripts/reproduce-flow-dimensions.mjs before $previousDist bec5cc65086d28dc9dada2f8c76aefb11fc79e0d "$out/dimensions-before.json"
node scripts/reproduce-flow-dimensions.mjs after $currentDist $source "$out/dimensions-after.json"
node evidence/objective-06/revision-02/benchmark-dimensions.mjs $previousDist $currentDist "$out/benchmarks.json"
node scripts/verify-automation-flows.mjs "$out/automation.json"
node evidence/objective-06/revision-02/verify-chained-dimensions.mjs $currentDist $out
```

O reprodutor abre quatro definições de uma etapa no editor real do Automation Studio. Para cada execução, guarda o estado exibido e a prova integral exportada. O primeiro par eleva 5 m/s ao quadrado e solicita `m^2/s^2` ou `m/s^2`. O segundo divide 6 m por 2 m/s e solicita `s` ou `1/s`. Os resultados esperados vêm dos expoentes independentes de comprimento e tempo. Um fluxo rejeitado de uma única instrução ainda contabiliza essa instrução no orçamento. O verificador de automações também conta os despachos à sessão do worker nos dois casos inválidos.

| Destino solicitado | 0.6.1 | 0.6.2 |
| --- | --- | --- |
| Quadrado em `m^2/s^2` | `unit` | 25 |
| Quadrado em `m/s^2` | 25 | `unit` |
| Divisão em `s` | `unit` | 3 |
| Divisão em `1/s` | 3 | `unit` |

A execução corrigida reabre as duas provas v2 originais com unidades incorretas. A interface mostra as saídas históricas e exige preparar uma cópia de trabalho antes de recalcular. O mesmo destino incorreto produz o erro `unit`. Uma nova prova v3 identifica a execução corrigida. Uma definição v2 sem prova abre para revisão e informa que um novo cálculo usará as regras dimensionais da 0.6.2. [Provas originais](dimensions-before.json) · [Provas corrigidas e importação](dimensions-after.json) · [Código do ensaio](../../../scripts/verify-flow-dimensions-ui.mjs) · [Amostras de desempenho](benchmarks.json)

O código intermediário `38b763b` da 0.6.2 revelou dois casos adicionais. Depois de somar grandezas com uma ordem diferente nos fatores do destino, o resultado recusava nova soma ou comparação com um literal escrito no mesmo destino. Uma velocidade convertida apresentava a mesma falha. Seis provas originais são comparadas com a execução final. O mesmo script abre duas provas genuínas do Formula Studio exportadas na 0.6.1 e confere as respectivas provas históricas do Rust. A fórmula da taxa monetária admite recálculo segundo as regras atuais. O alias histórico da temperatura em Celsius permanece disponível para leitura. [Provas intermediárias](intermediate-chained-before.json) · [Provas finais](chained-after.json) · [Histórico de fórmulas](formula-history.json)
