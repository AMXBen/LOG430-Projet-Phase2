# ADR-001 — Style architectural et découpage en microservices

| Champ | Valeur |
|-------|--------|
| **Statut** | Accepté |
| **Date** | 2026-06-23 |
| **Décideurs** | Équipe CanTelcoX (LOG430) |

## Contexte

CanTelcoX est un BSS télécom couvrant six contextes bornés (Clients & Identité, Lignes & Services, Commandes & Activations, Catalogue & Offres, Usage/Rating/Facturation, Conformité & Audit). Le cahier des charges exige :

- au moins **2 microservices** fonctionnels orchestrés par une API Gateway ;
- une architecture **évolutive**, alignée DDD ;
- communication **synchrone REST** en phase 1 ;
- intégration avec des systèmes externes simulés (HLR/HSS free5GC, usage-api, passerelle de paiement).

Nous devons choisir un découpage qui respecte les frontières métier sans créer de couplage cyclique, tout en restant réalisable dans le délai du projet.

## Décision

Nous adoptons une **architecture basée par services** composée de **4 microservices** Python (FastAPI), chacun structuré en **architecture hexagonale** (ports & adapters) :

| Service | Bounded context(s) | Port | Responsabilité |
|---------|-------------------|------|----------------|
| `customer-identity` | Clients & Identité | 8001 | Inscription KYC (UC-01), authentification JWT + MFA OTP (UC-02) |
| `lines-orders` | Lignes & Services + Commandes & Activations | 8002 | Activation de ligne (UC-03), prise de commande (UC-05), adapters HLR/UDM |
| `catalog` | Catalogue & Offres | 8003 | Catalogue de forfaits/options (TMF620), cache Redis |
| `usage-billing` | Usage / Rating / Facturation | 8004 | Consultation usage (UC-04), paiement (UC-06), cycle facturation (UC-08) |

La **conformité & audit** (UC-07) est implémentée comme **capacité transversale** : bibliothèque partagée `cantelcox_common` + table `audit_events` append-only, alimentée par chaque service via le port `AuditPort`.

**Communication inter-services** : REST synchrone uniquement (phase 1), toujours via URLs internes Docker ; le trafic client passe par **Kong** (API Gateway) sur le port 8080.

**Style interne par service** :

```
api/           → adapters entrants (controllers REST FastAPI)
application/   → cas d'utilisation (orchestration)
domain/        → entités, value objects, règles métier (sans dépendance framework)
infrastructure/→ adapters sortants (SQLAlchemy, httpx vers free5GC, Redis)
```

Les dépendances sont **dirigées vers l'intérieur** : `domain` ne connaît ni FastAPI ni SQLAlchemy.

## Alternatives considérées

| Alternative | Raison du rejet |
|-------------|-----------------|
| Monolithe modulaire | Ne satisfait pas l'exigence « ≥ 2 microservices conteneurisés » ni la démonstration LB/Gateway |
| 6 microservices (1 par BC) | Sur-découpage pour le délai ; orchestration et persistance multipliées sans gain pédagogique proportionnel |
| 2 microservices fusionnés | Possible mais mélange identité + facturation → couplage fort, violations DDD |
| Event-driven (Kafka) | SLA plus exigeant (P95 ≤ 250 ms) ; reporté à une phase ultérieure ; REST synchrone suffit pour les UC interactifs |

## Conséquences

### Positives

- Alignement clair BC → service, défendable en soutenance DDD
- Chaque service possède sa base PostgreSQL → isolation des données (Loi 25)
- Hexagonal permet de basculer free5GC (`HLR_ENABLED`) ou mode simulé sans toucher au domaine
- Catalogue isolé → caching Redis efficace sur endpoints read-heavy

### Négatives

- Latence additionnelle des appels inter-services (mitigée par cache + colocation Docker)
- Cohérence éventuelle à gérer (ex. commande → activation) via orchestration applicative et non transaction distribuée
- Duplication légère de code HTTP client entre services (atténuée par `cantelcox_common`)

## Traçabilité cahier des charges

- Tâche 2.1 : découpage microservices ≥ 2, style hexagonal
- Tâche 1.2 : bounded contexts mappés sur services
- Objectif d'apprentissage 1, 2, 3 (microservices, DDD, patrons)
