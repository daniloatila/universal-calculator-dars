# Inspect Windows provider registrations, repositories and loopback inventory only.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'

function LocalDirectory([string] $Path) {
    if (!$Path -or $Path -notmatch '^[A-Za-z]:[\\/]') { return $false }
    $drive = [System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path))
    if ($drive.DriveType -ne 'Fixed') { return $false }
    $directory = [System.IO.DirectoryInfo]::new($Path)
    while ($directory) {
        if ($directory.Exists -and ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return $false }
        $directory = $directory.Parent
    }
    return [System.IO.Directory]::Exists($Path)
}

function FileCount([string] $Path, [string] $Pattern) {
    if (!(LocalDirectory $Path)) { return 0 }
    $settings = [IO.EnumerationOptions]::new()
    $settings.RecurseSubdirectories = $true
    $settings.MaxRecursionDepth = 8
    $settings.IgnoreInaccessible = $false
    $settings.AttributesToSkip = [IO.FileAttributes]::ReparsePoint
    return @([IO.Directory]::EnumerateFiles($Path, $Pattern, $settings)).Count
}

$providers = '(?i)^(?:ollama(?: app|_llama_server)?|lms|llmster|llama-server|lm[ -]?studio)$'
$processes = @(Get-Process | Where-Object ProcessName -Match $providers)
$services = @(Get-Service | Where-Object { $_.Name -match $providers -or $_.DisplayName -match $providers })
$uninstallRoots = @('HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*')
$registrations = @(Get-ItemProperty -Path $uninstallRoots -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -match '^(Ollama|LM Studio)(?:\s+[0-9].*)?$' } |
    Select-Object DisplayName,DisplayVersion -Unique)
$registeredCommands = @(Get-Command -CommandType Application -Name ollama,lms,llama-server,llmster -ErrorAction SilentlyContinue |
    ForEach-Object { [ordered]@{ name = $_.Name; fileVersion = $_.Version.ToString() } })
$sockets = @(Get-NetTCPConnection -State Listen)
$relevant = @($sockets | Where-Object { $_.LocalPort -in 11434,1234 -or $_.OwningProcess -in $processes.Id })
$listeners = @($relevant | ForEach-Object {
    $address = [ipaddress]$_.LocalAddress
    [ordered]@{ port = $_.LocalPort; scope = if ([ipaddress]::IsLoopback($address)) {'loopback'}
        elseif ($address.Equals([ipaddress]::Any) -or $address.Equals([ipaddress]::IPv6Any)) {'wildcard'} else {'other_interface'};
        providerProcess = $_.OwningProcess -in $processes.Id }
})
$store = [Environment]::GetEnvironmentVariable('OLLAMA_MODELS')
if (!$store) { $store = Join-Path $env:USERPROFILE '.ollama/models' }
$lmStores = @("$env:USERPROFILE/.lmstudio/models","$env:USERPROFILE/.cache/lm-studio/models")
$logs = @("$env:LOCALAPPDATA/Ollama","$env:APPDATA/LM Studio/logs","$env:USERPROFILE/.lmstudio/server-logs")
$configuredEndpoint = [Environment]::GetEnvironmentVariable('OLLAMA_HOST')

$handler = [Net.Http.HttpClientHandler]::new()
$handler.UseProxy = $false
$handler.AllowAutoRedirect = $false
$client = [Net.Http.HttpClient]::new($handler)
$client.Timeout = [TimeSpan]::FromSeconds(4)
try {
    $queries = @(foreach ($provider in 'ollama','lm_studio') {
        foreach ($address in '127.0.0.1','[::1]') {
            $port,$path = if ($provider -eq 'ollama') {11434,'/api/tags'} else {1234,'/api/v1/models'}
            $uri = [uri]"http://${address}:${port}${path}"
            $response = $null
            $status = 'unavailable'
            $http = $null
            try {
                $response = $client.GetAsync($uri,[Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
                $http = [int]$response.StatusCode
                $status = switch ($http) {
                    200 {'http_success_headers_only'; break}
                    { $_ -in 401,403 } {'authentication_denied'; break}
                    { $_ -ge 300 -and $_ -lt 400 } {'redirect_not_followed'; break}
                    default {'http_error'}
                }
            } catch {
                $errorObject = $_.Exception
                while ($null -ne $errorObject) {
                    if ($errorObject -is [Net.Sockets.SocketException]) {
                        $status = $errorObject.SocketErrorCode.ToString()
                        break
                    }
                    if ($errorObject -is [OperationCanceledException]) { $status = 'timeout' }
                    $errorObject = $errorObject.InnerException
                }
            } finally { if ($response) { $response.Dispose() } }
            [ordered]@{ provider=$provider; endpoint=$uri.AbsoluteUri; result=$status; httpStatus=$http }
        }
    })
} finally { $client.Dispose() }

[ordered]@{
    measuredUtc=[DateTimeOffset]::UtcNow.ToString('o')
    source='Windows provider-specific inspection and four inventory GETs with empty bodies and no credentials'
    registeredApplications=$registrations
    executableCommands=$registeredCommands
    applicationFiles=[ordered]@{
        ollama=(Test-Path -LiteralPath "$env:LOCALAPPDATA/Programs/Ollama/ollama.exe" -PathType Leaf)
        lmStudio=(Test-Path -LiteralPath "$env:LOCALAPPDATA/Programs/LM Studio/LM Studio.exe" -PathType Leaf)
        lmStudioCli=(Test-Path -LiteralPath "$env:USERPROFILE/.lmstudio/bin/lms.exe" -PathType Leaf)
    }
    providerProcessCount=$processes.Count; providerServiceCount=$services.Count
    defaultOrProviderOwnedListeners=$listeners
    ollama=[ordered]@{ customModelDirectory=[bool]$env:OLLAMA_MODELS; modelDirectoryInspected=(LocalDirectory $store)
        manifests=(FileCount (Join-Path $store 'manifests') '*'); manifestsV2=(FileCount (Join-Path $store 'manifests-v2') '*')
        blobs=(FileCount (Join-Path $store 'blobs') '*'); customEndpointPresent=[bool]$configuredEndpoint }
    lmStudio=[ordered]@{ conventionalModelDirectoriesFound=@($lmStores | Where-Object {LocalDirectory $_}).Count
        conventionalGgufFiles=($lmStores | ForEach-Object {FileCount $_ '*.gguf'} | Measure-Object -Sum).Sum }
    providerLogFilesInKnownLocations=($logs | ForEach-Object {FileCount $_ '*.log'} | Measure-Object -Sum).Sum
    queries=$queries
    changes=[ordered]@{ vpn=$false; killSwitch=$false; networkPolicy=$false; securityPolicy=$false; installation=$false; modelDownloads=$false; serviceStarts=$false }
    scope='Conventional Windows locations, configured local Ollama model root, command path, Windows services/processes and model-provider listeners. No arbitrary ports, other drives, WSL, or unrelated caches were scanned. Logs are counted without reading their contents.'
} | ConvertTo-Json -Depth 6
