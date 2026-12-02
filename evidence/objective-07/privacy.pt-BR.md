# Privacidade da distribuição

[English](privacy.md) · [Destinos do atualizador](update-contract.pt-BR.md)

O DARS calcula no dispositivo usando Rust. A demonstração solicita ao GitHub Pages os arquivos estáticos do aplicativo e carrega cada motor conforme o uso. O GitHub recebe os dados normais de conexão quando alguém acessa a página. A calculadora funciona sem conta, anúncios, telemetria, identificador persistente ou serviço matemático remoto. As [observações do navegador](web-pwa/) registram as origens acessadas nos cenários testados.

O atualizador consulta uma origem fixa de GitHub Releases apenas em pacotes elegíveis, com confiança configurada. A consulta solicita os metadados e o artefato compatível. Documentos importados e respostas da IA não escolhem URLs de atualização. O modo offline consulta a decisão local. Os pedidos não contêm expressões, histórico, documentos, credenciais ou identificadores personalizados. Lojas e gerenciadores de pacotes controlam os arquivos sob sua responsabilidade.

O CLI e o SDK executam os cálculos localmente. A aplicação que integra o SDK decide o destino dos resultados que recebe. Carregar uma página hospedada pode contatar o distribuidor dos arquivos. A IA conserva as permissões opcionais e o armazenamento das credenciais já aprovados.
