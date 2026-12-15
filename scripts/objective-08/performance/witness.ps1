# Optional independent exit witness. One finite foreground invocation per cohort, no registration or persistent state.
param(
    [Parameter(Mandatory)][ValidatePattern('^sustained-[A-Za-z0-9]+$')][string]$RunLabel,
    [Parameter(Mandatory)][ValidateSet('fresh','warm')][string]$Cohort
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$run = Join-Path $root "artifacts/objective-08/performance/$RunLabel"
$inputPath = Join-Path $run "$Cohort-launches.json"
$outputPath = Join-Path $run "witness-$Cohort.jsonl"
if (Test-Path -LiteralPath $outputPath) { throw 'Witness record already exists' }
$rows = Get-Content -Raw -LiteralPath $inputPath | ConvertFrom-Json
if ($rows.Count -ne 9) { throw 'Expected the complete cohort launch record' }
$programs = @{}
function Write-WitnessRecord([hashtable]$Entry) {
    $Entry.utc = [DateTime]::UtcNow.ToString('o')
    $line = $Entry | ConvertTo-Json -Compress
    Add-Content -LiteralPath $outputPath -Value $line -Encoding utf8
}

try {
    for ($index = 0; $index -lt $rows.Count; $index++) {
        $launch = $rows[$index].launch
        $id = $launch.build.artifact_id
        $file = (Resolve-Path -LiteralPath (Join-Path $root "artifacts/objective-08/windows-review-$id/package/dars-desktop.exe")).Path
        $hostInfo = $launch.startup.tree | Where-Object { $_.host }
        $item = Get-Process -Id $hostInfo.pid
        $null = $item.Handle
        if ($item.Path -ne $file -or $item.StartTime.ToFileTimeUtc().ToString() -ne $hostInfo.creation) {
            $item.Dispose()
            throw 'Process does not match the local measurement target'
        }
        $programs[($index+1)] = $item
    }
    Write-WitnessRecord @{ event='started'; count=$programs.Count }
    $limit = [DateTime]::UtcNow.AddMinutes(45)
    $next = [DateTime]::UtcNow.AddMinutes(1)
    while ($programs.Count -gt 0 -and [DateTime]::UtcNow -lt $limit) {
        foreach ($slot in @($programs.Keys)) {
            $item = $programs[$slot]
            if (-not $item.HasExited) { continue }
            Write-WitnessRecord @{event='exit'; slot=$slot; code=$item.ExitCode; ended=$item.ExitTime.ToUniversalTime().ToString('o')}
            $programs.Remove($slot)
            $item.Dispose()
        }
        if ([DateTime]::UtcNow -ge $next) {
            Write-WitnessRecord @{ event='heartbeat'; count=$programs.Count }
            $next = [DateTime]::UtcNow.AddMinutes(1)
        }
        if ($programs.Count -gt 0) { Start-Sleep -Seconds 2 }
    }
    Write-WitnessRecord @{event='finished'; count=$programs.Count}
    if ($programs.Count -gt 0) { throw 'Study exceeded the observation budget' }
    Write-Output 'Independent observation finished'
} finally {
    foreach ($item in $programs.Values) { $item.Dispose() }
}
