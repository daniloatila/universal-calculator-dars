# Reprodução da revisão corretiva

[English](reproduction.md) · [Procedimentos da 0.9.0](../reproduction.pt-BR.md)

1. Use o commit do registro de aceitação desta revisão e o toolchain Rust fixado no projeto. No Windows, `. ./scripts/dev-env.ps1` seleciona as ferramentas locais. Execute `cargo build --locked --release -p dars-cli`, `node scripts/build-wasm.mjs`, `npm ci --prefix apps/web --ignore-scripts` e `npm run build --prefix apps/web`. Compilações WASM simultâneas em checkouts diferentes exigem diretórios Cargo distintos.
2. Execute `cargo test --locked -p dars-desktop --lib updater::`, `npm test --prefix apps/web` e `node evidence/objective-07/revision-01/verify-trust.mjs`. O Windows também exercita a proteção do arquivo de instalação e o armazenamento nativo de credenciais.
3. Com Chromium do Playwright instalado, execute `python -B scripts/distribution/verify-update-schedule.py artifacts/objective-07/revision-01/browser-updater`. Para usar Chrome do sistema, defina `DARS_BROWSER_CHANNEL=chrome`. O navegador executa a interface compilada. Um adaptador exclusivo de teste passa os argumentos do comando Tauri ao gerenciador Rust. Ele verifica o canal de loopback assinado e grava o registro temporário. Os dois cenários concedem acesso online sem clicar em Verificar. No cenário periódico, a primeira consulta recebe um manifesto assinado da versão instalada. O servidor publica a versão posterior durante a mesma sessão. Apenas o relógio da interface é adiantado.
4. Com Python 3.12 ou superior e os dois objetos Git históricos disponíveis, execute `python evidence/objective-07/revision-01/web/reproduce-before.py artifacts/objective-07/revision-01/before-replay.json`. Acrescente `--review-asset CAMINHO_DO_NSIS_0.9.1` para servir o instalador real da candidata. O script compila o atualizador Rust de `7ee67b9` com o adaptador exclusivo de teste e confere os arquivos da interface com a demonstração publicada da 0.9.0 em `b2b158b`. Depois da autorização, do avanço de seis horas no relógio virtual e da retomada, a interface fez zero consultas ao canal. Um controle positivo independente autenticou o manifesto e o instalador real com duas requisições GET. [Observação inicial](web/before.json) · [Reprodução com NSIS real](web/before-nsis.json)
5. Em diretório novo do grupo `artifacts/objective-07/nsis-upgrade-pair-*`, execute `python scripts/distribution/package.py windows-test x86_64-pc-windows-msvc DESTINO`. O gerador aceita o instalador 0.9.0 arquivado e conferido ou a compilação da fonte histórica fixada no workflow. Atribua o caminho absoluto a `DARS_NSIS_REVIEW_PAIR` e execute `python scripts/distribution/updater-review-windows.py` no Windows físico. O ensaio instala na pasta de teste, autentica a atualização, preserva documentos, reabre a aplicação e remove a instalação isolada.
6. Execute `gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f distribution=true -f ios_intel=false` para compilar nas plataformas. Reexecuções com `package_review_run` ou `ios_review_run` usam os artefatos do run indicado e devem conferir o digest do arquivo e a fonte. [Workflow](../../../.github/workflows/distribution.yml)
7. Use `npm run test:e2e --prefix apps/web` com o canal Chrome para a regressão local. O coletor oferece `browser SOURCE`, `formats SOURCE` e `hosted SOURCE RUN`. Ele confronta identidades históricas, resultados dos jobs, provas e saídas da CLI. A comparação física Windows exige o executável anterior, o ID de artefato da candidata e seus identificadores de fonte e run. [Coletor](collect-regression.py) · [Medição Windows](../../../scripts/distribution/physical-windows.ps1)
8. Para o Pages, execute `python evidence/objective-07/revision-01/web-pwa/test-exact.py FONTE RUN DIST_ANTERIOR` usando a candidata publicada 0.9.0 como distribuição anterior. Isso confere o digest do ZIP do Actions, o checksum do tarball e a atualização da PWA no Chrome antes da publicação. Após a implantação no Pages, execute o teste público em `scripts/distribution/probe-demo.mjs` e depois `python evidence/objective-07/revision-01/web-pwa/record-live.py RECIBO_DE_PUBLICACAO`. O último comando compara os arquivos servidos com a mesma árvore de CI. [Resultado pré-publicação](web-pwa/pages-preflight.json)

## Conferência das compilações registradas

