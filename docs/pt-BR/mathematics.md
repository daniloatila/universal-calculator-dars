# Convenções matemáticas

[English](../en/mathematics.md) · [Exemplos guiados](user-guide.md) · [Sintaxe da calculadora Padrão](standard.md) · [API](cli-sdk.md)

## Leia a prova antes de reutilizar um valor

Um resultado pode ser exato, simbólico ou aproximado. Confira domínio, restrições, unidades, método, premissas e arredondamento junto com o número exibido. Uma fração como `13/21` preserva o valor exato. A apresentação decimal pode ocultar essa precisão. Em fórmulas e automações, mantenha o valor tipado e o intervalo certificado, quando houver. Extrair o decimal exibido produz um escalar separado.

**Exatidão e incerteza são questões distintas.** Um cálculo pode ser exato para uma taxa presumida ou uma medida de comprimento sem eliminar a incerteza da entrada. Um intervalo de confiança estatístico descreve uma inferência sob determinadas premissas. Um intervalo numérico certificado delimita um valor matemático. A tolerância de um método numérico é um critério de parada. Cada grandeza tem seu próprio significado.

| Motor | Exemplo ou convenção | O que conferir |
| --- | --- | --- |
| Padrão | `0,1+0,2` resulta em `3/10`. A porcentagem relativa de `200+10%` produz 220. | O decimal é arredondado para até 24 algarismos significativos. Os limites de raízes irracionais precisam sustentar o arredondamento exibido. |
| Científica | `sin(90°)` resulta em 1. | Confira se o modo usa graus, radianos ou grados, a precisão solicitada e o domínio real ou complexo. A concordância em duas precisões de trabalho, isoladamente, não certifica um limite de erro. |
| Álgebra | `(x^2-1)/(x-1)` simplifica para `x+1` se x ≠ 1. | Preserve os valores excluídos mesmo após cancelar um fator. |
| Cálculo | A integral de x² de 0 a 1 é 1/3. Inverter os limites troca o sinal. | A quadratura numérica pode informar uma estimativa sem certificação. Confira singularidades e lacunas no domínio. |
| Álgebra linear | Trocar duas linhas de posição inverte o sinal do determinante. | Diferencie operações matriciais exatas de decomposições numéricas. Verifique posto e condicionamento. |
| Geometria | Um triângulo de lados 3, 4 e 5 tem área 6 e perímetro 12. | A área usa unidades quadradas. Inverter os vértices de um polígono inverte a orientação. |
| Matemática Discreta | Escolher 4 entre 10 produz 210 combinações. | Especifique se a ordem e a repetição importam. |
| Programador | O hexadecimal FF em 8 bits representa −1 com sinal e 255 sem sinal. | Registre base, sinal e largura. Deslocamentos lógicos e aritméticos têm regras distintas. |
| Conversor | 0 °C equivale a 32 °F. Uma variação de 0 °C equivale a uma variação de 0 °F. | As dimensões precisam ser compatíveis. A conversão monetária usa taxa, fonte e datas de validade informadas. |
| Data e Hora | Duas horas locais podem ter a mesma leitura no relógio durante uma transição de horário de verão. | Escolha o fuso e resolva explicitamente horários ambíguos. Dias civis e horas decorridas podem divergir. |
| Financeira | Para principal P, taxa periódica i e n períodos, o montante composto é P(1+i)ⁿ. | Alinhe periodicidades e sinais dos fluxos. A taxa interna de retorno pode ter várias raízes. Confira o estado da busca e os intervalos racionais informados. |
| Investimentos | Um aporte no início do período acumula um período de crescimento a mais em relação ao aporte no fim. | Registre momento dos aportes, inflação, custos e premissas tributárias. |
| Empréstimos | No sistema de amortização constante, o valor inicial da amortização corresponde ao principal dividido pelo número de períodos. | Compare saldo devedor, vencimentos, encargos e arredondamentos por linha ou ao final. |
| Tributos | Uma regra pode depender da data do evento, da base tributável e do prazo de manutenção. | Confira a regra registrada e sua vigência. O resultado descreve o cenário compatível e as premissas informadas. |
| Negócios | Custo 100 e acréscimo de 25% sobre o custo resultam em preço 125. A margem bruta é 25/125 = 20%. | Identifique se o denominador é o custo ou o preço de venda. |
| Estatística | Para 1, 2, 3, 4, 5 a soma dos desvios quadráticos é 10. A variância amostral usa 10/4 e a populacional usa 10/5. | Guarde a política para dados ausentes, os pesos, o método dos percentis e as premissas do teste. |
| Probabilidade | P(X ≤ x) + P(X > x) = 1. Para eventos A e B, max(0, P(A)+P(B)−1) ≤ P(A∩B) ≤ min(P(A),P(B)). | Uma densidade contínua é medida por unidade. Caudas binary64 muito pequenas exigem comparação relativa. Uma probabilidade condicional indefinida não equivale a zero. |
| Simulação | Para reproduzir, mantenha semente, modelo, número de amostras, versão do motor e parâmetros. | A variação amostral permanece. Para perdas históricas, a cauda superior pode incluir uma fração de uma observação. |
| Otimização | A bisseção de x²−2 em [0,2] isola a raiz positiva. | Confira continuidade e convergência. Só o resíduo pequeno não garante erro pequeno em x. |
| Física e Engenharia | Com 9 V sobre 6 Ω, a corrente é 1,5 A e a potência é 13,5 W no modelo de corrente contínua indicado. | Confira unidade de cada entrada, restrições físicas e premissas do modelo. |
| Laboratório de gráficos | Uma curva amostrada de 1/x precisa manter uma lacuna no zero. | Uma malha finita pode deixar escapar raízes, extremos e detalhes estreitos. Verifique os candidatos analiticamente. |
| Laboratório de dados | Os decimais 1,25 e 2,50 de um CSV têm média exata 15/8. | Preserve o hash da fonte, configurações de importação, transformações, tipos e valores ausentes. Resultados armazenados de uma planilha podem estar desatualizados. |

## Transferência entre motores

O **Caderno Matemático** ordena os cálculos pelas dependências. Depois de uma edição, confira as células afetadas e as dependências com falha. O **Estúdio de Fórmulas** identifica a definição e suas dependências por versão. Guarde as definições para reproduzir uma execução salva. O **Estúdio de Automação** mantém unidades, contexto monetário e incerteza numérica. Uma comparação pode ficar indeterminada se os intervalos se sobrepuserem. Defina um ramo explícito para esse caso.

O quadrado da velocidade tem dimensão m²/s². A aceleração tem dimensão m/s². O teste de transferência rejeita essa substituição mesmo que os dois valores se pareçam com números comuns. Uma operação entre moedas também exige conversão explícita com taxa e procedência.

## Confira um resultado de forma independente

1. Salve um exemplo fictício com a precisão solicitada e a notação original.
2. Derive uma referência sem chamar o mesmo avaliador. Para um círculo ou fluxo de caixa, altere a escala e preveja o efeito antes de recalcular.
3. Compare as frações exatas diretamente. Para aproximações, documente uma tolerância adequada à escala e ao método. Verifique o erro absoluto perto do zero e confira se probabilidades positivas pequenas foram perdidas por arredondamento.
4. Repita nas plataformas desejadas com as mesmas entradas e opções. Dois ambientes podem reproduzir o mesmo erro. Guarde a referência independente junto com a comparação.

[Auditoria reproduzível e limites conhecidos](../../evidence/objective-08/mathematical-audit/README.pt-BR.md) · [Verificações de manutenção](maintenance.md)
