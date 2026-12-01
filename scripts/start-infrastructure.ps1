param([switch]$Tracking)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if (!(Test-Path -LiteralPath .env)) {
        throw 'Copy .env.example to .env before starting the infrastructure.'
    }
    docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0) { throw 'Docker Linux engine is unavailable.' }
    if ($Tracking) {
        docker compose --profile tracking up -d --wait --wait-timeout 240
    } else {
        docker compose up -d --wait --wait-timeout 240
    }
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose did not reach readiness.' }
    docker compose --profile tracking ps
    if ($LASTEXITCODE -ne 0) { throw 'Could not read Docker Compose status.' }
} finally {
    Pop-Location
}
