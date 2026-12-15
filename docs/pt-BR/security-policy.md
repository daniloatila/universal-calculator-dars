# Política de segurança

[English](../../SECURITY.md) · [Privacidade](privacy.md) · [Auditoria da candidata](../../evidence/objective-08/security.pt-BR.md)

## Escopo

A revisão cobre a candidata 1.0.0 na branch `codex/objective-08-global-audit`. Ainda não há distribuição estável 1.x com suporte. Ao comparar compilações, identifique o commit e o hash do pacote. Um instalador de desenvolvimento, um checksum ou um atestado do CI não estabelecem confiança de produção.

## Como comunicar uma possível vulnerabilidade

1. Consulte a [aba Segurança](https://github.com/daniloatila/universal-calculator-dars/security). Use **Report a vulnerability** se houver formulário privado. O envio privado estava indisponível na data da revisão.
2. Na ausência do formulário, solicite um canal confidencial ao mantenedor. Em uma issue pública, faça apenas esse pedido. Reserve detalhes técnicos, arquivos, dados pessoais e segredos para o canal privado acordado.
3. Envie em particular a revisão, o sistema, o impacto, as condições e um exemplo sintético mínimo. Não inclua credenciais reais, provas privadas ou despejos do sistema. Revogue chaves expostas no provedor.

Cabe aos mantenedores reproduzir o problema em isolamento, delimitar versões afetadas, adicionar uma regressão, revisar a correção e coordenar a divulgação. Revise cada artefato e canal afetado. Suspenda a distribuição se houver dúvida sobre autenticidade ou recuperação segura.

## Cuidados de uso

Trate receitas importadas, saídas de IA e provas compartilhadas como entradas sem confiança prévia. Confira fórmulas, unidades, fontes e versões antes de executar. Exporte o trabalho antes de atualizar. Se o sistema recusar um instalador, interrompa a instalação e confirme a origem e a assinatura. Mantenha as proteções ativas. O [procedimento de lançamento](../../evidence/objective-08/release-readiness/signing.pt-BR.md) separa o material de teste das chaves de produção.
