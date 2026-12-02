# Unidades compostas no Automation Studio

[English](dimensional-contract.md) · [Provas do Rust e operações recusadas](dimensional-cases.json)

Na 0.6.2, o Automation Studio interpreta separadamente a unidade do operando esquerdo, a do direito e a do destino solicitado. O Formula Studio e o Automation Studio compartilham os mesmos mapas limitados de símbolos e expoentes inteiros. Em `m/s`, o metro tem expoente 1 e o segundo, −1. A multiplicação soma os expoentes de cada símbolo, a divisão os subtrai e a potência inteira multiplica todos pelo expoente da operação. Um fator com expoente zero desaparece. Dois mapas são equivalentes quando cada símbolo tem o mesmo expoente, independentemente da ordem dos fatores. [Álgebra compartilhada](../../../apps/web/src/formula-expression.ts) · [Transferência e validação prévia](../../../apps/web/src/transfer-value.ts)

Elevar 5 m/s ao quadrado produz 25 m²/s². Dividir 6 m por 2 m/s produz 3 s, pois o segundo tinha expoente −1 no divisor. Os destinos incorretos `m/s^2` e `1/s` agora produzem o erro `unit`. O fluxo só cria a requisição ao motor depois de validar a dimensão. O Rust calcula o resultado numérico, e o registro de transferência associa o resultado, a unidade e a origem dos operandos àquela execução. Os dois casos recusados no navegador ficaram sem prova de cálculo do Standard. [Exportações da 0.6.1](dimensions-before.json) · [Exportações da 0.6.2](dimensions-after.json) · [Verificação das chamadas e dos recursos](../../../scripts/verify-automation-flows.mjs)

| Operação | Valor e unidade esperados |
| --- | --- |
| (5 m/s)² | 25 m²/s² |
| 6 m ÷ (2 m/s) | 3 s |
| 2 m × 3 m | 6 m² |
| 10 m² ÷ 2 m | 5 m |
| 2 kg × (3 m/s²) | 6 kg·m/s² |
| (12 m/s) ÷ (3 m/s) | 4, adimensional |
| 4 m × 2 s | 8 m·s |
| 1 m + 20 cm com destino explícito em cm | 120 cm |
| 1 m + 1 s | Rejeição antes da execução |
| 110 BRL + 110 USD | Rejeição antes da execução |

A tabela de testes fornece resultados esperados calculados de maneira independente. Ela cobre produtos de duas unidades compostas, divisores com vários fatores, potências aplicadas a expoentes, potências negativas e zero, cancelamento e mudança da ordem dos fatores em operações e comparações posteriores. Cada um dos 17 casos aceitos tem uma nova prova do Rust. O registro contém o motivo de recusa de outros 13 planos. O mesmo arquivo de testes verifica unidades malformadas tanto na entrada quanto no destino. [Testes](../../../apps/web/tests/transfer-value.test.mts) · [Coletor reproduzível](collect-dimensional.mts)

## Notação, escalas e limites

- Os documentos de fluxo usam notação ASCII, como `kg*m/s^2`, `m^2/s^2` e `1/s`. O símbolo `1` indica uma grandeza adimensional. Uma barra afeta o fator seguinte. Para vários fatores no denominador, usam-se divisões sucessivas ou expoentes negativos. A gramática de unidades compostas recusa espaços, multiplicação implícita, unidades com parênteses e a grafia tipográfica `m·s`.
- Uma expressão de unidade admite até 64 caracteres. Cada símbolo nomeado admite até 16 caracteres e cada mapa aceita até 16 fatores distintos com expoente diferente de zero. O expoente de cada fator permanece entre −24 e +24. A potência de uma grandeza física exige expoente inteiro, adimensional e exato. O Rust verifica o domínio numérico, inclusive a divisão por zero.
- Os símbolos preservam suas escalas. Valem diretamente `cm/s * s = cm` e `m/s / (m/s) = 1`. A razão `cm/m` carrega uma diferença de escala e não pode ser declarada `1` por cancelamento. Um produto em centímetros também não pode aparecer automaticamente em metros. Soma e subtração podem declarar um destino explícito para as escalas lineares já tabeladas de comprimento, tempo, massa e diferença de temperatura. Outras conversões suportadas passam pelo Conversor. A aritmética composta não expande nomes de unidades derivadas, como N, em fatores do SI.
- Uma soma pode escrever os mesmos fatores em outra ordem. Por exemplo, 1 m·s mais 2 s·m, com destino `s*m`, produz 3 s·m e conserva a possibilidade de comparar e reutilizar o resultado. A conversão de 36 km/h para 10 m/s também admite comparação com um literal de 10 m/s. Ao somá-la a outros 10 m/s, a grandeza conserva o domínio físico de velocidade declarado pelo Conversor. Dois domínios explícitos incompatíveis, como energia e torque, continuam impedindo a operação mesmo que os fatores das unidades coincidam.
- Os fatores de uma unidade composta declarada não podem conter temperaturas absolutas, mesmo que se cancelassem. A automação continua recusando a aritmética afim de temperaturas absolutas nas operações genéricas. Diferenças como `delta_degC` podem participar de produtos lineares. O Formula Studio conserva suas regras para subtrair duas temperaturas da mesma escala absoluta e para somar uma diferença compatível.
- O Formula Studio calcula taxas monetárias declaradas em uma moeda. Dividir 5 USD por 2 s produz exatamente 5/2 USD/s. A exportação conserva a unidade e a prova. A automação trata esse valor monetário composto como opaco para a aritmética e as comparações genéricas. Uma razão declarada entre moedas diferentes e um rótulo que elimina a moeda por cancelamento são recusados. O câmbio conserva sua operação própria, com taxa, data e fonte explícitas.
- Uma prova salva conserva a saída registrada. Um novo cálculo volta a validar a unidade de destino. [Histórico e reprodução](compatibility.pt-BR.md)
