# Verificação dos pacotes hospedados

[English](README.md)

A fonte candidata é [11c8cfc](https://github.com/daniloatila/universal-calculator-dars/commit/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8). A [execução principal](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) cobre os desktops, Android, simuladores em Apple Silicon, empacotamento para dispositivos e arquivos web. O [suplemento Intel](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385714375) gera outro aplicativo de simulador e o arquivo web correspondente. As duas execuções de `f2cbb57` foram canceladas após a mudança de fonte. Os resultados permanecem em [hosted-attempts.json](../hosted-attempts.json). Nenhum pacote dessas execuções integra a candidata atual.

O GitHub informou que não conseguiu alocar executores hospedados para dois trabalhos da [compilação anterior 22526c6](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49378158325). A verificação do macOS e o empacotamento do iOS terminaram cancelados. A [repetição anterior](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49381187683) terminou no Linux e Android. A correção das probabilidades de eventos, da precisão da simulação, da importação de arquivos e das traduções alterou a fonte. As verificações de pacotes e repetições deste relatório utilizam a revisão mais recente.

A [compilação Android de e6e3ad6](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383511026/job/151989547617) recebeu HTTP 429 do Maven Central ao obter dependências do Kotlin para Gradle. A fonte mudou novamente após revisão independente dos cálculos da distribuição lognormal e das falhas de importação. A coordenação solicitou o cancelamento da [verificação](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383513243), da [execução principal](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383511026) e do [suplemento Intel](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49383517359) da fonte substituída. Os pacotes dessas execuções ficaram fora da candidata.

Às 20h39 UTC de 14 de dezembro de 2026, a coordenação solicitou o cancelamento do [ensaio Intel substituído](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49378166527) de `22526c6` para liberar capacidade para a nova compilação. O histórico registra o estado observado no GitHub. Esse cancelamento não comprova falha do simulador.

Os pacotes nativos, as repetições em simulador e as verificações web desta revisão usam a fonte `11c8cfc` e a árvore publicada em `98fe12f`. A [correção exclusiva da web e o inventário final](../../updater/web-fix/README.pt-BR.md) descrevem a implantação posterior em separado.

O [ensaio Intel preservado](../intel/distribution/replays/49403785707/attempt-2.json) contém uma falha de toque em um trabalho que terminou com sucesso. O coletor confere o trabalho, o arquivo, o recibo e as sete imagens originais antes de registrar outra tentativa em pasta própria. Cada interface recebe avaliação independente.

A [terceira tentativa](../intel/distribution/replays/49403785707/attempt-3.json) repetiu a asserção na mesma tecla do Safari. Os dois conjuntos de sete imagens continuam disponíveis. A [comparação](../apple-simulators.json) separa a ativação pelo DOM, os toques do WebDriver e o XCUITest. A asserção no Safari do iPhone SE falhou duas vezes. O ensaio inicial e as repetições usaram o mesmo pacote de simulador e os mesmos arquivos da web.

## Método e limites

1. Conferir repositório, fluxo, branch de revisão, SHA da fonte, execução, tentativa e tarefa. Preservar as tentativas malsucedidas e as tarefas reaproveitadas nas reexecuções parciais. O envio de um arquivo por si só não comprova que o teste passou.
2. Comparar a execução de origem, tamanho e SHA-256 de cada ZIP com o registro do GitHub. Conferir o inventário e os membros do manifesto antes de examinar os cabeçalhos dos binários. No Android, também comparar os bytes do APK e do AAB com os arquivos enviados pela compilação ao teste em emulador.
3. Validar as atestações SLSA com a CLI do GitHub, exigindo o hash da fonte, a referência da branch, o fluxo de distribuição, um executor hospedado pelo GitHub, o emissor OIDC, o endereço da execução, o nome do arquivo e seu SHA-256. Registrar as assinaturas nativas separadamente. Os hashes identificam os bytes. A atestação liga esses bytes à compilação. Nenhum dos dois fornece a identidade do publicador no sistema operacional ou as raízes de confiança do atualizador.
4. Conferir em cada repetição o vínculo com a fonte, o identificador e o hash do arquivo e o pacote original. Na Apple, verificar também os arquivos web usados pelo navegador. Preservar as leituras do XCUITest e os hashes das capturas disponíveis. O uso de emuladores e simuladores não comprova instalação em aparelho físico.
5. Comparar cada pacote retido com o [inventário da versão 0.9.1](../../../objective-07/revision-01/artifact-manifest.json). Recalcular os hashes dos arquivos, manifestos e capturas com `--with-cache`. Consultar a matriz para distinguir compilação, instalação, execução, atualização, distribuição e suporte formal.

Somente as ferramentas locais de inspeção são executadas na coleta. Os pacotes ficam em `artifacts/objective-08/distribution`. As tarefas do GitHub receberam artefatos temporários de revisão. Após a expiração, os registros preservados permitem verificar a consistência, mas conferir novamente os bytes exige os arquivos originais.

O manifesto da 0.9.1 contém um único alvo de simulador do iOS. A comparação dos hashes do suplemento Intel utiliza os nomes de pacotes desse alvo. As diferenças podem refletir a mudança de arquitetura e a nova versão. Os cabeçalhos e testes de execução do simulador identificam cada arquitetura separadamente.

## Reprodução

O [inventário dos AppImages](../appimage-size.json) também usa o 7-Zip já instalado. A inspeção usa os arquivos verificados e lê o executável do DARS em memória para conferir o hash e a arquitetura. O código do aplicativo permanece sem execução durante a análise.

Use Windows com Python 3.11 ou superior, GitHub CLI com leitura do repositório e das atestações, PowerShell, verificadores do JDK e apksigner do Android. Execute os comandos nesta pasta. Inclua os identificadores das repetições em `--replay` apenas quando a captura de execução correspondente estiver disponível.

```powershell
$source = '11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8'
python -B -X utf8 -m unittest -v test_collection
python -B -X utf8 observe.py --source $source `
    --superseded f2cbb5755ba5e871e428c15ba83e81e1ccc3af7c:49377241961 `
    --superseded f2cbb5755ba5e871e428c15ba83e81e1ccc3af7c:49377248622 `
    --superseded 22526c69ef15e8ea82a4176870950d91fea3c8eb:49378158325 `
    --superseded 22526c69ef15e8ea82a4176870950d91fea3c8eb:49378166527 `
    --superseded 22526c69ef15e8ea82a4176870950d91fea3c8eb:49381187683 `
    --superseded e6e3ad6a84daa45c2529fb2dd60fb787814b5a38:49383511026 `
    --superseded e6e3ad6a84daa45c2529fb2dd60fb787814b5a38:49383517359 `
    --superseded e6e3ad6a84daa45c2529fb2dd60fb787814b5a38:49383513243 `
    --build 49385708574 --build 49385714375 `
    --replay 49388606176 --replay 49390925350 --replay 49403785707
python -B -X utf8 collect.py --source $source --build 49385708574 --replay 49388606176 --replay 49390925350
python -B -X utf8 collect.py --source $source --build 49385714375 --intel --replay 49403785707
python -B -X utf8 verify-intel.py
python -B -X utf8 appimage.py --source $source
python -B -X utf8 resume.py --source $source
python -B -X utf8 reconcile.py --source $source --with-cache
```
