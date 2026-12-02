# Replay the original source verifier against the specific Windows-producing
# attempt. GitHub can advance the run attempt when retrying a different OS.
$ErrorActionPreference = 'Stop'
$verifier = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../scripts/verify-science-windows-artifact.ps1')).Path
$source = [IO.File]::ReadAllText($verifier).Replace("`r`n", "`n")
$digest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($source))).ToLowerInvariant()
if ($digest -cne '0707dc99e6ac5f7566990adea8016f45a31770c7337b8ecddde85019b3cc34e2') {
    throw 'Unexpected source verifier. Use the audited source checkout.'
}
$endpoints = [ordered]@{
    '$run = Read-GitHubJson "$api/runs/$runId"' = '$run = Read-GitHubJson "$api/runs/$runId/attempts/1"'
    '$jobs = Read-GitHubJson "$api/runs/$runId/jobs?per_page=100"' = '$jobs = Read-GitHubJson "$api/runs/$runId/attempts/1/jobs?per_page=100"'
}
foreach ($entry in $endpoints.GetEnumerator()) {
    if ([regex]::Matches($source, [regex]::Escape($entry.Key)).Count -ne 1) { throw 'Ambiguous attempt selector.' }
    $source = $source.Replace($entry.Key, $entry.Value)
}
$tokens = $null
$errors = $null
$ast = [Management.Automation.Language.Parser]::ParseInput($source, $verifier, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw 'Attempt-pinned verifier did not parse.' }
& $ast.GetScriptBlock() -ArtifactId 15606273530 -RunId 46886042025 -Commit bec5cc65086d28dc9dada2f8c76aefb11fc79e0d -Version 0.6.1
