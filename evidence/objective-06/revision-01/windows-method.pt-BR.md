# Método de teste no Windows da 0.6.1

[English](windows-method.md)

Use uma sessão interativa de Windows x64 com WebView2, o pacote 0.6.0 identificado no recibo de referência e o artefato da 0.6.1 do workflow auditado. O verificador confere a execução do GitHub, o commit, a arquitetura PE, a versão, o conteúdo do ZIP, o executável e os hashes dos 22 WASM. O SHA-256 do executável de referência é `fd81e7a025553ebf5ddfcf057beb6d5e0ae8204cfe90011c86e18c174094221f`. O pacote pertence ao branch de revisão. [Identidade do pacote 0.6.0](../integrated-audit/windows-artifact.json)

Na raiz do repositório, use caminhos absolutos para os dois executáveis e para o recibo. A variável de hash recebe o SHA-256 conferido da candidata, em minúsculas. Use um diretório novo para o resultado pareado.

O executável Windows foi gerado na tentativa 1 da execução `46886042025`. O primeiro comando abaixo registra a aquisição original. Para repeti-la depois de uma nova tentativa em outra plataforma, use `./evidence/objective-06/revision-01/verify-windows-attempt.ps1` durante a retenção do artefato hospedado. Ele seleciona a tentativa e o job originais na API do GitHub e executa todas as verificações originais do pacote. Depois da expiração, os hashes publicados continuam permitindo conferir cópias já obtidas do ZIP e do executável. [Verificador da tentativa original](verify-windows-attempt.ps1) · [Identidade do pacote obtido](windows-artifact.json)

```powershell
./scripts/verify-science-windows-artifact.ps1 -ArtifactId $artifactId -RunId $runId -Commit $commit -Version 0.6.1
node scripts/verify-science-desktop.mjs $baselineExe $candidateExe $receipt artifacts/objective-06/revision-01/paired-desktop
node scripts/verify-desktop.mjs --objective-06 --intelligence-revision --exe $candidateExe
node --import ./evidence/objective-06/revision-01/finance-verifier-version.mjs scripts/verify-finance-desktop.mjs --candidate-only $candidateExe $candidateHash artifacts/objective-06/revision-01/finance-offline.json 0.6.1
node scripts/verify-finance-comparison-v041.mjs $candidateExe $candidateHash artifacts/objective-06/revision-01/finance-comparison 0.6.1
```

O verificador financeiro histórico aceitava versões até 0.6.0. Para este ensaio, um carregador do Node 24 inclui a versão 0.6.1 na guarda de entrada em memória. O carregador confere o SHA-256 da fonte com quebras de linha LF, exige uma única substituição e confere o SHA-256 do resultado. A suíte original verifica o hash do executável, a versão do motor e os resultados financeiros do pacote selecionado. [Adaptador de versão e hashes fixados](finance-verifier-version.mjs)

O ensaio abre as versões em sequência com perfis distintos e mede a inicialização até o primeiro resultado conferido, 12 recálculos, a memória da árvore de processos e do sistema e o encerramento. Ambas executam o caderno de investimento, alteram apenas a taxa mensal, executam a automação financeira e exportam a prova. O orçamento acumulado dos dados intermediários e o tamanho do arquivo exportado medem grandezas distintas. A candidata também executa os módulos científicos e os casos de comunicação local. O ensaio histórico mede o repouso antes dos casos adicionais da IA. Servidores de teste em loopback fornecem respostas sintéticas. Ao fechar o painel com um pedido pendente, o socket deve encerrar. A disponibilidade real de modelos foi investigada por um diagnóstico separado. [Diagnóstico dos provedores](local-services-diagnostic.json) · [Método anterior](../integrated-audit/windows-method.pt-BR.md)
