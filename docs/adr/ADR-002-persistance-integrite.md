# ADR-002 — Persistance, transactions et intégrité réglementaire

| Champ | Valeur |
|-------|--------|
| **Statut** | Accepté |
| **Date** | 2026-06-23 |
| **Décideurs** | Équipe CanTelcoX (LOG430) |

## Contexte

Le secteur télécom canadien impose des garanties d'intégrité fortes (CRTC, Loi 25, LPRPDE). Le cahier des charges CanTelcoX exige explicitement :

1. **Idempotence** des prises de commande et des activations de ligne
2. **Exactly-once** des écritures de facturation
3. **Journal d'audit append-only** pour la traçabilité réglementaire
4. Persistance par service avec migrations reproductibles

## Décision

### Stratégie de persistance

- **SGBD** : PostgreSQL 16, une base par microservice (`customer_db`, `lines_db`, `catalog_db`, `billing_db`) sur une instance partagée en développement
- **ORM** : SQLAlchemy 2.0 + Alembic pour les migrations
- **Pattern** : Repository (adapter sortant) implémentant les ports définis dans `domain/`

### Idempotence (commandes & activations)

Pour `POST /v1/orders` et `POST /v1/lines`, le client **doit** fournir l'en-tête HTTP :

```
Idempotency-Key: <UUID v4>
```

Mécanisme :

1. Table `idempotency_keys` : `(key, endpoint, request_hash, response_body, status_code, created_at)` avec contrainte `UNIQUE(key, service_scope)`
2. À la réception : si la clé existe → retourner la réponse stockée (HTTP 200) sans réexécuter la logique métier
3. Sinon : exécuter dans une transaction, persister la réponse, commit

Cela couvre les doubles soumissions réseau et les retries client.

### Exactly-once (facturation)

Chaque enregistrement de facturation porte une clé métier unique :

```sql
UNIQUE (billing_cycle_id, msisdn)  -- sur la table invoices
```

Le service `usage-billing` :

1. Agrège l'usage du cycle (lecture)
2. Calcule le montant (rating)
3. Insère la facture dans une transaction ; en cas de `IntegrityError` sur la contrainte unique → retourne la facture existante (sémantique idempotente / exactly-once logique)

Les CDR sources sont dédupliqués par `cdr_id` unique si ingérés localement.

### Journal d'audit append-only

Table `audit_events` (base `audit_db` partagée) :

| Colonne | Type | Notes |
|---------|------|-------|
| id | BIGSERIAL PK | |
| event_type | VARCHAR | ex. `LINE_ACTIVATED`, `FRAUD_ALERT` |
| actor_id | VARCHAR | utilisateur ou `system` |
| resource_type | VARCHAR | `customer`, `line`, `invoice` |
| resource_id | VARCHAR | |
| payload | JSONB | données non sensibles |
| correlation_id | UUID | traçage distribué |
| created_at | TIMESTAMPTZ | DEFAULT now() |

**Règles** :

- `INSERT` uniquement — pas de `UPDATE` ni `DELETE` applicatif
- Trigger ou politique applicative interdisant la modification
- Chaque opération sensible (inscription, MFA, activation, commande, paiement, alerte fraude) émet un événement via `AuditPort`

### Transactions

- Une transaction par cas d'utilisation (unit of work)
- Rollback automatique sur exception métier
- Pas de transaction distribuée 2PC en phase 1 ; la saga activation (commande → ligne → HLR) est orchestrée avec compensation documentée en cas d'échec partiel

## Alternatives considérées

| Alternative | Raison du rejet |
|-------------|-----------------|
| MongoDB partout | Moins adapté aux contraintes UNIQUE transactionnelles (exactly-once) |
| Idempotence côté Gateway seulement | Insuffisant si le client appelle directement un service |
| Event sourcing complet | Complexité excessive pour la phase 1 |
| Audit dans chaque DB locale | Fragmente UC-07 ; base audit centralisée simplifie la détection de fraude |

## Conséquences

### Positives

- Conformité explicite CRTC / Loi 25 (traçabilité immuable)
- Idempotence testable (double POST → même réponse)
- Migrations Alembic reproductibles (`docker compose up`)

### Négatives

- Stockage des réponses idempotentes (TTL à prévoir en production)
- Audit centralisé = point de dépendance (mitigé par insert asynchrone tolérant aux pannes)

## Traçabilité cahier des charges

- Tâches 3.1, 3.2 : persistance, idempotence, exactly-once, audit
- DoD : journal append-only opérationnel
- Objectif d'apprentissage 4
