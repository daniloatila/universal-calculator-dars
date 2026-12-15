# Assinatura de produção e custódia

[English](signing.md) · [Bloqueios](../release-blockers.json) · [Contrato assinado](../../objective-07/update-contract.pt-BR.md)

**Produção fechada.** Estas etapas são para um lançamento autorizado posteriormente. A [configuração compilada](../../../apps/desktop/src/updater/trust.json) não contém raiz oficial. A atualização de teste usou identidades separadas. Não reutilize as chaves nem distribua o instalador desse ensaio.

## Decisões do proprietário e entrega pública

1. Escolher canais, identidade legal do publicador e responsáveis pela custódia. Definir quórum de recuperação e assinador offline autorizado. Registrar quem autoriza assinatura, implantação, revogação e recuperação. Manter a raiz offline. Entregar à revisão apenas chaves públicas, impressões confirmadas por canal independente e vigências.
2. Criar raízes Ed25519 distintas para estável e experimental nesse ambiente. Criptografar cópias de recuperação sob custódia separada e testar a restauração. Exportar cada chave pública em SPKI PEM e conferir o SHA-256 dos **32 bytes brutos da chave pública**. O valor fixado no código é a chave bruta em 64 caracteres hexadecimais minúsculos. Alterar só o canal autorizado em revisão separada. Executar `node scripts/distribution/verify-update-root.mjs stable PUBLIC.pem RAW_SHA256` e a conferência correspondente de `experimental`. [Procedimento](../../objective-07/revision-01/security.pt-BR.md)
3. Autorizar com a raiz offline uma chave de lançamento distinta por canal. Emitir delegação assinada com época positiva crescente e validade máxima de 366 dias. Assinar o descritor de curta duração que vincula versão, mínimo, plataforma, arquitetura, pacote, URL, tamanho e SHA-256 dos bytes finais assinados. Testar expiração, canal incorreto, épocas anteriores, interrupção, preservação do bloqueio e recuperação na compilação com raízes oficiais. [Rotação e recuperação](../../objective-07/key-recovery.pt-BR.md)
4. Se uma chave delegada for perdida, parar a publicação e substituir a delegação em época superior pela raiz protegida. Em perda ou comprometimento da raiz, distribuir uma substituição assinada para o sistema por uma via independente verificada. Uma assinatura da raiz comprometida é insuficiente.

## Por plataforma

| Destino | Provas exigidas em produção | Alternativa econômica |
| --- | --- | --- |
| Windows | Assinar executável e instalador final com a identidade pretendida, aplicar carimbo de tempo e conferir cadeia, identidade, data e instalação em sistemas x64 e ARM64 limpos e protegidos. | A [SignPath Foundation](https://signpath.org/terms) exige elegibilidade e análise. A [Microsoft Store](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) pode assinar envios MSIX elegíveis da loja. Isso não assina automaticamente os EXE e MSI atuais. |
| macOS | Obter [Developer ID](https://developer.apple.com/developer-id/), assinar o código interno e o aplicativo com ambiente reforçado, usar a [notarização](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution), anexar o comprovante e validar a imagem entregue, inclusive offline. | Avaliar [isenção da Apple](https://developer.apple.com/support/fee-waiver/) para organizações elegíveis. O teste gratuito pessoal tem [limitações de distribuição](https://developer.apple.com/support/compare-memberships/). |
| iOS e iPadOS | Equipe aprovada, identificadores, permissões, perfis e assinatura. Verificar compilação em aparelho real, retorno ao primeiro plano e atualização pelo canal Apple pretendido. | O simulador ajuda na revisão e não concede direito de distribuição. |
| Android | Proteger a identidade duradoura do aplicativo e separar a credencial de envio. Conferir sucessão de chaves, otimização, instalação limpa e atualização em aparelhos. Validar certificado do APK e envio do AAB conforme [Play App Signing](https://developer.android.com/studio/publish/app-signing). | Uma chave própria de lançamento permite distribuição direta sem comprar certificado do sistema. Cadastro na loja e verificação do desenvolvedor têm requisitos próprios. |
| Linux e web | Verificar o canal efetivo, gerar hashes dos bytes finais, conferir assinaturas de repositório quando aplicável, origem web, service worker e migração offline. | A demonstração e a fonte reproduzível dispensam envio à loja. |

O **checksum** identifica os bytes. O **atestado de compilação** vincula os bytes a um fluxo e à fonte. A **assinatura de código** identifica o publicador conforme a confiança da plataforma. A **notarização** registra a avaliação da Apple. A **assinatura do atualizador** autoriza a política de uma versão em determinado canal. Cada mecanismo exige verificação própria.

Antes da promoção, anexar avisos de terceiros aplicáveis, gerar novo SBOM e manifesto, repetir os testes das plataformas e do atualizador nos pacotes assinados, obter a nota independente e a aprovação explícita do proprietário para integração, lojas e ativação dos canais. Nenhuma compra ou inscrição foi feita.
