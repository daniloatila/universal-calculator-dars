$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'This rehearsal uses a disposable GitHub-hosted Windows runner.'
}
$out = 'artifacts/native'
$root = 'artifacts/objective-07/updater-rehearsal'
function Get-ReviewReceipt ([string]$Mode) {
    $receipts = @(Get-ChildItem -Path "$root/run-*/physical-upgrade.json" -File | Where-Object {
        (Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json).rehearsal_mode -eq $Mode
    })
    if ($receipts.Count -ne 1) { throw "Expected exactly one $Mode receipt" }
    return $receipts[0]
}
function Get-InstalledRuntime {
    $client = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    foreach ($key in @("HKLM:\SOFTWARE\WOW6432Node\$client", "HKCU:\Software\$client")) {
        $version = Get-ItemPropertyValue -LiteralPath $key -Name pv -ErrorAction SilentlyContinue
        if ($version -and [version]$version -gt [version]'0.0.0.0') { return $version }
    }
}
$env:DARS_REVIEW_HOSTED_MODE = 'package-only'
python scripts/distribution/updater-review-windows.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Copy-Item -LiteralPath (Get-ReviewReceipt $env:DARS_REVIEW_HOSTED_MODE).FullName -Destination "$out/hosted-upgrade.json"

$sessionId = (Get-Process -Id $PID).SessionId
$before = Get-InstalledRuntime
$availability = [ordered]@{
    session_id = $sessionId
    user_interactive = [Environment]::UserInteractive
    runtime_before = $before
    runtime_after = $before
    provisioned = $false
    ui_tested = $false
    status = 'unavailable-runtime-in-service-session'
}
if (-not $before -and $sessionId -gt 0 -and [Environment]::UserInteractive) {
    $bootstrap = Join-Path $env:RUNNER_TEMP 'dars-review-webview2.exe'
    $url = 'https://msedge.sf.dl.delivery.mp.microsoft.com/filestreamingservice/files/7f8d8b9e-ec50-49d5-8c71-dd24b007cb3e/MicrosoftEdgeWebview2Setup.exe'
    Invoke-WebRequest -Uri $url -OutFile $bootstrap
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $bootstrap).Hash
    $signature = Get-AuthenticodeSignature -LiteralPath $bootstrap
    if ($hash -ne '10fd2720374297d03886c70bb3ef26dcdf985d55b30ef885da05233037fa0375' -or
        $signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '(^|, )CN=Microsoft Corporation(,|$)') {
        throw 'Microsoft WebView2 bootstrapper digest or publisher verification failed'
    }
    $installer = Start-Process -FilePath $bootstrap -ArgumentList '/silent', '/install' -WindowStyle Hidden -PassThru
    if (-not $installer.WaitForExit(180000) -or $installer.ExitCode -ne 0) { throw 'WebView2 prerequisite installation failed' }
    $availability.runtime_after = Get-InstalledRuntime
    if (-not $availability.runtime_after) { throw 'Expected a registered WebView2 runtime after provisioning' }
    $availability.provisioned = $true
}
if ($availability.runtime_after) {
    $env:DARS_REVIEW_HOSTED_MODE = 'gui-diagnostic'
    python scripts/distribution/updater-review-windows.py
    $result = $LASTEXITCODE
    if ($result -eq 0) {
        Copy-Item -LiteralPath (Get-ReviewReceipt $env:DARS_REVIEW_HOSTED_MODE).FullName -Destination "$out/hosted-gui-upgrade.json"
        $availability.status = 'verified'
        $availability.ui_tested = $true
    } elseif ($result -eq 72) {
        $availability.status = 'live-process-without-debug-endpoint'
    } else { throw "The installed GUI rehearsal failed ($result)" }
}
$availability | ConvertTo-Json | Set-Content -LiteralPath "$out/hosted-webview-availability.json" -Encoding utf8
exit 0
