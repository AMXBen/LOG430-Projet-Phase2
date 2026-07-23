#!/usr/bin/env bash
# Deploiement CanTelcoX sur environnement Docker propre (VM / poste frais)
# Usage: ./scripts/deploy.sh [--down]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "${1:-}" == "--down" ]]; then
  echo "Arret de la stack..."
  docker compose down
  exit 0
fi

echo "=== CanTelcoX — deploiement ==="
command -v docker >/dev/null || { echo "Docker requis"; exit 1; }
docker compose version >/dev/null || { echo "Docker Compose v2 requis"; exit 1; }

echo "Build et demarrage..."
docker compose up -d --build

echo "Attente des healthchecks (max 120 s)..."
for i in $(seq 1 24); do
  unhealthy=$(docker compose ps --format json 2>/dev/null | grep -c '"Health":"unhealthy"' || true)
  starting=$(docker compose ps 2>/dev/null | grep -c "starting" || true)
  if docker compose ps 2>/dev/null | grep -q "customer-identity" && \
     curl -sf http://localhost:8080/v1/catalog/plans >/dev/null 2>&1; then
    echo ""
    echo "Stack operationnelle."
    echo "  Gateway : http://localhost:8080"
    echo "  Grafana : http://localhost:3000 (admin/admin)"
    echo "  Prometheus : http://localhost:9090"
    docker compose ps
    exit 0
  fi
  sleep 5
done

echo "Echec: healthchecks non OK — voir: docker compose ps && docker compose logs"
exit 1
