# Architecture and threat model

This document explains why FlagSleuth is built the way it is. It is the map to
read before changing the engine or the approval path.

## Components

```mermaid
flowchart LR
  UI[React case-file UI] --> API[FastAPI]
  API --> DB[(SQLite / PostgreSQL)]
  API --> FS[Flagsmith adapter]
  FS --> APIFLAG[(Flagsmith Management API)]
  FS --> SDK[Official Python SDK, offline mode]
  API --> ENG[Deterministic engine]
  ENG --> SDK
  API --> LLM[Optional LLM adapter]
```

| Component | Responsibility | Never does |
|---|---|---|
| React UI | Present captured evidence, collect human decisions | Read Flagsmith keys or change flags |
| FastAPI | Auth, persistence, orchestration, approval gate | Trust the LLM for pass/fail |
| Flagsmith adapter | Capture environment documents, map feature-state IDs, apply approved writes | Expose keys in responses or logs |
| Deterministic engine | Reproduce, probe, minimise, prove | Write to Flagsmith |
| Optional LLM adapter | Parse bug reports, narrate verified facts | Pick flags, decide outcomes, approve changes |
| Audit log | Record who decided what, with hashes | Authorise anything |

## Why the engine is authoritative

The checkout scenario is a pure function of `(flags, identity, cart)`. The bug
report supplies context for the planner and the narration, but the pass/fail
signal always comes from the deterministic oracle. This keeps the minimal set
reproducible and makes the evidence auditable.

Experiments mutate a private copy of the captured environment document and are
evaluated by the official Flagsmith SDK with `LocalFileHandler`. No experiment
calls the Management API with a write, so probing cannot change production.

## Why approval is two-step

1. **Decision** — an admin records an approval with an explicit confirmation.
   No write happens.
2. **Apply** — a second explicit confirmation triggers a bounded transaction:
   verify expected hash → re-capture live config → reject drift → PATCH the one
   environment-default feature state → re-run the scenario → roll back if the
   scenario still fails.

Separating the steps means a compromised or accidental "approve" click cannot
itself change Flagsmith.

## Trust boundaries

| Boundary | Control |
|---|---|
| Browser → API | Bearer JWT with `iss`/`aud` validation; role checked server-side; no secrets in browser storage |
| API → Flagsmith | Management token read only from server environment; HTTPS; write only after approval |
| Bug report → engine | Treated as untrusted text; used only for planning and narration |
| LLM → report | LLM output cannot change pass/fail, minimal set, or proposal |
| Experiment → Flagsmith | Offline evaluation only; no network writes |
| Approval → write | Two confirmations, snapshot hash, drift check, feature-state ID validation, rollback |

## Security controls

- `scrypt` password hashing (`n=2^14, r=8, p=1`) with constant-time verification
  and a dummy hash for unknown emails.
- Login rate limiting per client IP; API rate limiting; both are in-process and
  documented as single-instance only.
- JWTs carry `iss` and `aud` and are validated on every request. Role
  authorization re-reads the user from the database rather than trusting the
  token's role claim.
- Security headers: `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`, and `Cache-Control: no-store`.
- Optional `ALLOWED_HOSTS` allowlist through `TrustedHostMiddleware`.
- Request body size cap (`MAX_REQUEST_BYTES`, default 1 MiB).
- Production startup refuses demo mode and weak/default JWT secrets.
- The environment API key is redacted from stored snapshots and API responses.
- Test coverage includes secret non-exposure, engineer-role enforcement,
  snapshot drift, wrong hash, rate limiting, and issuer/audience rejection.

## Known limitations

- The rate limiter is in memory. Multiple replicas need a shared store such as
  Redis; this is deliberate for a small hackathon deployment and documented.
- There is no user self-registration. Accounts are created by the seed script
  or an operator. Change the seeded password before exposing the service.
- Audit records are append-only application rows, not a cryptographic ledger.
- Only environment-default feature states are written; identity and segment
  overrides are deliberately out of scope.
- The synthetic fallback exists for local development and is clearly labelled.
  Production startup refuses it, and the apply endpoint refuses synthetic data.
