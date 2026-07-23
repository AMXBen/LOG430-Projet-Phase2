# Deploiement CanTelcoX sur environnement Docker propre (Windows / VM)
param([switch]$Down)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if ($Down) {
    docker compose down
    exit 0
}

Write-Host "=== CanTelcoX — deploiement ==="
docker compose up -d --build

Write-Host "Attente des healthchecks..."
$ok = $false
for ($i = 0; $i -lt 24; $i++) {
    Start-Sleep -Seconds 5
    try {
        Invoke-RestMethod -Uri "http://localhost:8080/v1/catalog/plans" -TimeoutSec 3 | Out-Null
        $ok = $true
        break
    } catch { }
}

if (-not $ok) {
    Write-Host "Echec — voir: docker compose ps" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Stack operationnelle."
Write-Host "  Gateway    : http://localhost:8080"
Write-Host "  Grafana    : http://localhost:3000 (admin/admin)"
Write-Host "  Prometheus : http://localhost:9090"
docker compose ps