A [geração dos pacotes](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49291027853) usou `e7088da`. A [verificação no GitHub](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49291863792) usou `d77e0da`. Confira a diferença com `git diff --name-only e7088da d77e0da`. Só muda o inventário gerado. Passe os hashes completos de [source-identity.json](source-identity.json) aos coletores. Use uma cópia descartável do projeto para as medições locais. O hash de uma nova compilação pode variar.

Na etapa 5, use a fonte do pacote e o [coletor da revisão](native/physical-receipt.py) no mesmo caminho relativo. Após compilar a interface, execute `python -B evidence/objective-07/revision-01/native/physical-receipt.py --snapshot before`. Repita com `--snapshot after` logo após gerar o par de instaladores. Ao fim do ensaio, passe os nomes de diretório em `physical-receipt.py PAIR RUN`. PAIR é relativo a `artifacts/objective-07` e RUN ao subdiretório `updater-rehearsal`. O coletor compara os dois registros e o manifesto dos instaladores e confere as versões instaladas. O ensaio complementar da interface usa `node apps/web/tests/distribution-native.mjs SAIDA.json` com estado simulado do Tauri. O teste de transporte assinado da etapa 3 executa a implementação Rust.

Para conferir a troca entre duas compilações da 0.9.1, obtenha o histórico de gh-pages e execute `python -B evidence/objective-07/revision-01/web-pwa/verify-cache-transition.py`. O ensaio complementar usa a árvore pública anterior em `bd528d4` e a árvore da nova candidata. Ele altera em memória apenas o identificador esperado da fonte anterior e registra os dois hashes do teste. Os arquivos das duas compilações permanecem intactos. O teste padrão de atualização da 0.9.0 mantém o identificador original. [Troca de cache](web-pwa/cache-transition.json)

O primeiro par no Windows integra a regressão física completa. O executável avaliado veio do artefato `16755705090`, primeira tentativa da execução de verificação. A referência é o artefato `16064754617`. Os identificadores vinculam os recibos mesmo após a expiração dos downloads temporários. Para obter mais dois pares, repita `node scripts/verify-science-desktop.mjs BASELINE_EXE CURRENT_EXE VERIFIED_PROVENANCE OUTPUT` com os mesmos arquivos e novas pastas de saída. Depois execute `python -B evidence/objective-07/revision-01/native/paired-runs.py PRIMEIRA SEGUNDA TERCEIRA` com as três pastas que contêm baseline.json e candidate.json em ordem de coleta. O [registro de medições](windows/paired-runs.json) preserva as 72 durações de interação.

Para conferir os pacotes com os arquivos locais de SDK e instaladores preservados e os artefatos do Actions ainda disponíveis, use os IDs originais abaixo. Quando os arquivos temporários expirarem, a matriz, as atestações, os hashes e as capturas preservam a identidade dos ensaios. Uma nova execução gera identificadores próprios.

```powershell
python -B evidence/objective-07/revision-01/distribution/collect.py --source e7088da8af732d4da2050efe400095dc8ac9127c --build 49291027853 --replay 49293802179 --replay 49306352407
```

O ensaio adicional em Mac Intel usou o simulador x86_64 e a interface da execução `49300626705`. A [primeira observação](ios-ipados/intel-supplement/initial.json) registra os dois identificadores de arquivo e seus hashes. A [segunda](distribution/replays/49317655121/ios-ipados/observation.json) registra as entradas utilizadas e os resultados dos toques. Para confrontar esses recibos sem baixar os pacotes, execute o comando abaixo na raiz do repositório. A conferência é independente das linhas dos simuladores ARM na matriz principal.

```powershell
python -B evidence/objective-07/revision-01/distribution/verify-intel.py
```

## Verificação do commit de entrega

No commit que contém este relatório, use o PowerShell com Git e GitHub CLI autenticado. Os comandos consultam a execução existente do Actions sem iniciar compilações, publicar pacotes ou alterar a branch.

```powershell
$delivery = git rev-parse HEAD
$run = gh run list --workflow ci.yml --event push --commit $delivery --branch codex/objective-07-distribution-updates --json databaseId --jq '.[0].databaseId'
python -B evidence/objective-07/revision-01/verify-acceptance.py --delivery $run
```

O verificador confere o SHA, o evento, a branch e os quatro jobs obrigatórios. Também verifica a ancestralidade, as entradas de compilação e os hashes do inventário. O [registro de aceitação](acceptance.json) contém os resultados anteriores da verificação da fonte. O hash da própria entrega só fica disponível após a criação do commit.
