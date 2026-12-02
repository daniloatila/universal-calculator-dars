# DARS 0.6.2 · Revisão dimensional do Objetivo 06

[English](REPORT.md) · [Critérios de aceitação](acceptance.json) · [Matriz de testes](tests.json)

O Automation Studio passou a conferir a dimensão do destino antes de enviar a operação ao Rust. A auditoria independente avaliou a 0.6.1 em **92/100** e condicionou a aprovação a essa correção. A 0.6.2 aguarda nova auditoria. A condição para READY_FOR_REVIEW é o sucesso dos quatro jobs no código e no commit desta entrega. [Código 0.6.2](https://github.com/daniloatila/universal-calculator-dars/commit/afe82a16e5b1a9ff9c757588a2bee15d6a0bba40) · [CI do código](https://github.com/daniloatila/universal-calculator-dars/actions/runs/46920654580)

| Operação | O que a 0.6.1 aceitou | Resultado da 0.6.2 |
| --- | --- | --- |
| (5 m/s)² | 25 m/s². Recusou m²/s². | 25 m²/s². Recusou m/s². |
| 6 m ÷ (2 m/s) | 3 s⁻¹. Recusou s. | 3 s. Recusou s⁻¹. |

As quatro entradas foram executadas no editor das duas distribuições de produção. As provas registram o valor canônico, a unidade e o resultado do Standard. A guarda dimensional recusou os dois destinos errados antes de acionar um worker. Quando o código compunha unidades como texto, o expoente em `m/s^2` atingia só o denominador, e `m/m/s` representava duas divisões sucessivas. Agora cada operando é analisado separadamente. [Provas da 0.6.1](dimensions-before.json) · [Provas da 0.6.2](dimensions-after.json) · [Contrato e limites](dimensional-contract.pt-BR.md)

A prova v2 conserva a saída histórica ao abrir. A ação de preparar uma cópia permite recalcular pelas regras atuais e gerar a prova v3. Uma receita v2 sem prova mostra um aviso sobre as regras dimensionais antes da execução. O ensaio também verificou o transporte da unidade por fórmula, referência, ramificação e iteração. [Compatibilidade](compatibility.pt-BR.md) · [Reprodução](reproduction.pt-BR.md)

Uma verificação adicional encontrou perda do rótulo dimensional após reordenar os fatores. Na fonte final, o resultado de `1 m*s + 2 s*m` pode ser somado novamente e comparado como `3 s*m`. A velocidade do Conversor conserva o domínio ao ser combinada com um literal de mesma unidade. O Formula Studio reproduziu uma prova real da 0.6.1 de `5/2 USD/s` mediante comando explícito. O transporte protege essa taxa de operações genéricas que poderiam perder seu significado monetário. Uma prova antiga de `20 degC^1` conserva o resultado para leitura histórica. [Provas encadeadas](chained-after.json) · [Histórico das fórmulas](formula-history.json) · [Casos do Rust](dimensional-cases.json)

## Regressão e desempenho

Passaram 272 testes no Chrome instalado, incluindo os 267 herdados, 272 no Chromium hospedado e 122 no Node, incluindo os 100 herdados. O executável x64 passou nas 17 verificações históricas do Windows e reproduziu os casos dimensionais. A matriz cobriu 25 módulos em sete idiomas e 42 transições adicionais no painel de IA. A cobertura de linhas dos motores científicos foi de 96,0% (6823/7107). [Regressão completa](regression.pt-BR.md) · [Windows](windows-regression.json)

As duas exportações afetadas passaram no Edge físico. O observador atribuiu os recursos internos à janela de downloads do Edge. A tentativa HTTPS externa do controle foi interceptada e registrada. As exportações do DARS registraram zero requisições externas nesse ensaio. [Observações do Edge](edge-exports.json)

Medianas de 11 medições por caso e por versão no mesmo Chrome instalado. [Amostras](benchmarks.json)

| Operação (interface) | 0.6.1 | 0.6.2 |
| --- | ---: | ---: |
| Fórmula de área | 12,2 ms | 11,8 ms |
| Fórmula de velocidade | 11,7 ms | 12,2 ms |
| Automação de três etapas | 36,0 ms | 38,8 ms |

A inferência com modelo treinado permanece em **BLOCKED_EXTERNAL_DEPENDENCY**, com validação formal pendente antes da 1.0.0. A IA continua desativada por padrão. As cinco rotas diretas conservam os contratos da 0.6.1. Permanecem abertas a meta de menos de 100 MB de RAM física incremental, a retenção prolongada e o crescimento das provas e dos intermediários. Os Objetivos 01 a 05 permanecem aprovados. Os Objetivos 07 e 08 aguardam autorização. [Pendência de pré-lançamento](../../../docs/pt-BR/roadmap.md) · [Diagnóstico aceito](../revision-01/intelligence-real-model.json)
