# Figure 5 — Structure hexagonale (exemple customer-identity)

```mermaid
flowchart TB
    subgraph AdaptersIn["Adapters entrants"]
        API["api/routes.py<br/>FastAPI REST"]
    end

    subgraph Application["Application"]
        UC1["RegisterCustomerUseCase"]
        UC2["VerifyIdentityUseCase"]
        UC3["AuthenticateUseCase"]
    end

    subgraph Domain["Domaine"]
        ENT["SubscriberProfile<br/>ProfileStatus"]
        PORTS["ports.py<br/>CustomerRepository<br/>OtpRepository"]
    end

    subgraph AdaptersOut["Adapters sortants"]
        REPO["infrastructure/repositories.py<br/>SQLAlchemy"]
        AUD["cantelcox_common.audit<br/>AuditLogger"]
    end

    API --> UC1
    API --> UC2
    API --> UC3
    UC1 --> ENT
    UC2 --> ENT
    UC3 --> ENT
    UC1 --> PORTS
    UC2 --> PORTS
    UC3 --> PORTS
    PORTS -.->|implémente| REPO
    UC1 --> AUD
    UC2 --> AUD
    UC3 --> AUD
```

**Règle :** les flèches de dépendance vont vers le domaine ; le domaine ne dépend d'aucun framework.
