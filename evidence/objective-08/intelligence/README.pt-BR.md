# Inteligência, OCR e voz

[English](README.md) · [Inventário Windows e testes](provider-scope.json) · [Contrato](../../../apps/web/src/intelligence-contract.ts)

**Experimental e desativada por padrão.** A inferência treinada está bloqueada. Nenhum provedor local com modelo elegível estava disponível para execução autorizada. O inventário do Windows não encontrou processos dos provedores. As consultas de inventário de Ollama e LM Studio nos endereços de loopback IPv4 e IPv6 receberam conexão recusada. Não houve envio de prompt ou chave nem substituição por serviço externo. O resultado não identifica causa na política de rede e não exclui servidores em outras portas. Nenhum modelo foi instalado ou iniciado.

Permanecem cinco rotas diretas de cálculo. O esquema 1 aceita expressão ou juros compostos com período e moeda. O esquema 2 aceita conversão de comprimento entre mm, cm, m, km, in e ft, estatística descritiva com indicação explícita de população ou lei de Ohm em V/mV e ohm/kohm. Pergunta, explicação ou rascunho não concedem execução. Operações, campos extras e texto sem confiança prévia passam por validação. Os testes nativos e de navegador usam respostas sintéticas, entradas inválidas, injeção de instruções, cancelamento e indisponibilidade. Eles não medem qualidade de modelo.

## Observações locais

Os testes de [Chrome](chrome.json) e [Edge](msedge.json) usaram três PNGs gerados. A aritmética aceita passou por revisão antes do resultado 42 no Rust. O caso negativo foi preservado. A voz local em português emitiu eventos de início e fim, sem chamadas remotas. Não havia serviço pronto de ditado nesses testes. Entrada por microfone, avaliação auditiva humana e precisão ampla do OCR continuam sem comprovação. Eventos de reprodução não comprovam som audível.

## Plano de aceitação

Manter o recurso fora do suporte oficial. Para remover o bloqueio, usar um provedor treinado autorizado separadamente e identificar modelo e versão. Registrar uma pergunta sintética em linguagem natural, proposta estruturada sem dados pessoais, decisão de validação, confirmação explícita, resultado Rust conferido de forma independente, prova e explicação separada. Testar recusa, cancelamento, instrução injetada e unidade inválida pelo mesmo caminho. Se o provedor falhar, parar a solicitação e manter os 25 módulos utilizáveis offline. Não trocar de provedor ou baixar um modelo automaticamente.
