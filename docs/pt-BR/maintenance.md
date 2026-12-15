# Guia de manutenção

[English](../en/maintenance.md) · [Compilação](build.md) · [Contribuição](contributing.md) · [Suporte](support.md)

## Reproduza um defeito relatado

1. Registre revisão, sistema operacional, navegador ou WebView, módulo, operação, idioma e perfil. Preserve o menor exemplo fictício que reproduza o problema. Para datas, informe fuso e resolução de ambiguidades. Para simulações, inclua semente e número de amostras.
2. Localize a camada relevante pelos [diagramas de arquitetura](architecture.md). Para divergências matemáticas, execute a mesma entrada canônica no CLI e em um motor WASM isolado. Compare ambos com uma referência independente. Uma falha restrita ao idioma pode estar na normalização da entrada ou na apresentação.
3. Acrescente uma regressão com identificador próprio. Preserve a falha original e o resultado ou erro esperado. Inclua domínios inválidos e entradas válidas próximas. Recompile os artefatos afetados antes de repetir o teste.
4. Nas evidências públicas, registre revisão, versões das ferramentas, método, resultado, limites remanescentes e hashes dos artefatos. Guarde registros brutos e conteúdo gerado em locais ignorados pelo Git. Remova identificadores de conta, dispositivo e diretório local.

## Confira uma alteração

Siga primeiro o [guia de compilação](build.md). Escolha as verificações pertinentes na tabela. No Windows, use `target/release/dars.exe`. No Linux ou macOS, use `target/release/dars`.

| Alteração | Verificação local |
| --- | --- |
| Aritmética central e limites | `cargo test --locked -p dars-core` |
| Avaliadores avançados | `cargo test --locked -p dars-universal --lib` e a [referência independente](../../tests/) correspondente |
| Formatação e avisos Rust | `cargo fmt --all -- --check` e `cargo clippy --locked --all-targets -- -D warnings` |
| Catálogo de operações | `node scripts/cli-catalog.mjs` e [verificações dos consumidores](../../evidence/objective-08/cli-sdk/README.pt-BR.md) |
| Contratos da web | `npm run typecheck --prefix apps/web` e `npm test --prefix apps/web` |
| Interface ou localização | Recompile os recursos web e execute `npm run test:e2e --prefix apps/web`. Revise os dois sentidos de leitura, telas estreitas, teclado e notação original. |
| Integração desktop | Recompile a distribuição web antes de `cargo test --locked -p dars-desktop`. Confirme o comportamento nativo em cada plataforma declarada. |
| Desempenho | Preserve a carga, o modo de compilação, o equipamento, o estado frio ou aquecido e todas as amostras. Mantenha os resultados desfavoráveis. Compare operações e precisões equivalentes. |

Os membros padrão do workspace Rust excluem o crate desktop. Confira no [fluxo de integração contínua](../../.github/workflows/ci.yml) as tarefas por plataforma, dependências das referências independentes e definições atuais dos trabalhos. Uma compilação bem-sucedida confirma apenas a geração do artefato.

## Dependências e recuperação

- Examine `Cargo.lock`, `apps/web/package-lock.json`, os recursos Rust ativados e a versão fixada do gerador de vínculos WASM. Antes de adotar uma mudança, confira a origem, alterações do fornecedor, impacto nas licenças, scripts de compilação e permissões. Separe atualizações sem relação com o problema.
- Se um pacote fixado ficar indisponível, guarde a falha de resolução e identifique a menor atualização compatível. Revise o diff do lockfile e regenere as interfaces afetadas. Repita as verificações de dependências, licenças, SBOM e regressões para as entradas alteradas. Registre fontes de avisos que estiverem indisponíveis.
- Se a prévia local estiver desatualizada, pare o servidor de prévia, recompile WASM e os recursos web nessa ordem e confira a versão em um perfil de teste separado. Preserve dados e registros exportados. Uma cópia limpa do repositório ajuda a distinguir uma saída antiga de um defeito no código.
- Se a candidata falhar em alguma verificação, preserve o recibo da falha, identifique a última fonte verificada e reproduza o problema. Mantenha o pacote anterior para comparação. Alterações de confiança no canal de atualização, assinatura de produção e distribuição pública seguem o [processo próprio](distribution.md).

## Conclua a revisão

Confira se as versões dos pacotes, dos motores incorporados e da API documentada são compatíveis. Verifique traduções alteradas, links e exemplos executáveis. Examine o inventário em busca de arquivos gerados, credenciais e entradas privadas. Registre limites de migração ou reprodução e atualize as notas técnicas nos dois idiomas. Diferencie revisão de código, geração de artefato, instalação testada e autorização de lançamento.
