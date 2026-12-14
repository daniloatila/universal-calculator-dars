# Compatibilidade e migração

[English](compatibility.md) · [Resultados por plataforma](platform-matrix.json) · [Instalação](../../../docs/pt-BR/distribution.md)

A correção conserva o registro do updater, o envelope assinado, o descritor de plataforma, os documentos e as chaves de preferência. Na abertura da sessão, o Rust verifica os recibos assinados já gravados. A permissão IPC para acesso online fica em memória. O registro anterior dispensa conversão ou acesso à rede.

O instalador NSIS do Windows usa a política nativa do DARS. MSI, cópias portáteis, pacotes Linux, aplicativos Apple e pacotes móveis mantêm seus canais de instalação. A PWA usa o cache do service worker na própria origem. Aplicações que integram o SDK controlam suas atualizações. Os pacotes para desenvolvimento passam a 0.9.1 e conservam a importação de registros históricos de cálculo.

O ensaio Windows usa a identidade isolada `DARS Upgrade Review`. Confere o instalador anterior 0.9.0 e o pacote 0.9.1, lê a versão do executável instalado e exercita remoção e reinstalação. No runner hospedado, o workflow usa a fonte histórica em um checkout separado para compilar o instalador anterior. O ensaio de credenciais usa uma entrada descartável. A candidata mantém sete idiomas, cinco perfis adaptativos e o tema escuro azul-marinho por padrão.

A matriz identifica arquitetura, pacote e ambiente por alvo. Medições em Windows físico, runners hospedados, emulador Android, simuladores Apple e compilação para dispositivos móveis têm alcances distintos. Custódia de raízes oficiais, assinaturas de plataforma, notarização Apple e ensaios em dispositivos móveis físicos continuam como dependências externas para as respectivas declarações de distribuição.
