# Validação de privacidade

[English](privacy.md) · [Política pública](../../docs/pt-BR/privacy.md) · [Fonte e CI](release-readiness/source-identity.json)

| Área | Evidência e resultado |
| --- | --- |
| Cálculo e arquivos | [Revisão estática](security-audit/input-review.pt-BR.md) e [importações controladas](internationalization/imports.json). Só o arquivo selecionado é lido. A falha de decodificação interrompe a abertura e preserva as provas anteriores. O trabalho da sessão pode ser perdido ao sair. |
| Provedores | [Inventário](intelligence/provider-scope.json) e [testes identificados](integrated-audit/case-ids.json). As consultas usaram loopback numérico. Os casos negativos cobrem autorização de conteúdo, cancelamento, respostas inválidas, indisponibilidade e ausência de substituição automática. Sem inferência real. |
| Credenciais | [Regressão nativa](integrated-audit/historical-native.json) e [atualização isolada](updater/windows/physical-upgrade.json) usam material sintético. A atualização verifica persistência e remoção. A custódia de produção permanece separada. |
| Navegador | [Demonstração pública](updater/web-fix/public-demo.json), [Chrome](intelligence/chrome.json) e [Edge](intelligence/msedge.json) não mostraram origens externas inesperadas nos fluxos observados. Os recursos web são públicos e os registros normais de hospedagem ficam fora do controle do aplicativo. |
| Atualizações | [Destinos](updater/network-policy.json), [bloqueio e exportação](updater/web/lock-export.json) e [transporte agendado](updater/web/periodic.json). A inicialização lê estado local. A permissão online autoriza consultas. O retorno ao modo offline revoga a permissão. |

A auditoria não encontrou coleta analítica ou rastreamento do aplicativo no escopo testado. Não foram necessários microfone, tráfego em provedores de produção, documentos pessoais ou credenciais permanentes. Registros brutos, perfis, chaves e dados da aplicação ficam fora da evidência pública. Um rastreio de navegador não comprova o comportamento de todos os serviços do sistema ou dos provedores externos.

A [correção do worker web](updater/web-fix/README.pt-BR.md) respeita a troca para o modo offline durante uma atualização. O navegador continua controlando suas próprias buscas por atualizações. Cálculo e exportação continuam funcionando offline.
