# Transferências no Automation Studio da versão 0.6.0 auditada

[English](baseline.md) · [Documentos dos fluxos e provas exportadas](baseline-flows.json)

Em 2 de dezembro de 2026, o Microsoft Edge 158.0.4370.45 executou dois fluxos sintéticos pelo editor do Automation Studio. Os 110 arquivos de produção coincidiram com o conjunto registrado para o código `9ca50cffaa31ab71867809c473968f3fcd46368d`. O teste observou zero requisições fora da origem local da aplicação. [Identidade da compilação histórica](../integrated-audit/browser.json)

| Operação na 0.6.0 | Resultado observado |
| --- | --- |
| Juros compostos de 100 BRL e 100 USD, separadamente, a 10% por um período | Os dois campos `amount_exact` continham `110`. |
| Soma e subtração genéricas dos campos | Os resultados foram `220` e `0`. |
| Igualdade, maior e menor no operador genérico | As decisões foram verdadeiro, falso e falso, respectivamente. |
| Scenario Comparator com as provas originais dos juros compostos | Incompatível, com `currency_mismatch` e sem diferença numérica. |
| Raiz quadrada de 2 no Standard | O resultado apresentado foi `1.41421356237309504880169`, com erro absoluto certificado de `5e-24`. |
| Quadrado do resultado transferido | A prova seguinte apresentou um racional exato ligeiramente maior que 2. A igualdade retornou falso e o teste de maior retornou verdadeiro. |

O quadrado do representante decimal é `20000000000000000000000036084798954427049468561/10000000000000000000000000000000000000000000000`. Esse resultado está correto para o literal. O cálculo anterior havia produzido uma aproximação certificada de uma grandeza cujo quadrado matemático é 2. A transferência genérica perdeu essa distinção. No caso financeiro, o acesso ao campo numérico removeu a moeda antes da operação seguinte.

O roteiro recebe como primeiro argumento uma cópia preservada de `apps/web/dist` da versão original. Ele confere o hash de todo o conjunto antes de abrir o navegador local. O segundo argumento opcional salva as provas obtidas pela interface. [Roteiro de reprodução](../../../scripts/reproduce-flow-060.mjs)
