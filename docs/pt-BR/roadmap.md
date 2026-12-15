# Roteiro

[English](../../ROADMAP.md) · [Estado do projeto](project-state.md) · [Missão original](../../PROJECT_SPEC.md)

Os marcos descrevem o escopo planejado. A missão original reúne os requisitos detalhados. Cada objetivo tem seu próprio pacote de evidências e exige aprovação explícita do proprietário antes do início do próximo.

| Objetivo | Versão planejada | Escopo | Foco da aceitação |
| --- | --- | --- | --- |
| 01 · Fundação | 0.1.0 | Núcleo Rust, módulo Standard, desktop Windows, navegador, CLI inicial, design original, internacionalização, segurança e CI | Executar no Windows e no navegador. Verificar operação offline, aritmética exata, erros, paridade entre ambientes e reprodução. Registrar inicialização, tamanho, CPU, memória e latência. |
| 02 · Inteligência operacional | 0.2.0 | Ciclo de vida dos módulos, adaptação de recursos, centro de privacidade, diagnóstico e localização completa | Medir suspensão, cancelamento, recuperação e ganhos sob restrições reais e simuladas. Verificar sete idiomas, RTL, privacidade e comportamento anterior. |
| 03 · Matemática universal | 0.3.0 | Scientific, Álgebra, Cálculo, Álgebra Linear, Geometria, Matemática Discreta, Programador, Conversor, Data e Hora e Calculation Proof | Validar cada módulo com referências independentes, propriedades, extremos e verificações de plataforma e ciclo de vida. |
| 04 · Finanças e negócios | 0.4.0 | Finanças, investimento, empréstimos, tributos, negócios e comparação de cenários | Verificar decimais e arredondamento, fórmulas documentadas, casos financeiros independentes, exportação auditável e privacidade. |
| 05 · Ciência, engenharia e dados | 0.5.0 | Estatística, probabilidade, simulação, otimização, física e engenharia, gráficos e dados | Comparar com referências científicas. Medir responsividade e recursos. Verificar cancelamento, sementes, entradas grandes e regressões. |
| 06 · Produtividade, automação e IA | 0.6.0 | Caderno, fórmulas, automação declarativa, IA opcional e reconhecimento de voz e imagem | Verificar operação local, esquemas, permissões, automações reproduzíveis, cancelamento, compatibilidade de arquivos e matemática validada. |
| 07 · Distribuição e atualizações | 0.9.1 | Pacotes por plataforma, atualizações obrigatórias assinadas, CLI e SDK e demonstração web pública | Verificar instaladores, atualizações assinadas, recuperação de interrupções, rejeição de adulteração e compatibilidade declarada. |
| 08 · Auditoria global e lançamento | 1.0.0 | Auditoria dos 25 módulos, otimização, documentação open source completa e preparação da distribuição final | Verificar metas medidas e as plataformas declaradas, resolver os bloqueios de lançamento e obter aprovação explícita antes da release estável. |

Consulte o [estado do projeto](project-state.md) para saber qual é o objetivo vigente. Relatórios e decisões de aprovação permanecem junto às evidências de cada objetivo.

Os Objetivos 01 e 02 foram aprovados nas versões 0.1.1 e 0.2.2. A primeira auditoria independente do Objetivo 03 solicitou corrigir as transições de idioma. O proprietário aprovou a revisão 0.3.1 com 95/100 após a avaliação independente final e autorizou o Objetivo 04 com branch próprio de revisão. [Aprovação do Objetivo 03](../../evidence/objective-03/approval.json) [Aprovação do Objetivo 01](../../evidence/objective-01/approval.json) · [Aprovação do Objetivo 02](../../evidence/objective-02/approval.json) · [Revisão do Objetivo 03](../../evidence/objective-03/revision-01/REPORT.pt-BR.md)

A candidata 0.4.0 de Finanças e Negócios passou nas verificações da entrega. A avaliação independente deu 91/100 e solicitou a correção do Comparador de Cenários antes da aprovação. A auditoria independente da revisão 0.4.1 resultou na aprovação pelo proprietário. [Evidências originais](../../evidence/objective-04/REPORT.pt-BR.md) · [Revisão](../../evidence/objective-04/revision-01/REPORT.pt-BR.md)

## Acompanhamento de memória no Windows

Cada objetivo autorizado de 03 a 08 inclui uma verificação comparável de memória no Windows. A meta de menos de 100 MB de RAM incremental no modo básico desktop visível permanece aberta após as medições pareadas da 0.4.1. A auditoria anterior à versão 1.0 investigará o aumento do commit privado observado durante a repetição de ciclos e documentará sua situação antes da release estável. [Medições da 0.4.1](../../evidence/objective-04/revision-01/benchmarks.json) · [Protocolo de investigação](../../evidence/objective-02/revision-02/memory-debt.pt-BR.md)

