# E2E automatise UC-01 a UC-08 via Kong (PowerShell)
$ErrorActionPreference = "Stop"
$Base = if ($env:BASE_URL) { $env:BASE_URL } else { "http://localhost:8080" }
$Email = "e2e-$(Get-Date -Format 'yyyyMMddHHmmss')@cantelcox.ca"
$Pass = "Secret123!"

function Assert-Ok($label, $cond) {
    if (-not $cond) { throw "Echec: $label" }
    Write-Host "  OK - $label"
}

Write-Host "=== UC-01 Inscription ==="
$reg = Invoke-WebRequest -UseBasicParsing -Uri "$Base/v1/customers" -Method POST -ContentType "application/json" `
  -Body (@{email=$Email;password=$Pass;first_name="E2E";last_name="Test";address="1 rue Test";id_document_ref="QC-E2E-1"} | ConvertTo-Json)
$otp = $reg.Headers["X-Dev-OTP"]
$cid = ($reg.Content | ConvertFrom-Json).id
Assert-Ok "inscription" ($cid -and $otp)
Write-Host "Customer: $cid"

Write-Host "=== UC-01 Verify ==="
$verified = Invoke-RestMethod -Uri "$Base/v1/customers/$cid/verify-identity" -Method POST -ContentType "application/json" `
  -Body (@{otp_code=$otp} | ConvertTo-Json)
Assert-Ok "profil ACTIVE" ($verified.status -eq "ACTIVE")

Write-Host "=== UC-02 Login + MFA ==="
$login = Invoke-RestMethod -Uri "$Base/v1/auth/login" -Method POST -ContentType "application/json" `
  -Body (@{email=$Email;password=$Pass} | ConvertTo-Json)
$mfaToken = $login.mfa_token
$login2 = Invoke-WebRequest -UseBasicParsing -Uri "$Base/v1/auth/login" -Method POST -ContentType "application/json" `
  -Body (@{email=$Email;password=$Pass} | ConvertTo-Json)
$mfaOtp = $login2.Headers["X-Dev-OTP"]
$token = (Invoke-RestMethod -Uri "$Base/v1/auth/mfa/verify" -Method POST -ContentType "application/json" `
  -Body (@{mfa_token=$mfaToken;otp_code=$mfaOtp} | ConvertTo-Json)).access_token
Assert-Ok "JWT" ($token.Length -gt 20)
$auth = @{Authorization="Bearer $token"}

Write-Host "=== Catalogue ==="
$plans = (Invoke-RestMethod -Uri "$Base/v1/catalog/plans").plans
$plan = $plans[0].id
$upgradePlan = $plans[1].id
Assert-Ok "forfaits seed" ($plans.Count -ge 2)

Write-Host "=== UC-03 Activation ligne ==="
$idem = [guid]::NewGuid().ToString()
$line = Invoke-RestMethod -Uri "$Base/v1/lines" -Method POST `
  -Headers (@{Authorization="Bearer $token"; "Idempotency-Key"=$idem}) -ContentType "application/json" `
  -Body (@{customer_id=$cid;plan_id=$plan} | ConvertTo-Json)
$lineId = $line.id
Assert-Ok "ligne ACTIVE" ($line.status -eq "ACTIVE")

Write-Host "=== UC-05 Changement de forfait ==="
$orderIdem = [guid]::NewGuid().ToString()
$order = Invoke-RestMethod -Uri "$Base/v1/orders" -Method POST `
  -Headers (@{Authorization="Bearer $token"; "Idempotency-Key"=$orderIdem}) -ContentType "application/json" `
  -Body (@{customer_id=$cid;plan_id=$upgradePlan;line_id=$lineId;order_type="CHANGE_PLAN"} | ConvertTo-Json)
Assert-Ok "commande COMPLETED" ($order.status -eq "COMPLETED")
$lineAfter = Invoke-RestMethod -Uri "$Base/v1/lines/$lineId" -Headers $auth
Assert-Ok "plan mis a jour" ($lineAfter.plan_id -eq $upgradePlan)
$order2 = Invoke-RestMethod -Uri "$Base/v1/orders" -Method POST `
  -Headers (@{Authorization="Bearer $token"; "Idempotency-Key"=$orderIdem}) -ContentType "application/json" `
  -Body (@{customer_id=$cid;plan_id=$upgradePlan;line_id=$lineId;order_type="CHANGE_PLAN"} | ConvertTo-Json)
Assert-Ok "idempotence commande" ($order2.id -eq $order.id)

Write-Host "=== UC-04 Seed + usage ==="
Invoke-RestMethod -Uri "$Base/v1/usage/$lineId/seed-demo" -Method POST -Headers $auth | Out-Null
$usage = Invoke-RestMethod -Uri "$Base/v1/usage/$lineId" -Headers $auth
Assert-Ok "usage consomme" ($usage.consumed.data_bytes -gt 0)

Write-Host "=== UC-08 Facturation ==="
$inv = Invoke-RestMethod -Uri "$Base/v1/billing/compute" -Method POST `
  -Headers $auth -ContentType "application/json" `
  -Body (@{line_id=$lineId;billing_cycle_id="2026-07"} | ConvertTo-Json)
Assert-Ok "facture ISSUED" ($inv.status -eq "ISSUED")
$inv2 = Invoke-RestMethod -Uri "$Base/v1/billing/compute" -Method POST `
  -Headers $auth -ContentType "application/json" `
  -Body (@{line_id=$lineId;billing_cycle_id="2026-07"} | ConvertTo-Json)
Assert-Ok "exactly-once facturation" ($inv2.id -eq $inv.id)

Write-Host "=== UC-06 Paiement ==="
$paid = Invoke-RestMethod -Uri "$Base/v1/invoices/$($inv.id)/pay" -Method POST -Headers $auth
Assert-Ok "facture PAID" ($paid.status -eq "PAID")

Write-Host "=== UC-07 Fraude ==="
$fraud = Invoke-RestMethod -Uri "$Base/v1/compliance/fraud-alerts"
Assert-Ok "scan fraude" ($null -ne $fraud.count)

Write-Host ""
Write-Host "=== E2E OK - tous les UC Must valides ==="
