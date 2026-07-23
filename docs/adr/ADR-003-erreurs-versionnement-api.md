# ADR-003 — Stratégie d'erreurs et versionnement d'API

| Champ | Valeur |
|-------|--------|
| **Statut** | Accepté |
| **Date** | 2026-06-23 |
| **Décideurs** | Équipe CanTelcoX (LOG430) |

## Contexte

Le BSS expose une API REST publique via Kong. Le cahier exige :

- routes **versionnées** (`/v1/...`)
- **codes HTTP normalisés**
- **format d'erreur JSON unifié** sur tous les services
- documentation OpenAPI / Swagger
- gestion CORS et authentification JWT

## Décision

### Versionnement

- Préfixe URL : `/v1/` pour toutes les routes métier
- Health et métriques hors version : `/health`, `/metrics`
- Évolution future : `/v2/` en parallèle sans casser `/v1/` (dépréciation documentée)
- Kong route `/*` vers les services avec strip-path selon le service

### Format d'erreur JSON unifié

Toutes les réponses d'erreur suivent le schéma :

```json
{
  "error": {
    "code": "CUSTOMER_NOT_FOUND",
    "message": "Aucun client trouvé pour cet identifiant",
    "details": [],
    "trace_id": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": "2026-06-23T14:30:00Z"
  }
}
```

- `code` : identifiant machine stable (SCREAMING_SNAKE_CASE)
- `message` : texte lisible (français ou anglais, cohérent dans tout le projet)
- `details` : liste de violations de validation (champ, message)
- `trace_id` : `X-Request-ID` propagé par Kong et les services (corrélation logs)

Implémentation : exception hierarchy dans `cantelcox_common.errors` + handler FastAPI global.

### Mapping HTTP

| Code HTTP | Usage |
|-----------|-------|
| 200 | Succès lecture / idempotent replay |
| 201 | Ressource créée |
| 400 | Requête mal formée |
| 401 | Non authentifié |
| 403 | Authentifié mais non autorisé |
| 404 | Ressource introuvable |
| 409 | Conflit (ex. email déjà utilisé, MSISDN dupliqué) |
| 422 | Validation métier échouée |
| 429 | Rate limit (Kong) |
| 500 | Erreur interne (message générique, détails en logs) |

### Sécurité API

- Authentification : **JWT** (Bearer) émis par `customer-identity` après MFA
- MFA : OTP TOTP simulé (code à 6 chiffres, valide 5 min) pour UC-02 et opérations sensibles UC-03
- Secrets via variables d'environnement (`JWT_SECRET`, jamais en clair dans le repo)
- CORS : configuré au niveau Kong (`*` en dev, restreint en prod)
- Validation entrées : Pydantic v2 sur tous les DTO ; assainissement des chaînes

### Documentation

- OpenAPI auto-généré par FastAPI (`/docs` par service, agrégé via Kong ou liens dans README)
- Collection Postman dans `postman/`

## Alternatives considérées

| Alternative | Raison du rejet |
|-------------|-----------------|
| Versionnement par header `Accept-Version` | Moins visible, plus difficile à documenter pour un projet académique |
| RFC 7807 Problem Details seul | Valide mais moins aligné avec le gabarit du cours ; notre format reste compatible |
| Basic Auth seul | Insuffisant pour MFA exigé par UC-02 |
| Erreurs ad hoc par service | Viole le CA « erreurs normalisées JSON » |

## Conséquences

### Positives

- Expérience client cohérente via la Gateway
- Débogage facilité par `trace_id` (logs structurés JSON)
- Évolution d'API maîtrisée

### Négatives

- Overhead de mapping exceptions → codes dans chaque service (centralisé dans `cantelcox_common`)
- Maintenance de deux versions si `/v2` un jour

## Traçabilité cahier des charges

- Tâches 2.2, 4.3, 4.4, 7.2, 8.2
- DoD : erreurs normalisées, Swagger publié
