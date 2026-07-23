# Figure 3 — Scénario bout-en-bout (vue 4+1 Processus)

```mermaid
sequenceDiagram
    autonumber
    actor Abonne as Abonné
    participant Kong as Kong :8080
    participant CI as customer-identity
    participant CAT as catalog
    participant LO as lines-orders
    participant UB as usage-billing
    participant AUD as audit_db

    Note over Abonne,AUD: UC-01 Inscription & KYC
    Abonne->>Kong: POST /v1/customers
    Kong->>CI: forward
    CI->>AUD: CUSTOMER_REGISTERED
    CI-->>Abonne: 201 PENDING + OTP (dev header)

    Abonne->>Kong: POST /v1/customers/{id}/verify-identity
    Kong->>CI: forward
    CI->>AUD: IDENTITY_VERIFIED
    CI-->>Abonne: 200 ACTIVE

    Note over Abonne,AUD: UC-02 Authentification MFA
    Abonne->>Kong: POST /v1/auth/login
    Kong->>CI: forward
    CI-->>Abonne: mfa_token + OTP

    Abonne->>Kong: POST /v1/auth/mfa/verify
    Kong->>CI: forward
    CI->>AUD: LOGIN_SUCCESS
    CI-->>Abonne: JWT access_token

    Note over Abonne,AUD: Catalogue & UC-03 Activation
    Abonne->>Kong: GET /v1/catalog/plans
    Kong->>CAT: forward
    CAT-->>Abonne: liste forfaits

    Abonne->>Kong: POST /v1/lines (+ Idempotency-Key)
    Kong->>LO: forward + Bearer JWT
    LO->>CI: GET /v1/customers/{id}
    LO->>CAT: GET /v1/catalog/plans/{id}
    LO->>LO: provision HLR (simulé ou free5GC)
    LO->>AUD: LINE_ACTIVATED
    LO-->>Abonne: 201 ligne ACTIVE

    Note over Abonne,AUD: UC-04 / UC-08 / UC-06
    Abonne->>Kong: GET /v1/usage/{line_id}
    Kong->>UB: forward
    UB->>LO: GET /v1/lines/{id}
    UB-->>Abonne: usage vs forfait

    Abonne->>Kong: POST /v1/billing/compute
    Kong->>UB: forward
    UB->>AUD: INVOICE_ISSUED
    UB-->>Abonne: 201 facture

    Abonne->>Kong: POST /v1/invoices/{id}/pay
    Kong->>UB: forward
    UB->>AUD: INVOICE_PAID
    UB-->>Abonne: 200 PAID
```
