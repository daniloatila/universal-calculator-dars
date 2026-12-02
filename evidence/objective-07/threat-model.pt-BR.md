# Modelo de ameaças da distribuição

[English](threat-model.md) · [Contrato nativo](update-contract.pt-BR.md)

**Ativos e confiança.** O código instalado determina quais atualizações podem restringir cálculos. O dispositivo controla sistema operacional, relógio, diretório privado por usuário e raízes embutidas. A raiz e a chave de publicação têm funções distintas. A CDN, os manifestos recebidos, pacotes em trânsito, cálculos importados e propostas da IA não recebem autoridade de publicação. A raiz efêmera existe somente no processo do ensaio nativo.

| Risco | Controle verificado | Limite |
| --- | --- | --- |
| Substituição da política, pacote ou origem | Assinaturas estritas de delegação, manifesto e descritor. Validação de produto, canal e alvo, limites, URLs fixas e redirecionamento restrito. Tamanho e hash são conferidos antes da aceitação e execução. | Uma chave delegada comprometida pode assinar software malicioso até o cliente receber a revogação. |
| Replay, downgrade ou retenção de metadados | Persistência da sequência e do mínimo, vencimento, épocas de rotação e canais isolados. | Uma instalação nova não possui histórico local. A rede pode ficar indisponível. Reverter o relógio ou apagar todo o estado local exige proteção do próprio dispositivo. |
| Bloqueio com perda de trabalho | A política precisa estar assinada e completa e o pacote específico deve ter sido obtido e verificado. Exportação e trabalho em curso continuam acessíveis. O bloqueio autenticado pode persistir após reinício. | Clientes permanentemente offline não recebem novas políticas. O publicador confere os demais alvos antes de assinar. |
| Interrupção ou exaustão de recursos | Limites de tamanho e duração, espera entre tentativas, cancelamento, gravação atômica, nomes derivados do hash, diretório privado, trava entre processos e reverificação antes da execução. | Falta de energia dentro da transação do instalador do sistema não foi ensaiada. A recuperação precisa de pacote ou distribuidor autorizado acessível. |
| Acesso a arquivos, dados ou credenciais | A interface nativa recebe ação enumerada e flag offline. Dados importados não escolhem destinos. O NSIS por usuário é iniciado com as permissões normais e sem caminhos ou argumentos fornecidos pelo conteúdo. | Um instalador é código executável. Chave autorizada maliciosa ou substituição completa do aplicativo pelo próprio usuário excedem essa garantia. |
| Confusão entre proveniência e confiança do sistema | Inventário de compilação, hashes e verificações de sistema independentes. Smart App Control e Gatekeeper aplicam políticas próprias. | Assinatura confiável, notarização e execução com política ativa exigem credenciais e ambiente representativo. |

A publicação deve conservar a revisão do código, inventário das dependências, hash, validação independente, identidade do editor e somente material criptográfico público revisado. [Testes do atualizador](updater/tests.json) · [Pré-requisitos](signing/status.json)
