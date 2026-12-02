# Precisão, intervalos e decisões

[English](precision-propagation.md) · [Contrato de valores](value-contract.pt-BR.md)

Para um inteiro, decimal ou fração exata, o representante coincide com a entrada matemática. Para um resultado irracional ou medido, o Rust pode calcular exatamente sobre o representante fornecido e ainda assim obter uma aproximação da grandeza original. O fluxo conserva tanto a prova da etapa Rust quanto a informação sobre a precisão da grandeza.

## O caso da raiz quadrada

1. O Standard calcula `sqrt(2)`. O representante exibido é `1.41421356237309504880169`. O motor também fornece os extremos racionais inferior e superior.
2. O quadrado dos dígitos exibidos é uma fração exata ligeiramente superior a 2. Já o intervalo que contém o quadrado da grandeza original estende-se aos dois lados de 2. O fluxo preserva essa diferença.
3. A igualdade ou a ordenação exata em relação a 2 ficam indeterminadas com esse intervalo. A comparação com 3 demonstra que o quadrado é menor. Neste exemplo, o intervalo completo do motor permite demonstrar igualdade aproximada com tolerância absoluta explícita de `1e-40`. A tolerância pertence a essa comparação e é registrada no fluxo.

Quando um caderno ou fórmula reexecuta a expressão de origem, o Rust pode obter um novo intervalo mais estreito. Demonstrar identidades simbólicas exige suporte próprio. Uma comparação intervalar pode ser inconclusiva mesmo quando existe uma demonstração algébrica independente. [Teste reproduzível](../../../apps/web/tests/transfer-value.test.mts)

## Garantias disponíveis

| Origem ou operação | O que a integração certifica |
| --- | --- |
| Standard | Fração ou intervalo fechado de extremos racionais. Uma aproximação histórica do Standard com erro certificado de apresentação admite o valor exibido mais ou menos esse erro. |
| Soma, subtração, mudança de escala, multiplicação e divisão | Operações sobre os extremos racionais exatos. Se o intervalo do divisor puder conter zero, a divisão não recebe verificação. |
| Potências inteiras limitadas | Potências dos extremos e extremos internos relevantes, incluindo o zero quando a base pode mudar de sinal e o expoente é um inteiro positivo par. Domínios incertos são rejeitados. |
| Chamadas gerais e resumos | Na ausência de uma regra de propagação confiável, o registro preserva a aproximação e informa a limitação. O resultado exato da etapa Rust sobre os representantes não elimina a incerteza das entradas originais. |
| Simulação | A prova conserva semente, método e resultados amostrais. Erro amostral, intervalo de confiança e quantis empíricos descrevem o modelo estatístico. Eles não certificam o valor exato do alvo matemático. |
| Apresentação e controles do método | Precisão de apresentação e arredondamento acompanham a prova original. Tolerâncias do método e estimativas de erro permanecem identificáveis separadamente do intervalo certificado. |

Para `lt`, a separação estrita dos intervalos em ordem crescente demonstra verdadeiro. Se todo valor possível à esquerda for maior ou igual a todo valor possível à direita, o resultado é falso. Nos demais casos, é indeterminado. A regra para `gt` é simétrica. Na igualdade com tolerância `t`, se todo o intervalo da diferença pertencer a `[-t,t]`, o resultado é verdadeiro. Se estiver totalmente fora, é falso. A igualdade exata usa `t = 0`. Uma entrada aproximada sem intervalo certificado torna a comparação indeterminada. Essa situação impede a escolha silenciosa de um dos dois ramos ordinários. [Operações intervalares](../../../apps/web/src/transfer-rational.ts) · [Execução do fluxo](../../../apps/web/src/automation-flow.ts)

O transporte limita o tamanho da representação racional e dos coeficientes inteiros intermediários. Aumentar a entrada, as referências ou as iterações não autoriza reduzir a precisão. A operação pode recusar uma representação excessiva ou informar que ainda não há intervalo certificado.
