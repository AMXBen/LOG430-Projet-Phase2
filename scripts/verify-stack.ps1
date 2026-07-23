# Verifie que la stack Docker est prete avant demo / E2E
$ErrorActionPreference = "Stop"
$Base = if ($env:BASE_URL) { $env:BASE_URL } else { "http://localhost:8080" }
$failed = $false

Write-Host "=== Docker Compose ==="
docker compose ps

Write-Host ""
Write-Host "=== Healthchecks services ==="
foreach ($p in 8001..8004) {
    try {
        $r = Invoke-RestMethod -Uri "http://localhost:$p/health" -TimeoutSec 5
        Write-Host "  :$p $($r.service) -> $($r.status)"
    } catch {
        Write-Host "  :$p ERREUR" -ForegroundColor Red
        $failed = $true
    }
}

Write-Host ""
Write-Host "=== Kong gateway ==="
try {
    $plans = Invoke-RestMethod -Uri "$Base/v1/catalog/plans" -TimeoutSec 5
    Write-Host "  Kong OK - $($plans.plans.Count) forfaits"
} catch {
    Write-Host "  Kong ERREUR" -ForegroundColor Red
    $failed = $true
}

if ($failed) {
    Write-Host ""
    Write-Host "ECHEC - lancez: docker compose up -d --build" -ForegroundColor Red
    exit 1
}
Write-Host ""
Write-Host "Stack prete." -ForegroundColor Green
