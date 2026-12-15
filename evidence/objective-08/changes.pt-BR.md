# Alterações e comparação entre versões

[English](changes.md) · [Achados completos](findings.json) · [Regressões](regression.pt-BR.md)

| Referência revisada | Capacidade preservada | Mudança ou nova verificação |
| --- | --- | --- |
| [0.1.1](../objective-01/approval.json) | Aritmética padrão e provas | Reexecução das posições históricas, limites decimais e novas verificações de limites exatos. |
| [0.2.2](../objective-02/approval.json) | Controle adaptativo, preferências e sete idiomas | Protocolo prolongado de memória, contabilidade por processo, transições de idioma e telas estreitas. |
| [0.3.1](../objective-03/approval.json) | Ferramentas científicas e simbólicas, representações e datas | Referências independentes, entradas adversariais, propriedades, reprodução e comparações CLI/WASM. |
| [0.4.1](../objective-04/approval.json) | Finanças, períodos, empréstimos, tributos e cenários | Projeções, controles de datas e arredondamento e [fontes de 2026](mathematical-audit/brazil.pt-BR.md). |
| [0.5.1](../objective-05/approval.json) | Simulação, probabilidade, otimização, física e dados | Correções de limites decimais, identidades de eventos, agregação histórica, caudas lognormais e entrada de otimização. |
| [0.6.2](../objective-06/approval.json) | Cadernos, fórmulas, automação e Inteligência opcional | Rejeição de texto corrompido, preservação de provas e migração após erros, testes dimensionais e de provedores. |
| [0.9.1](../objective-07/approval.json) | Pacotes de revisão, SDKs e atualizações assinadas | Retentativa após falha de transporte durante bloqueio e relógio monotônico. Ensaios de atualização, proteção contra retrocesso, interrupção e migração de cache PWA com mesma versão. |
| 1.0.0 em revisão | Implementação Rust comum e prioridade local | Sete catálogos, rótulos de provas, contraste em azul-marinho, teclado, reaproveitamento do histórico, capturas reais e demonstração pública. |

O [ensaio do histórico](performance/standard-render.json) altera só a renderização de 32 linhas já preenchidas. A [comparação de desempenho](benchmarks.json) separa a observação curta em ordem fixa dos ensaios alternados no desktop. As versões anteriores da demonstração permanecem identificadas pelo commit. A [verificação pública mais recente](updater/web-fix/public-publish.json) descreve os bytes entregues.

A [revisão web](updater/web-fix/README.pt-BR.md) corrige avisos na primeira instalação e preserva a escolha posterior do modo offline na ativação. As sessões do Windows e os testes dos instaladores usam a fonte identificada dos pacotes.
