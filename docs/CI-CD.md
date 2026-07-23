# CI/CD — CanTelcoX Phase 1

## 8.1 Conteneurisation

| Exigence | Mise en oeuvre |
|----------|----------------|
| `docker compose up` | `docker-compose.yml` a la racine — `docker compose up -d --build` |
| Services + DB + cache + Gateway + observabilite | 4 microservices, Postgres, Redis, Kong, Prometheus, Grafana |
| Seed forfaits | Au demarrage de `catalog` (3 plans) |
| Healthcheck `/health` | Chaque microservice expose `GET /health` ; healthchecks dans Compose + Dockerfile |
| Dockerfile multi-stage | `services/*/Dockerfile` — stage `builder` (pip) + stage runtime `python:3.12-slim` |

## 8.2 CI — Integration continue

| Element | Detail |
|---------|--------|
| **Plateforme** | GitHub Actions |
| **Runner** | `ubuntu-latest` (heberge par GitHub) |
| **Declencheurs** | Push sur `main`/`master`, pull requests |
| **Fichier** | `.github/workflows/ci.yml` |

### Pipeline (etapes)

```
checkout → setup Python 3.12 → install deps
    → lint (compileall shared + services)
    → tests unitaires (pytest)
    → build images (docker compose build)
```

| Etape | Outil | Objectif |
|-------|-------|----------|
| Lint | `python -m compileall` | Verifier la syntaxe Python |
| Tests | `pytest tests/` | Tests domaine (fraude, calcul facturation) |
| Build | `docker compose build` | Valider que les Dockerfiles construisent |

**Artefacts** : pas de push vers un registry (Docker Hub / GHCR) en Phase 1 — les images sont construites localement ou sur la VM cible via `deploy.sh`.

**Ecarts assumes** : pas de linter formel (ruff/mypy), pas de tests E2E dans la CI (execution Docker Compose complete trop lourde pour le quota Actions gratuit ; valides localement via `scripts/e2e-happy-path.ps1`).

## 8.3 CD — Deploiement continu

| Element | Statut Phase 1 |
|---------|----------------|
| Script de deploiement | `scripts/deploy.sh` et `scripts/deploy.ps1` |
| Doc d'exploitation | `docs/EXPLOITATION.md` |
| Pipeline CD automatique | **Non implemente** |

### Pourquoi pas de CD automatique ?

- **Contexte** : projet individuel, environnement cible = VM/poste du correcteur ou local ; pas de cluster Kubernetes ni serveur de staging dedie.
- **Choix** : privilegier un deploiement **reproductible et documente** (`deploy.sh` + guide) plutot qu'un pipeline CD qui pousserait vers un registry sans cible fixe.
- **Ce qu'on aurait fait** (Phase 2) : apres merge sur `main`, GitHub Actions build + push images vers GHCR, SSH vers VM staging, `docker compose pull && up -d`.

### Deploiement actuel (manuel, reproductible)

```bash
git pull
./scripts/deploy.sh
```

Equivalent au scenario « VM fraiche » decrit par le charge de lab.
