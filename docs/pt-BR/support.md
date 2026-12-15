# Como obter ajuda com o DARS

[English](../../SUPPORT.md) · [Manual do usuário](user-guide.md) · [Instalação](distribution.md) · [API](cli-sdk.md)

## Comece pelo sintoma

| Sintoma | Primeira verificação |
| --- | --- |
| Um decimal ou uma função falha na leitura | Confira o idioma e digite números sem separar milhares. Em português brasileiro, use `root(-32;5)`. A forma canônica no CLI é `root(-32,5)`. |
| Dois resultados parecem diferentes | Compare a exibição exata, valores de origem, unidades, arredondamento e domínio. Consulte as [convenções matemáticas](mathematics.md). |
| Um módulo avançado não abre offline | Confira **Operação** e o diagnóstico local. No navegador, o motor e o idioma precisam estar em cache. A versão empacotada inclui recursos locais. |
| Uma importação falha | Preserve o original. Experimente um arquivo fictício pequeno no mesmo formato e confira codificação, delimitador, esquema e orçamento de memória. |
| A reprodução falha | Preserve o primeiro registro. Confira a versão exata do motor e o formato do registro. O Laboratório de dados também exige os bytes originais. |
| O trabalho demora ou é cancelado | Confira o perfil e a carga. Experimente menos linhas, pontos ou amostras em uma cópia. Isso altera a carga e pode mudar o resultado. |
| A plataforma bloqueia a instalação | Registre o nome do pacote, a versão e o texto do aviso. Consulte as [notas de distribuição](distribution.md). Mantenha as proteções da plataforma ativas. |

## Solicite ajuda

Para defeitos reproduzíveis sem conteúdo sensível, procure relatos existentes e use o [modelo de defeito](../../.github/ISSUE_TEMPLATE/bug_report.md) na área de Issues do repositório, quando disponível. Para uma capacidade ausente, descreva o uso na [solicitação de recurso](../../.github/ISSUE_TEMPLATE/feature_request.md). Para compilar ou modificar o código, consulte o [guia de contribuição](contributing.md).

Informe versão ou commit, plataforma, módulo, idioma, um exemplo fictício curto, resultado esperado e resultado observado ou código de erro. Para divergências numéricas, forneça uma referência independente e explique a precisão necessária. Reproduza o problema com dados artificiais antes de compartilhar captura ou prova. Um registro exportado pode conter a entrada original completa.

Em caso de suspeita de problema de segurança ou exposição de dados privados, consulte a [orientação de segurança](../../SECURITY.md). Mantenha detalhes sensíveis fora de relatos públicos, comentários e capturas. Nunca inclua credenciais, dados financeiros pessoais, arquivos privados ou registros brutos do sistema.

## Escopo do suporte

A revisão atual trata da candidata 1.0.0. Confira a compilação exata e as evidências da plataforma usada. Disponibilidade do código, instalação testada e lançamento assinado podem variar. Registros históricos podem permitir apenas consulta. O projeto não garante prazo de resposta, período de suporte prolongado nem aconselhamento financeiro, tributário ou de engenharia individualizado.
