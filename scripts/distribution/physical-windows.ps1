[CmdletBinding()]
param(
    [Parameter(Mandatory)][long]$ArtifactId,
    [Parameter(Mandatory)][long]$RunId,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{40}$')][string]$Commit,
    [Parameter(Mandatory)][string]$BaselineExe,
    [ValidateRange(1,20)][int]$RunAttempt = 1,
    [ValidateSet('all','pair','historical','finance')][string]$Phase = 'all'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Push-Location -LiteralPath $root
try {
    $old = Get-Content -Raw evidence/objective-07/revision-01/windows/hosted-executable.json | ConvertFrom-Json
    if ((Get-FileHash -LiteralPath $BaselineExe).Hash.ToLowerInvariant() -cne $old.exe_sha256) { throw 'Wrong 0.9.1 baseline' }
    $package = "artifacts/objective-08/windows-review-$ArtifactId"
    $receipt = "$package/verified-provenance.json"
    if ($Phase -in @('all','pair') -or -not (Test-Path -LiteralPath $receipt)) {
        & ./scripts/verify-science-windows-artifact.ps1 -ArtifactId $ArtifactId -RunId $RunId -Commit $Commit -RunAttempt $RunAttempt -Version 1.0.0 | Out-Null
    }
    $r = Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json
    $exe = "$package/package/dars-desktop.exe"
    if ($r.artifact_id -ne $ArtifactId -or $r.run_attempt -ne $RunAttempt -or $r.exe_version -cne '1.0.0' -or
        $r.commit -cne $Commit -or $r.run_id -ne $RunId -or (Get-FileHash -LiteralPath $exe).Hash.ToLowerInvariant() -cne $r.exe_sha256) { throw 'Candidate identity mismatch' }
    $out = "artifacts/objective-08/physical-$ArtifactId"
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    if ($Phase -in @('all','pair')) { node scripts/verify-science-desktop.mjs $BaselineExe $exe $receipt "$out/paired-desktop" }
    if ($Phase -in @('all','historical')) {
        $raw = Join-Path $out 'historical-raw'
        node scripts/verify-desktop.mjs --objective-07 --intelligence-revision --exe $exe --evidence-dir $raw
        Copy-Item -LiteralPath (Join-Path $raw 'windows-x64.json') -Destination "$out/historical.json"
        Copy-Item -LiteralPath (Join-Path $raw 'intelligence-revision.json') -Destination "$out/native-grants.json"
    }
    if ($Phase -in @('all','finance')) {
        node scripts/verify-finance-desktop.mjs --candidate-only $exe $r.exe_sha256 "$out/finance-offline.json" 1.0.0
        node scripts/verify-finance-comparison-v041.mjs $exe $r.exe_sha256 "$out/finance-comparison" 1.0.0
    }
} finally { Pop-Location }
