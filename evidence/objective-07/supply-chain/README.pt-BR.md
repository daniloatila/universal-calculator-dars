# Dependências da candidata

O [inventário CycloneDX 1.6](../sbom/components.cdx.json) registra versões, licenças declaradas e relações entre dependências Rust e npm. Inclui ferramentas de build, testes e pacotes específicos de plataforma resolvidos nos arquivos de lock. Bibliotecas do sistema, SDKs nativos e WebViews instalados são pré-requisitos externos.

O primeiro ensaio detectou curve25519-dalek 4.1.3 com aviso criptográfico e pin-project-lite 0.2.18 retirado. A revisão adotou ed25519-dalek 3.0.0, curve25519-dalek 5.1.0 e pin-project-lite 0.2.19. O cargo-audit mantém visíveis os avisos de manutenção de chrono e proc-macro-error e o aviso de solidez do glib 0.18. A revisão do glib depende da compatibilidade do Tauri com WebKitGTK. [Aviso RustSec](https://rustsec.org/advisories/RUSTSEC-2026-0620.html) · [Auditoria](audit.json)

Os jobs de PR têm permissão de leitura. A atestação da candidata usa um job isolado com identidade OIDC no branch de revisão. Certificados de plataforma e assinatura das atualizações têm governança própria. Os workflows da candidata não criam releases estáveis.
