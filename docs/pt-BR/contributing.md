# Como contribuir com o DARS

[English](../../CONTRIBUTING.md) · [Código de conduta](code-of-conduct.md) · [Suporte](support.md)

Um contraexemplo matemático reproduzível, uma tradução corrigida, uma melhoria de acessibilidade, um exemplo mais claro ou uma alteração de código focada são contribuições úteis. Procure relatos existentes antes de abrir outro. Use dados fictícios em exemplos públicos. Para relatos sensíveis, siga o [SECURITY.md](../../SECURITY.md).

## Primeiros passos

1. Leia a [arquitetura](architecture.md), as [convenções matemáticas](mathematics.md) e o [plano do projeto](roadmap.md) para a área desejada.
2. Siga o [guia de compilação](build.md). Comece com uma verificação focada, como `cargo test --locked -p dars-core`. Os testes da interface exigem WASM gerado e alguns usam o CLI compilado em modo release.
3. Trabalhe em uma branch com objetivo único. Separe atualizações de dependências e formatação sem relação com a mudança. Preserve a missão original, o histórico de aceitação e os identificadores de testes existentes.

## Facilite a revisão

- **Matemática.** Mantenha os cálculos em Rust. Limite as entradas e devolva erros estáveis. Preserve os valores exatos e identifique as aproximações. Uma boa regressão traz o valor esperado por cálculo ou referência independente, casos válidos e inválidos próximos e justificativa da tolerância.
- **Interface.** Mantenha disponíveis a expressão original e a entrada normalizada. Verifique teclado, telas estreitas e idiomas pertinentes, incluindo leitura da direita para a esquerda. Preserve o tema escolhido.
- **Dados.** Documente novos destinos, conteúdos enviados, retenção, permissões e operações de arquivo. A abertura de um documento importado deve ser segura antes da escolha de executá-lo. Evite introduzir atividade em segundo plano.
- **Dependências.** Explique a necessidade de cada dependência, confira a licença, atualize o lockfile correspondente e verifique o pacote resultante. Mantenha recursos gerados, estado local e credenciais fora do controle de versão.
- **Documentação.** Use inglês nos identificadores, commits e documentação principal. Atualize o guia correspondente em português brasileiro. Confira links relativos e execute os exemplos alterados.

## Envie uma alteração

Rode as [verificações de manutenção](maintenance.md) pertinentes. No [modelo de pull request](../../.github/PULL_REQUEST_TEMPLATE.md), descreva o problema, a implementação, os comandos executados, o ambiente e as limitações. Um exemplo curto antes e depois da alteração ajuda especialmente em correções numéricas. Use capturas sem informações privadas apenas quando esclarecerem a mudança.

Quem revisa deve conseguir reproduzir o resultado sem depender da sua máquina, preferências ou entradas privadas. Identifique as plataformas indisponíveis. Integrar uma contribuição não autoriza lançamento estável, publicação em registro ou assinatura da distribuição. O projeto usa a [licença Apache 2.0](../../LICENSE). Envie somente material que tenha permissão para contribuir.
