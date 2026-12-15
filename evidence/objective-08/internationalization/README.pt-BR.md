# Revisão da interface nos sete idiomas

[English](README.md) · [Interface e acessibilidade](../accessibility/README.pt-BR.md)

Execute `node scripts/objective-08/ux/audit.mjs` na raiz do repositório após compilar a aplicação web. O script compara todas as chaves com o inglês, verifica a quantidade de cada marcador de substituição, a normalização NFC, os espaços nas extremidades e os caracteres de substituição. Rejeita controles de incorporação, sobrescrita e isolamento direcionais. Registra separadamente as marcas de direção e frases de várias palavras mantidas em inglês. Os hashes e totais por arquivo estão em [catalogs.json](catalogs.json).

## Revisão editorial

A revisão comparou os títulos e as categorias dos 25 módulos, as ações e mensagens da busca, a recuperação de falhas e as traduções compartilhadas por termos diferentes. Cada catálogo ganhou mensagens de busca, uma ação para limpar o filtro e um atalho para a área de trabalho. A busca ignora acentos de letras latinas e trata espaços consecutivos e hífens da mesma forma. Preserva os sinais combinantes das demais escritas. O texto normalizado da busca nunca passa para os campos de cálculo.

| Idioma | Decisão da revisão |
| --- | --- |
| Inglês | Diferenciar a ausência de resultados do módulo ativo mantido no seletor nativo. |
| Português brasileiro | Esclarecer o zoom, a amortização extraordinária e a nova tentativa de abertura do módulo. Preservar o nome DARS Intelligence. |
| Chinês simplificado | Diferenciar tarifas e despesas, resultado líquido e ganho líquido. Orientar a recarga do módulo após falha. |
| Hindi | Diferenciar a amortização de empréstimos e as métricas indefinidas de pagamentos genéricos e de um indicador indefinido. |
| Espanhol | Distinguir amortizações extraordinárias de pagamentos extras e esclarecer a ação para tentar novamente. |
| Árabe | Distinguir o objetivo da otimização do zoom e o valor mínimo do limite inferior. Preservar a marca de direção antes do ano na referência ao IBS e à CBS. |
| Francês | Diferenciar a receita de vendas e esclarecer a nova tentativa de abertura. |

O navegador verifica quatro grupos, 25 opções distintas e o título correspondente em cada idioma. O árabe mantém a leitura da direita para a esquerda. Expressões, teclado numérico e resultados matemáticos conservam sua direção de escrita. A verificação cobre a estrutura dos catálogos e decisões editoriais específicas. A revisão integral por falantes nativos permanece sem comprovação. A equivalência numérica entre idiomas depende das suítes separadas de transição dos cálculos e do DARS Intelligence.

Cada catálogo contém 1.927 chaves e 29 ocorrências de marcadores. A revisão visual do gráfico em português encontrou o valor interno `approximate` no cabeçalho do resultado da fonte `f2cbb57`. A comparação de chaves não detecta texto emitido fora dos catálogos. A fonte `22526c6` passou a usar os mesmos rótulos de exatidão do registro de cálculo. O [gráfico atualizado em português](../../../docs/images/objective-08/pt-BR/graph-lab.png) mostra “Aproximado”. A auditoria executou o exemplo nos sete idiomas e verificou o texto exibido em cada um.

## Limites decimais e importação UTF-8

As [verificações no navegador](imports.json) usaram a fonte `11c8cfc` após a inclusão de 28 rótulos de simulação e 11 de probabilidade em cada catálogo. A simulação exibiu todos os dígitos do limiar de entrada `0,100000000000000001` nos sete idiomas. O teste avalia a exibição do valor fornecido. As trajetórias simuladas continuam usando binary64. Para eventos com probabilidades de 0,6 e 0,5, o navegador indicou independência com interseção de 0,3 e dependência com interseção de 0,300000000000000001 em cada idioma. Cada teste comparou a resposta exibida ao resultado canônico.

O importador de arquivos rejeitou seis classes de sequências UTF-8 inválidas e preservou Unicode válido, o caractere literal U+FFFD e uma marca de ordem de bytes interna. A marca inicial UTF-8 continua aceita. O Chrome rejeitou JSON corrompido e aceitou a cópia válida em cinco fluxos, incluindo cadernos, fórmulas incorporadas, Formula Studio, Automation Studio e propostas do DARS Intelligence. As requisições permaneceram no servidor local. Nenhum provedor de IA participou do teste.

Em compilações anteriores, um arquivo recusado podia desvincular a prova da automação ativa. O teste abre uma prova histórica, tenta uma importação inválida e verifica que as versões 1 e 2 continuam exigindo migração explícita. Uma prova v3 com resultado alterado ainda produz divergência na reexecução. O último resultado verificado do fluxo continua disponível para exportação. Um arquivo inválido do DARS Intelligence preserva a proposta e a prova anteriores e exige nova validação antes de outra execução.

Execute `node scripts/objective-08/ux/imports.mjs` na raiz com Node 24 e os mesmos arquivos de produção do teste de acessibilidade. A opção `--unit` verifica apenas o decodificador. A opção `--imports-only` ignora as verificações de simulação e probabilidade. O recibo completo exige a execução integral.
