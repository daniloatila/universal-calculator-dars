# Transferência de valores entre motores

[English](value-contract.md) · [Incerteza e decisões](precision-propagation.pt-BR.md)

Cada cálculo gera uma Calculation Proof de esquema 1. Um valor transferido desse cálculo também recebe um registro tipado de versão 1. O registro aponta para a prova e o campo de origem. Ele pode ser inspecionado ou exportado com as etapas do fluxo. Um registro histórico aguarda reexecução autorizada para obter verificação.

| Campo | Significado |
| --- | --- |
| `canonical`, `display` | Representante utilizado na aritmética e apresentação de origem. Inteiros, decimais e frações são transportados como texto. As comparações usam coeficientes racionais com inteiros limitados. O Rust produz o resultado da operação matemática. |
| `kind`, `unit`, `dimension` | Escalar, quantidade com unidade, valor monetário, métrica financeira, estatística ou campo de significado opaco. Um campo opaco admite inspeção e fica indisponível para aritmética genérica. |
| `context`, `required` | Identidade da métrica financeira, base de cálculo, moeda, periodicidade, horizonte, data de referência e outras premissas aplicáveis. Para estatísticas, informam a natureza e a medida. A ausência de contexto obrigatório impede comparação genérica. |
| `exactness`, `interval`, `precision`, `tolerance`, `errorEstimate`, `limitation` | Precisão da origem e evidência sobre o valor derivado. Um intervalo tem extremos racionais. Pode haver aproximação sem intervalo certificado. |
| `provenance` | Identificador e caminho de origem, entradas imediatamente anteriores e tipo de transformação. Uma projeção do motor também registra módulo, operação, versão do motor e algoritmo. A notação de origem acompanha a prova quando informada. O histórico do fluxo conserva o cálculo e suas entradas. |

[Esquema de intercâmbio](../../../schemas/transfer-value-v1.schema.json)

## Ler e extrair um resultado

Nas chamadas da integração, o Rust fornece descritores do mesmo catálogo de métricas usado pelo Scenario Comparator. A receita financeira é executada uma vez. Por exemplo, juros compostos retornam `amount` e `amount_exact`. A extração de qualquer um conserva moeda, horizonte, identidade da métrica e montante canônico. A prova histórica de juros compostos traz informações suficientes para recuperar esses campos. Métricas sem classificação reconhecida em recibos anteriores permanecem opacas. Uma sequência de dígitos em um campo não basta para declarar grandeza adimensional. [Catálogo Rust](../../../crates/dars-universal/src/finance/metric_catalog.rs) · [Implementação](../../../apps/web/src/transfer-value.ts)

A integração do Standard conserva a fração ou o intervalo certificado codificado pelo motor no campo opcional `standard_value`. As integrações financeiras usam o campo opcional `transfer_metrics`. As provas anteriores de esquema 1 continuam legíveis. Os campos importados exigem ação separada para reexecutar. Novos documentos e recibos identificam sua interpretação pelo formato do estúdio ou pela política de execução. [Leitor de provas](../../../apps/web/src/calculation-proof.ts) · [Compatibilidade](compatibility.pt-BR.md)

Soma, subtração e comparação genéricas exigem unidades e contextos financeiros compatíveis. Quantias numericamente iguais em BRL e USD, por exemplo, não estabelecem igualdade financeira. Permanecem distintos os horizontes, as convenções de taxas, margem e markup, valores brutos e líquidos. O Scenario Comparator normaliza as taxas previstas em seu próprio contrato. A conversão monetária explícita no fluxo registra moedas de origem e destino, taxa positiva fornecida, data da cotação e fonte. O cálculo usa a taxa informada localmente.

Para escalas lineares com suporte, o fluxo permite informar a unidade de destino, por exemplo `1 m + 20 cm` expresso em centímetros. Comprimento e tempo são dimensões distintas. Temperaturas absolutas e diferenças de temperatura conservam sua natureza. Operações e escalas fora da aritmética genérica podem usar o conversor registrado ou o contrato de fórmulas apropriado. Uma comparação de sinal pode usar o zero literal adimensional como referência para uma quantidade tipada. Dois resultados com unidades diferentes continuam sujeitos à verificação de compatibilidade.

A etapa explícita `extract_scalar` exige que se registre a finalidade. Ela cria uma entrada adimensional a partir do *número apresentado*, registra o operando de origem e identifica a transformação. Isso permite reproduzir uma conta feita sobre um número publicado com arredondamento. A nova entrada representa os dígitos exibidos e perde a identidade da moeda, da distribuição amostral ou da grandeza matemática anterior ao arredondamento.

Os testes específicos obtêm cálculos reais da CLI de release e verificam frações com referências independentes, câmbio, bases de taxas, dimensões, precisão e campos opacos. Execute `node --experimental-strip-types --test apps/web/tests/transfer-value.test.mts` após compilar a CLI de release. [Testes executáveis](../../../apps/web/tests/transfer-value.test.mts)

Uma segunda verificação extrai as receitas distintas dos 84 casos revisados do comparador e confronta cada projeção válida de primeiro nível com o descritor Rust. Execute `node --experimental-strip-types evidence/objective-06/revision-01/verify-finance-transfers.mjs` para reproduzir o recibo. [JSON](financial-transfer-audit.json)
