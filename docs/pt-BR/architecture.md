# Arquitetura do DARS

[English](../en/architecture.md)

O monorepo compartilha cada avaliador Rust entre a interface web, a janela desktop nativa e a CLI. A interface controla edição e apresentação. O Rust controla análise sintática, domínios, resultados matemáticos e erros.

```mermaid
flowchart LR
    Desktop["Desktop Tauri"] --> Frontend["React / TypeScript"]
    Browser["Navegador"] --> Frontend
    SDK["SDK para navegador"] --> Session["Sessão de cálculo"]
    Frontend --> Session
    Session --> Wasm
    Session --> ToolWasm
    Frontend --> Wasm["Worker da Standard / dars-wasm"]
    Frontend --> ToolWasm["Worker da ferramenta ativa / dars-tool-wasm"]
    Wasm --> Core["dars-core"]
    ToolWasm --> Tools["dars-universal"]
    Cli["CLI dars"] --> Core
    Cli --> Tools
```

## Componentes

| Caminho | Responsabilidade |
| --- | --- |
| `crates/dars-core` | Parser com limites, avaliação estruturada, representações numéricas exatas e aproximadas e erros estáveis |
| `crates/dars-wasm` | Exportação WebAssembly do avaliador em Rust |
| `crates/dars-universal` | Avaliadores avançados com limites e estrutura compartilhada dos registros de cálculo |
| `crates/dars-tool-wasm` | Compilação WebAssembly separada para cada ferramenta avançada |
| `crates/dars-cli` | Cálculo nativo, entrada de arquivos, consulta de operações e reprodução explícita de provas |
| `apps/web` | Catálogo e controles de 25 módulos, edição, estado temporário, localização e apresentação de resultados |
| `apps/desktop` | Hospedeiro Tauri com recursos incorporados, integração nativa e serviços de atualização |
| `tests/` e `benchmarks/` | Verificações com referências independentes e medições reproduzíveis |

## Interface de avaliação

A CLI e a exportação básica Wasm `evaluate_json` recebem uma expressão como texto canônico e retornam um de dois objetos JSON.

```json
{"ok":true,"exact":"3/10","approximate":"0.3"}
```

```json
{"ok":false,"code":"division_by_zero"}
```

O resultado exato usa uma fração irredutível ou um inteiro em formato textual. Resultados apenas aproximados têm o campo `exact` nulo. Campos numéricos usam texto, de modo que o cálculo jamais depende da conversão para ponto flutuante do JavaScript. A apresentação localizada fica com a interface. Códigos de erro estáveis permitem que cada ambiente descreva a mesma falha matemática em seu idioma.

O worker do Standard usa `evaluate_value_json(expression, bindings_json)` e `combine_values_json(left, right, subtract)`. Respostas bem-sucedidas incluem também `value`, um texto opaco produzido pelo Rust que representa um racional irredutível ou um intervalo certificado com extremos racionais. A interface devolve esse texto sem alterações nas operações de memória e nas referências da sessão. Isso preserva o valor numérico original quando o decimal exibido é arredondado e mantém a interpretação de `%` no avaliador de expressões. Um valor vazio à esquerda em `combine_values_json` representa zero. As duas exportações usam a mesma resposta de erro estável.

Para uma expressão com referências `@n`, a interface envia somente os valores usados nela. O objeto de referências tem até 256 entradas, com chaves em formato canônico de inteiro positivo de 32 bits sem sinal. Cada valor armazenado tem até 10.000 bytes. O JSON de referências tem até 2.565.122 bytes. A operação explícita `standard-record` aceita referências fornecidas pelo registro. A CLI de um argumento avalia a expressão sem estado de sessão. [Contrato dos registros de cálculo](../../evidence/objective-03/calculation-proof/contract.pt-BR.md)

## Ciclo de vida do worker

Os limites abaixo descrevem o supervisor do módulo Padrão. O perfil em uso pode reduzir a capacidade da fila. As tarefas avançadas usam o agendador descrito em [Operação](operations.md).

Após a sinalização de que o worker está pronto, o adaptador envia uma solicitação por vez, com até oito solicitações ativas e em fila no total. O worker tem 15 segundos para iniciar e cada solicitação já enviada tem cinco segundos para terminar. Cancelar uma solicitação em espera a remove da fila. Cancelar uma solicitação ativa encerra seu worker e inicia um substituto. Respostas de um worker substituído não afetam as operações atuais.

