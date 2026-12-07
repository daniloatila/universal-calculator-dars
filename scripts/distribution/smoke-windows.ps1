param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'This lifecycle requires a disposable Windows runner' }
$folder = (Resolve-Path -LiteralPath $OutputDirectory).Path
$setup = @(Get-ChildItem -LiteralPath $folder -Filter '*-setup.exe' -File)
$msi = @(Get-ChildItem -LiteralPath $folder -Filter '*.msi' -File)
if ($setup.Count -ne 1 -or $msi.Count -ne 1) { throw 'Expected one MSI and one NSIS installer' }

function Invoke-Installer([string]$Executable, [string]$Arguments) {
    $process = Start-Process -FilePath $Executable -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    if (-not $process.WaitForExit(180000)) { throw "Installer timed out" }
    if ($process.ExitCode -ne 0) { throw "Installer exited with code $($process.ExitCode)" }
}

$install = Join-Path $env:RUNNER_TEMP ("DARS revisão " + [guid]::NewGuid())
if (Test-Path -LiteralPath $install) { throw 'Install target exists' }
Invoke-Installer $setup[0].FullName "/S /D=$install"
$binary = Get-ChildItem -LiteralPath $install -Filter '*.exe' -File | Where-Object Name -ne 'uninstall.exe'
$version = (Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot '../../apps/desktop/tauri.conf.json') | ConvertFrom-Json).version
if (@($binary).Count -ne 1 -or $binary.VersionInfo.ProductVersion -cne $version) {
    throw 'Installed payload or version is incorrect'
}
$binaryHash = (Get-FileHash -LiteralPath $binary.FullName).Hash.ToLowerInvariant()
$started = Start-Process -FilePath $binary.FullName -PassThru
try {
    Start-Sleep -Seconds 7
    $started.Refresh()
    if ($started.HasExited) { throw 'Windows app exited at startup' }
} finally {
    if (-not $started.HasExited) {
        $null = $started.CloseMainWindow()
        if (-not $started.WaitForExit(10000)) {
            # Hosted UI sessions can omit a top-level window, stop only this test process.
            $started.Kill()
            $started.WaitForExit()
        }
    }
}
$uninstall = Join-Path $install 'uninstall.exe'
Invoke-Installer $uninstall "/S _?=$install"
if (Test-Path -LiteralPath $binary.FullName) { throw 'NSIS uninstall left the payload' }

$msiFile = $msi[0].FullName
Invoke-Installer 'msiexec.exe' "/i `"$msiFile`" /qn /norestart"
Invoke-Installer 'msiexec.exe' "/fa `"$msiFile`" /qn /norestart"
Invoke-Installer 'msiexec.exe' "/x `"$msiFile`" /qn /norestart"

[ordered]@{
    schema=1
    environment='hosted Windows'
    architecture=$env:PROCESSOR_ARCHITECTURE
    nsis=@('current-user-install','unicode-path','payload-version','launch-process','uninstall')
    installed_sha256=$binaryHash
    msi=@('install','repair','uninstall')
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $folder 'smoke.json') -Encoding utf8NoBOM
