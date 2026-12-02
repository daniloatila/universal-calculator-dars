# DARS Intelligence 0.6.1

[English](gateway.md) · [Esquema das propostas](../../../schemas/intelligence-proposal.schema.json)

A IA inicia desativada. A pessoa pode revisar uma proposta, autorizar o cálculo e reproduzir o documento localmente. Um provedor também pode sugerir um documento inerte para o Caderno, o Formula Studio ou o Automation Studio. Cada estúdio valida o documento quando ele é aberto. [Leitor das propostas](../../../apps/web/src/intelligence-contract.ts)

| Cálculo direto disponível | Entradas aceitas na proposta | Saída Rust usada no resultado portável |
| --- | --- | --- |
| Expressão científica | Gramática da versão 1, até 512 caracteres | Resultado e prova, inclusive para resultados simbólicos |
| Juros compostos | Capital e taxa efetiva decimais, de 1 a 1.200 meses ou anos e uma moeda aceita | Capital futuro e juros com as frações exatas fornecidas pelo motor |
| Conversão de comprimento | Quantidade decimal e duas unidades escolhidas entre mm, cm, m, km, in e ft | Grandeza convertida e unidade de destino |
| Estatística descritiva | De 1 a 32 decimais adimensionais em texto e indicação explícita de população ou amostra | Média, mediana, mínimo e máximo exatos. A prova integral inclui as demais estatísticas |
| Lei de Ohm | Tensão contínua em V ou mV e resistência positiva em ohm ou kohm | Corrente em A e potência em W |

O esquema 1 aceita expressões, juros, perguntas, recusas, explicações e rascunhos. O esquema 2 admite três pares adicionais de módulo e operação com parâmetros fechados. Cada par gera um pedido específico ao motor. A IA não escolhe arquivos, instala ferramentas nem autoriza cálculos. Campos extras, unidades incompatíveis, texto misturado com JSON e operações desconhecidas são recusados antes da execução. A interface permite revisar o pedido e solicitar outra resposta em JSON. [Testes do contrato](../../../apps/web/tests/intelligence.test.mts)

O resultado v2 inclui a interpretação revisada, o pedido canônico, a prova do motor, o estado de extração numérica e os valores individuais com o campo da prova e o algoritmo de origem. Em juros compostos, mês ou ano vêm da interpretação revisada. O Rust calcula com a contagem de períodos. Resultados simbólicos preservam a representação do motor. Ao abrir qualquer versão, o DARS lê a interpretação e exige autorização para calcular novamente. O pedido de explicação tem revisão própria e inclui o resultado realmente obtido, unidades, limitações numéricas e interpretação. A prosa retornada permanece identificada como não verificada. [Evidências do navegador](intelligence-browser.json)

## Disponibilidade dos provedores

Em 2 de dezembro de 2026, às 09h29 de Brasília, as quatro consultas GET de inventário a 127.0.0.1 e ::1 nas portas usuais de Ollama e LM Studio tiveram a conexão recusada. Nas fontes examinadas, o Windows não mostrou processos, serviços, portas em escuta, registros de instalação ou executáveis dos provedores. O repositório local configurado do Ollama tinha zero manifestos e zero arquivos de pesos. Os diretórios convencionais de modelos do LM Studio estavam ausentes. Nenhuma consulta enviou prompt ou credencial. O diagnóstico não abrange instalações portáveis em outros locais, WSL ou destinos personalizados desconhecidos. A causa da recusa não foi atribuída à VPN. [Diagnóstico](local-services-diagnostic.json) · [Estado da inferência real](intelligence-real-model.json)

No Windows físico, o Chrome 158.0.8127.108 informou que o reconhecimento local exigiria download em inglês, português brasileiro, espanhol, francês, chinês simplificado e hindi. Para o árabe, informou indisponibilidade. O Edge informou reconhecimento indisponível nos sete idiomas. Cada execução integral encontrou duas vozes locais de síntese em português brasileiro e zero nos demais idiomas. O inventário de vozes mede disponibilidade. O microfone e a reprodução de áudio permaneceram desligados durante os testes. Ambos os navegadores reconheceram localmente a expressão impressa do PNG e usaram Rust para calcular a expressão revisada. [Observações no Chrome](intelligence-browser.json) · [Observações no Edge](intelligence-browser-edge.json)

## Prazos e autorização

A geração local admite prazo total de até 120 segundos, com seleção inicial de 15 segundos. O inventário e a verificação prévia do modelo local têm teto de 10 segundos. A abertura de conexão local tem teto de quatro segundos dentro do prazo selecionado. O limite de geração externa continua em 30 segundos. O DARS mostra o prazo antes da autorização e o tempo transcorrido durante a chamada, com opção de cancelar. O prazo total abrange eventual carregamento a frio, inferência e recebimento do corpo. As APIs usadas sem streaming não indicam ao vivo a transição entre essas etapas. Sem um modelo treinado disponível, não foi possível medir esses tempos nem determinar um prazo adequado de carregamento a frio. O Ollama pode fornecer durações de carga e avaliação após concluir a chamada. [Resposta do Ollama](https://docs.ollama.com/api/chat) · [Inventário do Ollama](https://docs.ollama.com/api/tags) · [Inventário do LM Studio](https://lmstudio.ai/docs/developer/rest/list)

Os testes nativos cobrem alteração de destino, provedor, corpo e credencial local, vencimento e reuso da autorização, entrada em modo offline, cancelamento, redirecionamento e erros de autenticação e protocolo. Os ensaios usam credenciais sintéticas isoladas e servidores em loopback numérico. Contas comerciais, cobrança e inferência por serviços externos continuam sem validação. [Testes nativos](../../../apps/desktop/src/intelligence_tests.rs) · [Diagnóstico de leitura no Windows](../../../scripts/inspect-intelligence-local.ps1)