O proprietário aprovou o Objetivo 04 com 95/100 e autorizou o branch de revisão de ciência, engenharia e dados da versão 0.5.0. [0.4.1](../../evidence/objective-04/approval.json)

A versão 0.5.0 chegou a READY_FOR_REVIEW no branch de Ciência, Engenharia e Dados. Os Objetivos 01 a 04 estão aprovados com 95/100. O Objetivo 06 permanece NOT_STARTED até nova autorização. [Auditoria da 0.5.0](../../evidence/objective-05/REPORT.pt-BR.md) · [Dívida de memória atualizada](../../evidence/objective-02/revision-02/memory-debt.pt-BR.md)

A revisão corretiva 0.5.1 do Laboratório de Dados passou pelos critérios do Objetivo 05 e está READY_FOR_REVIEW. O próximo marco depende da decisão do proprietário. [Relatório da revisão](../../evidence/objective-05/revision-01/REPORT.pt-BR.md)

O proprietário aprovou formalmente o Objetivo 05 com 95/100 e autorizou o Objetivo 06 em 26/11/2026. [0.5.1](../../evidence/objective-05/approval.json)

## Revisão do Objetivo 06

Os 25 módulos e o gateway opcional passaram pela verificação técnica do código auditado. A entrada em READY_FOR_REVIEW exige quatro jobs aprovados no commit de evidências. A decisão do proprietário sobre o Objetivo 06 está pendente. [0.6.0](../../evidence/objective-06/REPORT.pt-BR.md)

A auditoria independente da 0.6.0 atribuiu 88/100 e solicitou correção da semântica de valores entre motores e verificação das condições de inferência local. A aprovação do Objetivo 06 está pendente.

A revisão 0.6.1 reproduziu e corrigiu a perda de moeda e de precisão nos cálculos encadeados. A regressão inclui os 261 casos de navegador da 0.6.0 e o executável de revisão em Windows físico. A inferência com modelo treinado aguarda um provedor local disponível e autorizado. O estado READY_FOR_REVIEW passa a valer após quatro jobs aprovados no commit desta entrega. A aprovação do Objetivo 06 cabe ao proprietário. [Relatório da 0.6.1](../../evidence/objective-06/revision-01/REPORT.pt-BR.md)

A auditoria independente atribuiu 92/100 à 0.6.1. A aprovação do Objetivo 06 aguarda a revisão dimensional 0.6.2. A inferência com modelo treinado continua em BLOCKED_EXTERNAL_DEPENDENCY. Antes da 1.0.0, validar uma inferência com um modelo local disponível e autorizado e vincular a proposta revisada a uma Calculation Proof do Rust.

A 0.6.2 corrigiu as unidades compostas. A entrada em READY_FOR_REVIEW exige quatro jobs aprovados no commit desta entrega. A decisão do proprietário continua pendente. [Revisão dimensional](../../evidence/objective-06/revision-02/REPORT.pt-BR.md)

Em 02/12/2026, o proprietário aprovou a 0.6.2 com **95/100** após a auditoria independente e autorizou o Objetivo 07 na versão candidata 0.9.0. A aprovação abrange a correção dimensional e preserva as pendências de pré-lançamento. [0.6.2](../../evidence/objective-06/approval.json)

## Revisão da distribuição 0.9.0

A versão candidata tem estado **READY_FOR_REVIEW**. O registro de aceitação identifica os critérios demonstrados, os limites de assinatura e hardware e o commit auditado. Objetivos 01 a 06 aprovados com 95/100. O Objetivo 08 permanece em NOT_STARTED. [0.9.0](../../evidence/objective-07/REPORT.pt-BR.md) · [CI](../../evidence/objective-07/integrated-audit/source-ci.json)

## Revisão corretiva 0.9.1

A candidata 0.9.1 descobre atualizações obrigatórias assinadas nas sessões com acesso online autorizado e preserva o trabalho offline. A main aprovada em 0.6.2 recebeu a correção da serde_json pelo PR #1 e a substituição dos pacotes retirados da família Serde pelo PR #2. Em 14/12/2026 o proprietário aprovou a 0.9.1 com 95/100 e autorizou a auditoria global. [Aprovação](../../evidence/objective-07/approval.json) [Estado atual](project-state.md) · [Revisão corretiva](../../evidence/objective-07/revision-01/REPORT.pt-BR.md)

## Revisão global · 1.0.0 · BLOCKED_EXTERNAL_DEPENDENCY

A 1.0.0 permanece em revisão na branch de auditoria. A fonte dos pacotes é `11c8cfc`. A `main` mantém a 0.9.1 aprovada em `806ad3a`. A falta de inferência treinada autorizada e de custódia e assinaturas oficiais impede o lançamento. Os Objetivos 01 a 07 continuam `APPROVED` com 95/100 cada. Sem nota ou aprovação do Objetivo 08. [Auditoria](../../evidence/objective-08/REPORT.pt-BR.md) · [Bloqueios](../../evidence/objective-08/release-blockers.json)