Falhas de inicialização ou do worker, respostas malformadas e estouros de prazo acionam a recuperação. O adaptador pode fazer duas novas tentativas automáticas consecutivas, cada uma após 250 ms. Uma resposta válida a uma solicitação zera esse contador. Se as tentativas se esgotarem, o núcleo aparece como indisponível e recarregar permite iniciar o worker novamente. O Standard verifica se uma operação pendente ainda pertence à expressão atual antes de atualizar o resultado ou a memória. Também verifica se o histórico foi limpo após o envio antes de adicionar um item.

Os avaliadores ficam isolados de operações de entrada e saída e do ambiente hospedeiro. Cada ferramenta recebe uma interface de avaliação restrita e controla seu estado temporário. Cada ferramenta avançada carrega seu próprio WASM e encerra o worker dedicado ao concluir ou cancelar um cálculo. A ferramenta selecionada pode preservar seu rascunho durante a suspensão, dentro dos limites de memória da sessão. [Verificação das ferramentas](../../evidence/objective-03/PLAN.pt-BR.md)

Veja a gramática das expressões, o arredondamento e os limites de recursos na [semântica dos cálculos Standard](standard.md). A decisão de arquitetura está no [ADR 001](../adr/0001-shared-calculation-core.md).

O Objetivo 02 documenta os escopos de ativação, o encerramento do worker e as fronteiras de dados. [Contrato operacional](operations.md)

Os sete módulos científicos usam entradas públicas isoladas por worker, um canal de bytes limitado no Laboratório de Dados e lotes determinísticos na simulação. [Decisão de arquitetura científica](../adr/0002-scientific-computation.pt-BR.md)

## Da entrada ao registro de cálculo

O [catálogo de operações](../../apps/web/src/capability-catalog.ts) liga 191 operações a 22 motores. O módulo Padrão usa um crate Rust. Os outros 21 motores usam compilações de `dars-universal` com recursos selecionados. Os três ambientes de produtividade combinam operações existentes. O [SDK do navegador](../../sdk/javascript/index.ts) expõe uma sessão independente de cálculo. O aplicativo hospedeiro conserva o controle das próprias atualizações.

```mermaid
sequenceDiagram
    participant UI as Módulo ou SDK
    participant Session as Sessão de cálculo
    participant Worker as Worker local
    participant Rust as Rust via WASM
    UI->>Session: Pedido com esquema, entradas e opções
    Session->>Session: Validação de operação e orçamento
    Session->>Worker: Envio do pedido aceito
    Worker->>Rust: Análise e cálculo
    alt Conclusão
        Rust-->>Worker: Prova ou erro estável
        Worker-->>Session: Resposta estruturada
        Session-->>UI: Resultado validado
    else Cancelamento ou prazo excedido
        Session->>Worker: Encerramento e invalidação da tarefa
        Session-->>UI: Estado de cancelamento ou prazo
    end
```

O registro de cálculo descreve o resultado matemático. O [formato de reprodução do CLI](cli-sdk.md) inclui a entrada necessária ao recálculo explícito. O Laboratório de dados mantém os bytes da fonte separados da receita. A reprodução verificada exige o mesmo hash de origem e as mesmas configurações.

## Composição e limites de dados

```mermaid
flowchart TD
    N["Caderno Matemático"] --> G["Ordem de dependências e células alteradas"]
    F["Estúdio de Fórmulas"] --> V["Definições versionadas e verificação de unidades"]
    A["Estúdio de Automação"] --> P["Passos limitados e referências tipadas"]
    G --> C["Operações locais registradas"]
    V --> C
    P --> C
    D["Arquivo escolhido"] --> L["Worker do Laboratório de dados"]
    L --> R["Prova e valores tipados"]
    C --> R
    R --> H["Estado da sessão"]
    H --> E["Exportação local explícita"]
```

Após uma edição, o caderno invalida as células dependentes. O registro de uma fórmula confere as dependências e respectivas versões. A automação preserva unidades e incerteza ao longo dos passos declarados. [Decisão sobre produtividade](../adr/0003-productivity.pt-BR.md) · [Convenções matemáticas](mathematics.md)

O hospedeiro Tauri controla recursos nativos, uso de credenciais, tráfego opcional com provedores e consultas de atualizações assinadas. Os crates de cálculo não abrem conexões com provedores. As propostas da Inteligência exigem cálculo local separado. A explicação permanece distinta do resultado. O [guia de distribuição](distribution.md) descreve o canal de atualização e as premissas das plataformas. A [manutenção](maintenance.md) reúne as verificações de dependências e regressões.
