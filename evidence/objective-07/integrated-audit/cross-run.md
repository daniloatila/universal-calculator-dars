# Supplemental CI evidence across workflow runs

[Português brasileiro](#verificação-complementar-do-ci) · [Evidence](cross-run.json) · [Verifier](cross-run.py)

Use this evidence for review when runner capacity prevents the dedicated matrix from completing. The original conclusions remain in the [workflow receipt](source-ci.json). The dedicated matrix remains recorded in [verification-ci.json](verification-ci.json). This verifier takes the audited product commit and the ID of its base verification run. It reads GitHub Actions metadata, the selected package manifest, platform receipts and verified SLSA subjects. Use an authenticated GitHub CLI with read access and a checkout containing the relevant Git commits.

```text
python -B evidence/objective-07/integrated-audit/cross-run.py 50deaefb61cffbbd3b0a7f8369765798c5b0eda7 47832592130
python -B evidence/objective-07/integrated-audit/test-cross-run.py
```

Exit code 2 records missing evidence. Exit code 0 records a complete set for review. The four base jobs must pass on the audited source. The verifier matches platform-specific package names, byte counts, hashes, archive IDs and build or replay jobs. The six desktop targets, Android application and keyboard geometry, Apple simulator lifecycle and controls, Safari calculations on iPhone and iPad, frontend and all 20 SLSA subjects have distinct entries. Descriptive and test-harness changes may be equivalent when other tracked inputs match. Safari DOM activation and simulator touch appear as separate observations. The output includes receipt digests and the original job conclusions.

## Verificação complementar do CI

Use esta evidência para revisão quando a capacidade dos runners impedir a conclusão da matriz dedicada. O primeiro comando consulta o GitHub e os recibos locais para o commit e a execução informados. O segundo verifica, offline, casos de evidência insuficiente e de troca de identidade. A saída 2 registra pendências. A saída 0 indica que o conjunto está pronto para revisão.

O verificador exige os quatro jobs de base no código auditado e relaciona cada resultado aos pacotes por nome, tamanho, SHA-256 e arquivo hospedado. Acompanha os seis desktops, o aplicativo Android e a geometria do teclado, o ciclo de vida e os controles Apple, os cálculos no Safari de iPhone e iPad, o frontend e as 20 atestações SLSA. O resultado distingue um cálculo observado por ativação DOM de um toque verificado no simulador. Os estados dos jobs originais permanecem registrados. [Recibo complementar](cross-run.json) · [Matriz dedicada](verification-ci.json)
