# Decisão sobre a memória do modo básico

[English](decision.md) · [Ensaio](README.pt-BR.md) · [Contabilidade física](../performance/README.pt-BR.md) · [Critério original](../../objective-02/revision-02/memory-debt.pt-BR.md)

**A meta permanece aberta.** As três aberturas visíveis do módulo Padrão na candidata 1.0.0 não demonstraram um caminho reproduzível abaixo de 100.000.000 bytes incrementais nesta configuração do Windows. Tanto a faixa de atribuição das páginas compartilhadas quanto a variação da máquina entre controles ficaram acima do limite. Nenhuma delas isola o custo incremental exato. O resultado não estabelece um piso universal para o WebView2.

A [série curta da 0.9.1](../../objective-07/revision-01/benchmarks.json) registrou 183.492.608 bytes privados residentes e variação de +231.768.064 bytes na máquina. Em uma [passagem curta na configuração atual](../integrated-audit/windows/physical-benchmark.json), as versões 0.9.1 e 1.0.0 registraram 185.065.472 e 184.348.672 bytes privados residentes. As variações respectivas da máquina foram +84.271.104 e +278.704.128 bytes. A diferença entre as leituras do sistema com valores privados residentes semelhantes mostra por que o menor número não comprova o cumprimento da meta. As [aberturas individuais mais longas](../performance/single.json) usam janelas distintas. Não se infere ganho percentual entre essas séries.

## Alternativas consideradas

| Escolha | Evidência e decisão |
| --- | --- |
| Carregar apenas o módulo selecionado e encerrar workers ociosos | Manter. A [política adaptativa](../../../apps/web/src/adaptive.ts) permite um trabalho pendente e nenhuma entrada de cache no perfil ultraleve. No perfil equilibrado, o Padrão já encerrou o worker no primeiro minuto. Encurtar a espera não elimina o consumo observado depois da saída. |
| Reduzir o uso de memória ao minimizar | Manter a [solicitação nativa e a leitura de confirmação](../../../apps/desktop/src/main.rs) quando disponíveis. A janela retoma o nível normal ao voltar a ficar visível. Uma medição minimizada não serve para qualificar a sessão visível. |
| Reutilizar o histórico do Padrão e preservar a prova | Manter. A [comparação de renderização](../performance/standard-render.json) indica menor custo de scripts com o histórico cheio. A capacidade linear e o comprimento da prova permaneceram estáveis. Não há economia de RAM demonstrada que justifique descartar uma prova ou aproximar seus valores. |
| Forçar a retirada de páginas da memória, a coleta de lixo ou a reinicialização da WebView | Rejeitar como solução de produção. Uma leitura forçada pode transferir o custo das faltas de página para a interação seguinte. Destruir a janela pode comprometer trabalho ainda não salvo. A [coleta controlada](renderer.pt-BR.md) serve apenas ao diagnóstico em sessões separadas. |
| Desativar a aceleração ou trocar o motor web | Preservar a configuração. A mediana do processo de GPU nas aberturas individuais foi de 61.599.744 bytes privados residentes. Esse valor não mede memória dedicada de vídeo nem representa economia garantida. Desativar a aceleração pode deslocar trabalho para outro processo. |
| Usar um cliente mais simples | A [CLI existente](../../../docs/pt-BR/cli-sdk.md) já atende cálculos sem interface visual. Ela não satisfaz a meta do desktop. Uma segunda interface nativa exigiria comprovação própria de equivalência, acessibilidade e uso offline antes de qualquer decisão. |

Na próxima comparação, priorizar observação apenas por contadores nativos em carga equivalente, manter as verificações de workers, provas e renderização e rastrear alocações retidas por função dos processos com dados sintéticos. Separar a instrumentação diagnóstica dos ensaios de qualificação. Exigir redução repetida diante de um controle equivalente antes de alterar o produto. Preservar os critérios originais, os resultados interrompidos e a meta de 100 MB.
