param(
    [Parameter(Mandatory)][long] $ArtifactId,
    [Parameter(Mandatory)][long] $RunId,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{40}$')][string] $Commit,
    [Parameter(Mandatory)][string] $BaselineExe,
    [ValidateRange(1, [int]::MaxValue)][int] $RunAttempt = 1
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$project = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
Push-Location -LiteralPath $project
try {
    $old = Get-Content -Raw -LiteralPath 'evidence/objective-06/revision-01/windows-artifact.json' | ConvertFrom-Json
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $BaselineExe).Hash.ToLowerInvariant() -cne $old.exe_sha256) {
        throw 'The baseline executable does not match the 0.6.1 physical review.'
    }
    & ./scripts/verify-science-windows-artifact.ps1 -ArtifactId $ArtifactId -RunId $RunId -Commit $Commit -Version 0.6.2 -RunAttempt $RunAttempt | Out-Null
    $package = "artifacts/objective-06/windows-review-$ArtifactId"
    $receipt = "$package/verified-provenance.json"
    $candidate = "$package/package/dars-desktop.exe"
    $candidateHash = (Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json).exe_sha256
    $raw = 'artifacts/objective-06/revision-02'
    node scripts/verify-science-desktop.mjs $BaselineExe $candidate $receipt "$raw/paired-desktop"
    node scripts/verify-desktop.mjs --objective-06 --intelligence-revision --exe $candidate
    $historical = 'artifacts/objective-06/desktop-regression'
    Copy-Item -LiteralPath "$historical/windows-x64.json" -Destination "$raw/historical.json"
    Copy-Item -LiteralPath "$historical/intelligence-revision.json" -Destination "$raw/native-grants.json"
    node scripts/verify-finance-desktop.mjs --candidate-only $candidate $candidateHash "$raw/finance-offline.json" 0.6.2
    node scripts/verify-finance-comparison-v041.mjs $candidate $candidateHash "$raw/finance-comparison" 0.6.2
    python -B -X utf8 evidence/objective-06/revision-02/collect-platform.py windows $Commit $receipt
} finally { Pop-Location }
