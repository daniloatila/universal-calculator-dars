# Segurança da candidata 1.0.0

[English](security.md) · [Como comunicar falhas](../../docs/pt-BR/security-policy.md) · [Escopo e hashes](security-audit/audit.json) · [Inventário de componentes](security-audit/components.cdx.json)

Revisão de `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` em Windows x64 em 14/12/2026. A [auditoria reproduzível](../../scripts/objective-08/security.py) usou o grafo Rust travado, cargo-audit 0.23.0, base RustSec atualizada com 1.645 avisos, rejeição de crates retirados, os dois lockfiles npm e actionlint. Nenhuma vulnerabilidade correspondente apareceu nas varreduras. Os avisos são acompanhados separadamente. Esse resultado não garante a segurança de código gerado, do sistema ou de instaladores que ficaram fora do exame.

| Aviso | Dependência e evidência | Decisão |
| --- | --- | --- |
| [RUSTSEC-2026-0543](https://rustsec.org/advisories/RUSTSEC-2026-0543.html) | `chrono 0.4.45` consta nos metadados via `serde_with`, ausente na árvore de todos os alvos desta compilação. | Aviso de manutenção. Reavaliar após mudanças de recursos e preservar o lockfile gerado pelo resolvedor. |
| [RUSTSEC-2024-0370](https://rustsec.org/advisories/RUSTSEC-2024-0370.html) | `proc-macro-error 1.0.4` via `glib-macros` e `gtk3-macros` na compilação do host. | Dependência de compilação sem manutenção. Conservar checksums e permissões mínimas no CI. Acompanhar a migração antes de aceitar uma nova dependência GTK. |
| [RUSTSEC-2024-0429](https://rustsec.org/advisories/RUSTSEC-2024-0429.html) | `glib 0.18.5` tem um defeito de segurança de memória em `VariantStrIter`. A busca literal pelo iterador e por `array_iter_str` nas fontes Rust travadas encontrou só três arquivos da própria glib. | Nenhum consumidor externo à biblioteca identificado. Evitar esse caminho e repetir a busca após mudanças. Expansões de macros, FFI e código gerado limitam a conclusão. Atualizar a pilha GTK em conjunto e testar novamente no Linux. |

## Controles avaliados

- O [exame de entradas](security-audit/input-review.pt-BR.md) acompanha CSV, JSON, XLSX, fórmulas, automações, cadernos e provas importadas. Os [testes de falha](internationalization/imports.json) cobrem decodificação estrita e preservação dos resultados anteriores. O Rust interpreta a matemática. Uma proposta não executa código do sistema.
- A [revisão de privacidade](privacy.pt-BR.md) cobre consentimento, cancelamento, credenciais, OCR e persistência. A CSP começa em `default-src 'none'` e restringe conexões e workers à própria origem. A lista de capacidades Tauri está vazia. Os comandos nativos registrados permanecem privilegiados e exigem validação própria.
- Actions externas usam commits fixos. As verificações comuns usam acesso de leitura. A emissão de atestados exige OIDC e escrita de atestados. Os fluxos da candidata não dispõem de credenciais autorizadas para assinatura de produção. A compilação não comprova assinatura de código.
- O [registro do atualizador](updater/updater-regression.json) cobre metadados assinados, destino, repetição, versão mínima, adulteração, interrupções, concorrência, exportação, recuperação offline e instalação isolada. Os [testes do agendador](updater/web/scheduler.json) distinguem falha de transferência durante bloqueio autenticado de consulta bem-sucedida com aviso de instalação. A primeira usa retentativas progressivas. A segunda mantém quatro horas.
- A [liberação para produção](release-readiness/signing.pt-BR.md) continua bloqueada. As duas raízes oficiais estão vazias. Não exporte chaves efêmeras, não trate um checksum como identidade e mantenha as proteções do sistema. Repita as varreduras e confira os bytes assinados antes de qualquer lançamento estável.

A [nova auditoria](security-audit/web-fix.json) em `a2722b8` confirmou os mesmos hashes dos três lockfiles, as mesmas advertências e zero vulnerabilidades correspondentes no Rust e no npm. A conferência incluiu os fluxos existentes naquela revisão. A [regressão da política web](updater/web-fix/README.pt-BR.md) cobre a opção offline escolhida enquanto uma atualização aguardava.

A conferência final cobriu a [fonte dos pacotes](security-audit/recheck/audit.json), a [web corrigida](security-audit/recheck/web-fix.json) e o [fluxo de verificação em d299956](security-audit/verification.json) com 1.650 avisos do RustSec em `e38d1f9`. As três execuções registraram zero vulnerabilidades correspondentes no Rust e nas duas árvores npm. Permanecem as mesmas três advertências. Uma versão de teste do coletor reutilizava o nome de uma dependência ao salvar o resultado. Separamos o nome do relatório, incluímos a criação da pasta de saída e repetimos as três verificações. Os registros anteriores continuam disponíveis.

## Repetir as três verificações

Use um clone descartável com o histórico completo e a branch de evidências obtida de origin. O script de auditoria faz parte da entrega. Restaure apenas esse arquivo na revisão anterior. O Git o mantém como arquivo não rastreado durante as trocas de revisão. Tenha no PATH o Python 3.11 ou superior, as ferramentas do projeto, o npm, cargo-audit 0.23.0 e actionlint 1.7.12. As dependências fixadas, a base RustSec e o npm audit exigem acesso à rede. As três revisões usam os mesmos lockfiles. Registre a revisão da base a cada execução porque os avisos podem mudar.

```sh
git switch --detach a2722b8a5c0390441436f0a4c7748c14be114ad3
git restore --source=origin/codex/objective-08-global-audit --worktree -- scripts/objective-08/security.py
cargo fetch --locked
python -B scripts/objective-08/security.py --web-fix
git switch --detach 11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8
python -B scripts/objective-08/security.py
git switch --detach d2999567a21e89eff7187e3b9f6bdd3fe1d17328
python -B scripts/objective-08/security.py --verification
```
