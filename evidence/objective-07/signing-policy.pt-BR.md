# Política de assinatura

[English](signing-policy.md) · [Contrato](update-contract.pt-BR.md) · [Recuperação](key-recovery.pt-BR.md)

| Mecanismo | Verificação |
| --- | --- |
| Assinaturas do atualizador | A raiz embutida no canal delega uma chave. Essa chave assina a política de versão e o descritor de cada pacote. O hash e o tamanho vinculam os bytes ao descritor. |
| Assinatura de código do sistema | O sistema pode vincular o executável e o instalador a um editor aceito por sua política. No Windows, assinar ambos com certificado confiável e carimbo de tempo e conferir Authenticode e a cadeia em dispositivo protegido representativo. |
| Notarização Apple | Assinar com Developer ID adequado, enviar a distribuição completa ao serviço Apple, anexar o ticket aceito e verificar a cópia baixada com o Gatekeeper ativo. |
| SHA-256 | Compara os bytes do arquivo com um valor obtido por fonte confiável. Uma soma publicada junto do arquivo precisa de autenticação independente. |
| Proveniência | Identifica origem do código e das dependências, ambiente de compilação e hash gerado. A confiança no editor é verificada separadamente pelo sistema. |

Em uma cerimônia autorizada, gerar raízes Ed25519 independentes e offline para os canais oficiais. Restringir a custódia da raiz ao ambiente offline, manter backups cifrados em locais separados sob custódias independentes e testar a restauração com uma assinatura descartável. Incluir somente a chave pública de 32 bytes no mapa de raízes revisado de uma aplicação já autenticada. Delegar ao assinante de releases as permissões e a validade necessárias. Separar custódia e publicação. Restringir a assinatura a um serviço gerenciado ou a jobs protegidos e auditáveis. Preservar segredos fora do repositório, histórico de comandos, configurações comuns, logs e artefatos. Nos ensaios, as chaves são geradas na memória do processo de testes.

Concluir as assinaturas do sistema e a notarização antes de calcular os hashes finais. Verificar identidade, alvo, arquitetura, versão mínima do sistema, atualização e recuperação de cada pacote. Disponibilizar os arquivos em uma GitHub Release autorizada e conferir os bytes de todas as URLs. Assinar e publicar a política completa ao final. Jobs de PR não recebem acesso à assinatura. Uma tag, isoladamente, não autoriza lançamento estável. A candidata aguarda identidades externas autorizadas para assinaturas de produção. [Microsoft Smart App Control](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/overview) · [Notarização Apple](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [Verificação local](signing/status.json)
