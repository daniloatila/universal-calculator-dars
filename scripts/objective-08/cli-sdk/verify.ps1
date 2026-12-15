#requires -Version 7.4
# Run in a fresh PowerShell process after building the web WASM assets.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Push-Location (Resolve-Path (Join-Path $PSScriptRoot '../../..'))
try {
    . ./scripts/dev-env.ps1
    $sdk = 'artifacts/objective-08/sdk'
    $revision = 'artifacts/objective-08/revision-01'
    $evidence = 'evidence/objective-08/cli-sdk'
    New-Item -ItemType Directory -Force -Path $sdk,$revision,"$evidence/sdk" | Out-Null
    if (-not $env:PLAYWRIGHT_BROWSERS_PATH -and (Test-Path '.tooling/objective-07-browsers')) {
        $env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path '.tooling/objective-07-browsers').Path
    }
    if (Test-Path '.tooling/npm-cache') {
        $env:npm_config_cache = (Resolve-Path '.tooling/npm-cache').Path
    }
    $env:npm_config_offline = 'true'
    $env:npm_config_update_notifier = 'false'
    $cli = if ($IsWindows) { 'target/release/dars.exe' } else { 'target/release/dars' }
    cargo build --offline --locked --release -p dars-cli
    node scripts/cli-catalog.mjs
    node scripts/build-sdk.mjs > "$sdk/build.log"
    npm pack --offline --ignore-scripts --pack-destination $sdk "./$sdk/package" --json > "$sdk/tarball.json"
    node tests/verify-browser-sdk.mjs > "$revision/sdk-chrome.json"
    cargo run --offline --locked -p dars-core --example exact-proof > "$revision/rust-example.json"
    cargo doc --offline --locked -p dars-core -p dars-universal --no-deps
    # Independent consumer below compiles and exercises both actual packaged crates.
    cargo package --locked --offline --no-verify -p dars-core -p dars-universal
    python -B scripts/distribution/verify-sdk-package.py $cli
    node --experimental-strip-types scripts/objective-08/cli-sdk/catalog.mjs "$sdk/vectors.json" "$evidence/catalog.json"
    python -B scripts/objective-08/cli-sdk/rust.py "$evidence/sdk/rust.json"
    node scripts/objective-08/cli-sdk/browser.mjs "$evidence/sdk/browser.json"
    $catalog = Get-Content -Raw "$evidence/catalog.json" | ConvertFrom-Json
    $rust = Get-Content -Raw "$evidence/sdk/rust.json" | ConvertFrom-Json
    $browser = Get-Content -Raw "$evidence/sdk/browser.json" | ConvertFrom-Json
    $sdkReport = Get-Content -Raw "$evidence/sdk/verification.json" | ConvertFrom-Json
    if ($catalog.vectors_sha256 -ne $rust.vectors_sha256 -or $catalog.vectors_sha256 -ne $browser.vectors_sha256 -or
        $browser.package_sha256 -ne $sdkReport.browser.packageSha256 -or $catalog.passed -ne 191 -or
        $rust.matched_proofs -ne 191 -or $browser.proof_round_trips -ne 191) {
        throw 'The SDK verification receipts disagree.'
    }
} finally {
    Pop-Location
}
