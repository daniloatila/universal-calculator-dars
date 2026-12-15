# Quando o DARS consulta atualizações

[English](update-scheduling.md) · [Intervalos no código](../../../apps/web/src/update-schedule.ts) · [Transporte nativo](../../../apps/desktop/src/updater/transport.rs)

A instalação nativa abre em modo offline e lê imediatamente o registro local de atualização assinada. Desmarcar **Modo offline** em Operações autoriza a sessão a consultar o canal configurado. Uma instalação NSIS compatível com raiz provisionada começa a consulta automaticamente. Uma nova sessão pede novo consentimento. A cópia portátil, os pacotes gerenciados externamente e os canais ainda sem raiz informam sua condição local.

| Evento | Comportamento esperado |
| --- | --- |
| Primeira autorização online | Inicia uma consulta assíncrona quando o transporte está disponível. |
| Uso contínuo online | Consulta a cada quatro horas após sucesso, cerca de seis consultas programadas em um dia de uso contínuo. |
| Retomada da janela | Lê o bloqueio local imediatamente. Após 15 minutos desde a última tentativa pode consultar online. |
| Reconexão autorizada | Respeita a agenda e o intervalo mínimo de 60 segundos para evitar consultas repetidas em conexões instáveis. |
| Falha temporária | Repete após 1, 2, 4, 8, 16 e 32 minutos. O intervalo máximo é 60 minutos. O transporte limita a conexão a 8 segundos, a leitura a 15 e a requisição completa a 120. |
| Consulta manual concorrente | Compartilha a consulta ativa. A instalação depende de uma ação explícita. |
| Retorno ao modo offline | Revoga a permissão local, sinaliza o cancelamento e aguarda o encerramento da transferência antes de confirmar a transição. |
| Outra instância confirma atualização obrigatória | Relê o registro ao recuperar o foco e a cada 20 segundos enquanto a aplicação puder executar. Essas leituras são locais. |

O Rust verifica delegação, manifesto, plataforma, tamanho e SHA-256 antes de gravar a exigência de atualização. A interface preserva cálculos já admitidos e a exportação do resultado. Uma cópia válida e verificada do instalador pode ser usada offline enquanto os metadados assinados estiverem válidos. A candidata distribuída mantém as raízes oficiais vazias. O ensaio usa chaves efêmeras próprias e um canal controlado. [Provisionamento das raízes](../security.pt-BR.md)

Uma consulta bem-sucedida pode manter um aviso de instalação. Uma falha de rede pode coexistir com um bloqueio autenticado. O DARS trata esses casos de forma independente, mede o tempo decorrido entre consultas e usa o relógio civil para validar as datas de expiração assinadas. Veja [os cenários](web/scheduler.json) e o [ensaio com HTTP 503](web/periodic.json).
