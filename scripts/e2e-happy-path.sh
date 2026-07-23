#!/usr/bin/env bash
# Scénario E2E automatisé UC-01 → UC-08 via Kong
set -euo pipefail

BASE="${BASE_URL:-http://localhost:8080}"
EMAIL="e2e-$(date +%s)@cantelcox.ca"
PASS="Secret123!"

echo "=== UC-01 Inscription ==="
REG=$(curl -s -i -X POST "$BASE/v1/customers" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\",\"first_name\":\"E2E\",\"last_name\":\"Test\",\"address\":\"1 rue Test, Montréal\",\"id_document_ref\":\"QC-E2E-1\"}")
OTP=$(echo "$REG" | grep -i "X-Dev-OTP" | awk '{print $2}' | tr -d '\r')
CID=$(echo "$REG" | tail -1 | python -c "import sys,json; print(json.load(sys.stdin)['id'])")
echo "Customer: $CID"

echo "=== UC-01 Verify ==="
curl -s -X POST "$BASE/v1/customers/$CID/verify-identity" \
  -H "Content-Type: application/json" -d "{\"otp_code\":\"$OTP\"}" > /dev/null

echo "=== UC-02 Login + MFA ==="
LOGIN=$(curl -s -X POST "$BASE/v1/auth/login" \
  -H "Content-Type: application/json" -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")
MFA_TOKEN=$(echo "$LOGIN" | python -c "import sys,json; print(json.load(sys.stdin)['mfa_token'])")
MFA_OTP=$(curl -s -i -X POST "$BASE/v1/auth/login" \
  -H "Content-Type: application/json" -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}" | grep -i "X-Dev-OTP" | awk '{print $2}' | tr -d '\r')
TOKEN=$(curl -s -X POST "$BASE/v1/auth/mfa/verify" \
  -H "Content-Type: application/json" \
  -d "{\"mfa_token\":\"$MFA_TOKEN\",\"otp_code\":\"$MFA_OTP\"}" | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

echo "=== Catalogue ==="
PLANS=$(curl -s "$BASE/v1/catalog/plans")
PLAN=$(echo "$PLANS" | python -c "import sys,json; print(json.load(sys.stdin)['plans'][0]['id'])")
UPGRADE=$(echo "$PLANS" | python -c "import sys,json; print(json.load(sys.stdin)['plans'][1]['id'])")

echo "=== UC-03 Activation ligne ==="
IDEM="e2e-line-$(uuidgen 2>/dev/null || echo $RANDOM)"
LINE=$(curl -s -X POST "$BASE/v1/lines" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: $IDEM" \
  -H "Content-Type: application/json" \
  -d "{\"customer_id\":\"$CID\",\"plan_id\":\"$PLAN\"}")
LINE_ID=$(echo "$LINE" | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

echo "=== UC-05 Changement de forfait ==="
ORDER_IDEM="e2e-order-$(uuidgen 2>/dev/null || echo $RANDOM)"
curl -s -X POST "$BASE/v1/orders" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: $ORDER_IDEM" \
  -H "Content-Type: application/json" \
  -d "{\"customer_id\":\"$CID\",\"plan_id\":\"$UPGRADE\",\"line_id\":\"$LINE_ID\",\"order_type\":\"CHANGE_PLAN\"}" > /dev/null

echo "=== UC-04 Seed + usage ==="
curl -s -X POST "$BASE/v1/usage/$LINE_ID/seed-demo" -H "Authorization: Bearer $TOKEN" > /dev/null
curl -s "$BASE/v1/usage/$LINE_ID" -H "Authorization: Bearer $TOKEN" | head -c 200
echo

echo "=== UC-08 Facturation ==="
INV=$(curl -s -X POST "$BASE/v1/billing/compute" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"line_id\":\"$LINE_ID\",\"billing_cycle_id\":\"2026-07\"}")
INV_ID=$(echo "$INV" | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

echo "=== UC-06 Paiement ==="
curl -s -X POST "$BASE/v1/invoices/$INV_ID/pay" -H "Authorization: Bearer $TOKEN"
echo

echo "=== UC-07 Fraude ==="
curl -s "$BASE/v1/compliance/fraud-alerts"
echo
echo "=== E2E OK ==="
