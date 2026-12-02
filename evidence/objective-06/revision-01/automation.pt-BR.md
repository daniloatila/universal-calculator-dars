# Execução e reprodução de fluxos da versão 2

[English](automation.md) · [Esquema do fluxo](../../../schemas/automation-flow-v2.schema.json) · [Exemplos e provas da correção](automation-after.json)

Uma referência seleciona um valor de uma etapa anterior. O valor conserva tipo, origem e incerteza ao passar por listas, seleção de campos, iterações e exportações. A referência ao campo `amount_exact` de juros compostos mantém a moeda e o contexto financeiro exigido pela métrica. Ao receber duas moedas incompatíveis, a etapa `choose` termina antes de executar um ramo. Para comparar os cenários financeiros completos, use a etapa `comparison` com os dois resultados originais.

| Operação da versão 2 | Como especificar |
| --- | --- |
| Aritmética | Informe `left`, `operator` e `right`. Declare a unidade de destino em `unit` para converter escalas compatíveis, como metros e centímetros. |
| Conversão monetária | Use `convert_currency` com `value`, `to`, taxa exata e positiva `rate`, data ISO `reference_date` e fonte da taxa `rate_source`. A prova conserva a taxa e a moeda de origem. |
| Comparação | A etapa `choose` aceita `eq`, `lt` e `gt`. O ramo opcional `indeterminate` deve produzir o mesmo identificador de saída dos demais ramos. Sem ele, uma comparação indecidível encerra a execução com erro explícito. A igualdade admite tolerância absoluta não negativa em `tolerance`. |
| Uso do número apresentado como novo literal | `extract_scalar` exige um `value` e uma finalidade escrita em `purpose`. A etapa registra origem, unidade e incerteza do valor original. O novo escalar representa o número exibido. |

A prova da versão 2 contém os resultados exportados e um segundo objeto, `values`, cujas chaves são caminhos JSON Pointer. Por exemplo, `/squares/0` identifica o primeiro valor da saída `squares`. A prova do motor na operação de elevar ao quadrado pode indicar aritmética exata sobre o representante fornecido. O valor transferido ainda pode conter um intervalo para a grandeza original. A decisão registra operandos, relação, tolerância quando informada e resultado. A reprodução de uma prova v2 compara saídas, etapas, hashes de origem e valores transferidos.

Uma prova da versão 1 abre para inspeção dos resultados históricos. Selecione **Preparar cópia na versão 2** para habilitar um novo cálculo. No caso de um fluxo v1 sem prova, o editor informa as regras atuais antes de executar. A chamada programática exige migração explícita. No histograma estatístico, a versão 2 conserva os números inteiros nativos do Data Lab. A versão 1 representava as mesmas frequências como texto decimal.

A auditoria utilizou um orçamento reduzido de 24.576 bytes. As requisições que excederam o tamanho aceito pelo motor ou o orçamento das referências expandidas foram rejeitadas antes de criar um worker. Um fluxo menor terminou na mesma sessão. Uma data do Data Lab passou à operação de calendário conservando o hash de origem e a data ISO. Os quantis de uma simulação com semente fixa alimentaram a estatística descritiva. A combinação de um quantil com a variância da mesma simulação foi rejeitada. [Verificações controladas](automation-after.json) · [Verificador](../../../scripts/verify-automation-flows.mjs)
