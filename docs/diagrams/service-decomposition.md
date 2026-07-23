# Figure 2 — Décomposition en services (vue 4+1 Logique)

```mermaid
flowchart LR
    subgraph Gateway
        Kong["Kong API Gateway"]
    end

    subgraph Services["Microservices BSS"]
        CI["customer-identity<br/>UC-01 · UC-02"]
        LO["lines-orders<br/>UC-03 · UC-05"]
        CAT["catalog<br/>TMF620"]
        UB["usage-billing<br/>UC-04 · UC-06 · UC-08"]
    end

    subgraph Shared["Transversal"]
        AUD["audit_db<br/>append-only"]
        COM["cantelcox_common"]
    end

    Kong --> CI
    Kong --> LO
    Kong --> CAT
    Kong --> UB

    LO -->|REST| CI
    LO -->|REST| CAT
    UB -->|REST| LO
    UB -->|REST| CAT

    CI --> AUD
    LO --> AUD
    UB --> AUD
    CI --- COM
    LO --- COM
    CAT --- COM
    UB --- COM
```
