# CanTelcoX BSS — Phase 1 LOG430

Plateforme commerciale (BSS) pour opérateur mobile canadien fictif. Architecture microservices Python (FastAPI) + hexagonal.

## Services

| Service | Port direct | UC |
|---------|-------------|-----|
| customer-identity | 8001 | UC-01, UC-02 |
| lines-orders | 8002 | UC-03, UC-05 |
| catalog | 8003 | Catalogue forfaits |
| usage-billing | 8004 | UC-04, UC-06, UC-08 |
| **Kong Gateway** | **8080** | Point d'entrée public |

## Démarrage rapide (< 30 min)

### Prérequis

- Docker Desktop
- Git

### Lancer la stack

```bash
git clone https://github.com/AMXBen/LOG430-Projet-Phase1.git
cd LOG430-Projet-Phase1
./scripts/deploy.sh          # Linux / macOS / Git Bash
# ou
docker compose up -d --build   # equivalent manuel
```

Guide complet : [`docs/EXPLOITATION.md`](docs/EXPLOITATION.md) · CI/CD : [`docs/CI-CD.md`](docs/CI-CD.md)

Vérifier :

```bash
docker compose ps          # tous "healthy"
curl http://localhost:8080/v1/catalog/plans   # via Kong
```

### Scénario E2E (happy path)

```bash
# 1. Inscription (UC-01) — noter X-Dev-OTP dans les headers de réponse
curl -i -X POST http://localhost:8080/v1/customers \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@cantelcox.ca","password":"Secret123!","first_name":"Jean","last_name":"Tremblay","address":"123 rue Sainte-Catherine, Montréal","id_document_ref":"QC-DRV-123456"}'

# 2. Vérification identité (remplacer CUSTOMER_ID et OTP)
curl -X POST http://localhost:8080/v1/customers/CUSTOMER_ID/verify-identity \
  -H "Content-Type: application/json" \
  -d '{"otp_code":"123456"}'

# 3. Login + MFA (UC-02)
curl -i -X POST http://localhost:8080/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@cantelcox.ca","password":"Secret123!"}'

curl -X POST http://localhost:8080/v1/auth/mfa/verify \
  -H "Content-Type: application/json" \
  -d '{"mfa_token":"...","otp_code":"..."}'

# 4. Catalogue
curl http://localhost:8080/v1/catalog/plans

# 5. Activation ligne (UC-03) — remplacer PLAN_ID, TOKEN, UUID pour Idempotency-Key
curl -X POST http://localhost:8080/v1/lines \
  -H "Authorization: Bearer TOKEN" \
  -H "Idempotency-Key: $(uuidgen)" \
  -H "Content-Type: application/json" \
  -d '{"customer_id":"CUSTOMER_ID","plan_id":"PLAN_ID"}'

# 5b. Changement de forfait (UC-05)
curl -X POST http://localhost:8080/v1/orders \
  -H "Authorization: Bearer TOKEN" \
  -H "Idempotency-Key: $(uuidgen)" \
  -H "Content-Type: application/json" \
  -d '{"customer_id":"CUSTOMER_ID","plan_id":"UPGRADE_PLAN_ID","line_id":"LINE_ID","order_type":"CHANGE_PLAN"}'

# 6. Seed usage démo (UC-04) puis consultation
curl -X POST http://localhost:8080/v1/usage/LINE_ID/seed-demo -H "Authorization: Bearer TOKEN"
curl http://localhost:8080/v1/usage/LINE_ID -H "Authorization: Bearer TOKEN"

# 7. Facturation (UC-08)
curl -X POST http://localhost:8080/v1/billing/compute \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"line_id":"LINE_ID","billing_cycle_id":"2026-06"}'

# 8. Paiement (UC-06)
curl -X POST http://localhost:8080/v1/invoices/INVOICE_ID/pay \
  -H "Authorization: Bearer TOKEN"

# 9. Détection fraude (UC-07)
curl http://localhost:8080/v1/compliance/fraud-alerts
```

## Tests & charge

```bash
PYTHONPATH=shared pytest tests/ -q
powershell -File scripts/verify-stack.ps1          # vérifie Docker + health
powershell -File scripts/e2e-happy-path.ps1   # Windows — tous les UC
k6 run scripts/k6/catalog-load.js             # nécessite k6 installé
```

Collection Postman : `docs/postman/CanTelcoX-Phase1.postman_collection.json`

## Observabilité

| Outil | URL | Identifiants |
|-------|-----|--------------|
| Swagger (par service) | http://localhost:8001/docs | — |
| Prometheus | http://localhost:9090 | — |
| Grafana | http://localhost:3000 | admin / admin |
| Kong Admin | http://localhost:8081 | — |

## Intégration free5GC (optionnel)

Démarrer d'abord `free5gc-udm-min-max`, puis :

```bash
HLR_ENABLED=true USAGE_SOURCE=free5gc docker compose up -d
```

Voir `docs/adr/` et le dossier `free5gc-udm-min-max`.

## Documentation architecture

- [ADR-001 — Découpage services](docs/adr/ADR-001-decoupage-services-hexagonal.md)
- [ADR-002 — Persistance & intégrité](docs/adr/ADR-002-persistance-integrite.md)
- [ADR-003 — Erreurs & versionnement](docs/adr/ADR-003-erreurs-versionnement-api.md)
- [Context map DDD](docs/diagrams/context-map.md)
- Rapport : `Rapport/Gabarit_LOG430_Phase1_Architecture_v3_1.md`

## Structure

```
services/
  customer-identity/   # domain / application / infrastructure / api
  lines-orders/
  catalog/
  usage-billing/
shared/cantelcox_common/   # erreurs, audit
infra/                       # kong, prometheus, postgres
docs/adr/                    # décisions d'architecture
```
