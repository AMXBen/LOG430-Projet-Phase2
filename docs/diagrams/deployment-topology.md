# Figure 4 — Topologie de déploiement (vue 4+1 Déploiement)

```mermaid
flowchart TB
    subgraph Host["Machine hôte / VM"]
        subgraph DockerCompose["docker compose"]
            Kong["Kong :8080<br/>API Gateway"]
            CI["customer-identity :8001"]
            LO["lines-orders :8002"]
            CAT["catalog :8003"]
            UB["usage-billing :8004"]
            PG[("PostgreSQL :5432<br/>customer_db · lines_db<br/>catalog_db · billing_db · audit_db")]
            Redis[("Redis")]
            Prom["Prometheus :9090"]
            Graf["Grafana :3000"]
        end
        Free5GC["free5gc-udm-min-max<br/>(optionnel, host)<br/>WebUI :5050 · usage-api :8090"]
    end

    Client["Client / Postman / k6"] --> Kong
    Kong --> CI
    Kong --> LO
    Kong --> CAT
    Kong --> UB

    CI --> PG
    LO --> PG
    CAT --> PG
    UB --> PG
    CAT --> Redis
    UB --> Redis

    LO -.->|"HLR_ENABLED=true"| Free5GC
    UB -.->|"USAGE_SOURCE=free5gc"| Free5GC

    Prom --> CI
    Prom --> LO
    Prom --> CAT
    Prom --> UB
    Graf --> Prom
```

**Légende :** lignes pleines = trafic nominal ; pointillés = intégration free5GC optionnelle.
