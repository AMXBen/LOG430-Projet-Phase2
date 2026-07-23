# Carte de contexte DDD — CanTelcoX

## Diagramme de contexte

```mermaid
flowchart TB
    subgraph External["Systèmes externes simulés"]
        HLR["free5GC WebConsole<br/>(HLR/HSS provisioning)"]
        UDM["free5GC UDM<br/>(Nudm_SDM)"]
        USAGE["usage-api<br/>(CDR / charging)"]
        PAY["Passerelle paiement<br/>(simulée)"]
    end

    subgraph BSS["CanTelcoX BSS"]
        GW["Kong API Gateway"]
        CI["customer-identity<br/>Clients & Identité"]
        LO["lines-orders<br/>Lignes + Commandes"]
        CAT["catalog<br/>Catalogue & Offres"]
        UB["usage-billing<br/>Usage & Facturation"]
        AUDIT[("audit_db<br/>append-only")]
    end

    USER["Abonné / PME"]

    USER --> GW
    GW --> CI
    GW --> LO
    GW --> CAT
    GW --> UB

    LO -->|"REST sync"| CI
    LO -->|"REST sync"| CAT
    LO -->|"REST sync"| UB
    UB -->|"REST sync"| LO
    UB -->|"REST sync"| CAT

    LO -.->|"ACL HlrClient"| HLR
    LO -.->|"ACL UdmClient"| UDM
    UB -.->|"ACL UsageClient"| USAGE
    UB -.->|"ACL PaymentClient"| PAY

    CI --> AUDIT
    LO --> AUDIT
    UB --> AUDIT
```

## Relations entre contextes

| Upstream | Downstream | Type de relation |
|----------|------------|------------------|
| Clients & Identité | Lignes & Commandes | Customer-Supplier (lines consomme l'identité du client) |
| Catalogue | Lignes & Commandes | Conformist (lines utilise le modèle catalogue tel quel) |
| Lignes & Commandes | Usage/Facturation | Partnership (cycle de vie ligne ↔ facturation) |
| free5GC | Lignes & Commandes | Anti-Corruption Layer (`Free5gcHlrAdapter`, `Free5gcUdmAdapter`) |
| usage-api | Usage/Facturation | Anti-Corruption Layer (`UsageApiClient`) |
| Tous | Conformité & Audit | Shared Kernel (`cantelcox_common.audit`) |

## Agrégats clés

| Agrégat | Service | Invariants |
|---------|---------|------------|
| `SubscriberProfile` | customer-identity | Email unique ; statut KYC ∈ {PENDING, ACTIVE, REJECTED} |
| `MobileLine` | lines-orders | MSISDN unique ; statut ∈ {PENDING, ACTIVE, SUSPENDED, DEACTIVATED} |
| `ProductOrder` | lines-orders | Idempotency-Key obligatoire ; référence version catalogue |
| `ProductOffering` | catalog | Code unique ; prix ≥ 0 |
| `Invoice` | usage-billing | UNIQUE(cycle_id, msisdn) — exactly-once |

## Langage ubiquitaire (extrait)

| Terme | Définition |
|-------|------------|
| MSISDN | Numéro de téléphone international (+1…) |
| IMSI | Identifiant réseau porté par la SIM |
| SUPI | `imsi-<IMSI>` — identifiant abonné 5G |
| KYC | Vérification d'identité avant activation |
| CDR | Enregistrement d'usage réseau (voix/SMS/data) |
| Idempotency-Key | Clé client garantissant une seule exécution |
