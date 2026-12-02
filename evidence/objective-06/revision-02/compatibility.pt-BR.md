# Compatibilidade na 0.6.2

[English](compatibility.md)

## Cálculos gravados

Abrir uma prova `dars-flow-proof` v1 ou v2 exibe as saídas gravadas como históricas e desabilita Executar. Para a prova v1, o editor oferece **Preparar cópia na versão 2**. Para a v2, oferece **Preparar um novo cálculo**. As duas ações produzem um fluxo editável. Ao selecionar Executar, o usuário calcula a cópia com as regras da 0.6.2 e conserva o arquivo original. Assim, é possível consultar uma prova antiga que aceitou 25 m/s² e verificar a recusa dessa unidade numa nova execução. [Automation Studio](../../../apps/web/src/automation-studio.tsx)

Um documento `dars-flow` v2 avulso abre para edição com aviso para revisar as unidades compostas de destino antes do cálculo. As novas provas `dars-flow-proof` v3 conservam a receita, os valores com seus tipos, os passos, as saídas e os hashes de origem. A reprodução explícita compara esses campos. As provas individuais do Rust identificam o método numérico e a versão do motor. [Interpretador de fluxos](../../../apps/web/src/automation-flow.ts)

O Formula Studio mantém o resultado e a prova Rust originais para inspeção. A execução histórica de 5/2 USD/s pode ser recalculada pelo comando explícito na biblioteca. Uma prova da 0.6.1 com a unidade afim antiga `degC^1` permanece legível. Verificar e Executar ficam desabilitados com a definição histórica, e a interface informa que um novo cálculo exige unidades aceitas pela versão atual. [Leitor das fórmulas](../../../apps/web/src/formula-library.ts) · [Prova monetária](../../../apps/web/tests/fixtures/formula-money-rate-061.json) · [Prova de temperatura](../../../apps/web/tests/fixtures/formula-temperature-061.json)

## Downloads do Edge

Os dois testes de exportação da 0.6.1 registraram uma página de downloads separada que o Edge abriu no contexto do navegador. O observador agora atribui `edge://downloads-hub`, `edge://resources` e `edge://fileicon` a esse frame privilegiado de nível superior e reconhece a navegação inicial para o endereço exato do documento de downloads. As requisições do aplicativo, de seus frames, de service workers ou de um frame desconhecido continuam sujeitas à verificação de tráfego externo. O registro publica as contagens e omite nomes de arquivos, caminhos e parâmetros. [Rodada anterior do Edge](../revision-01/edge-first-run.json) · [Observador](../../../apps/web/tests/fixtures/export-network.ts)

As exportações de Data e Hora e Standard rodaram no Edge instalado com a distribuição preservada da 0.6.1 e a distribuição de produção da 0.6.2. Um terceiro teste emitiu uma requisição a outra origem a partir de uma página de teste e a interceptou localmente antes da transmissão. Na candidata, as duas exportações e o controle passaram. Data e Hora registrou 45 requisições da interface de downloads e Standard registrou 50. As duas exportações tiveram zero requisições externas. A medição cobre a versão do Edge indicada, as duas exportações e o contexto do navegador. [Resultados no Edge físico](edge-exports.json)

## Windows e limites existentes

Para repetir os testes no Edge com uma distribuição de produção já compilada, execute os comandos abaixo no PowerShell.

```powershell
$env:DARS_BROWSER_CHANNEL = 'msedge'
npm run test:e2e --prefix apps/web -- --grep "Date & Time exports bundled time-zone provenance|Standard exports localized originals|Export network observer records"
```

Os testes do Windows usam o executável x64 obtido da execução de CI do código auditado. O verificador confere a tentativa selecionada no GitHub Actions, a versão do binário, os hashes do ZIP e do executável e os hashes dos 22 WASM empacotados. O ensaio no WebView2 verifica os bytes dos 22 WASM e exercita os dois casos de unidades compostas e a rejeição de seus destinos incorretos. Os testes financeiros aceitam a versão 0.6.2 diretamente na linha de comando. [Identidade do pacote](windows-artifact.json) · [Resultados Windows](windows-regression.json) · [Provas exportadas no Windows](windows-dimensional-proofs.json)

Na raiz do repositório, use os números do recibo de artefato e o caminho absoluto do executável 0.6.1 original para repetir a suíte Windows enquanto o pacote de revisão estiver disponível no GitHub. [Verificador físico](verify-windows.ps1)

```powershell
./evidence/objective-06/revision-02/verify-windows.ps1 -ArtifactId $artifactId -RunId $runId -RunAttempt $attempt -Commit $sourceCommit -BaselineExe $baselineExe
```

O impedimento já documentado de inferência com modelo treinado permanece aberto. As cinco operações diretas da IA e o estado desativado por padrão conservam seus contratos. Os testes do transporte nativo usam respostas sintéticas em loopback. O ensaio não iniciou um modelo treinado nem realizou inferência comercial. A retenção prolongada de memória, a meta de menos de 100 MB de RAM física incremental e o crescimento de provas e resultados intermediários continuam em aberto. [Diagnóstico de provedores da 0.6.1](../revision-01/intelligence-real-model.json)
