# FlagSleuth

[![CI](https://github.com/yeswanthreddy7560-lab/flagsleuth/actions/workflows/ci.yml/badge.svg)](https://github.com/yeswanthreddy7560-lab/flagsleuth/actions/workflows/ci.yml)

**Feature-flag forensics for Flagsmith.** FlagSleuth takes a bug report and a real Flagsmith environment, reproduces the failure, runs controlled flag experiments, proves the smallest failure-inducing flag combination, and prepares a remediation that a human must approve before anything is written.

Built for **WeMakeDevs x Flagsmith Toggle Wars**, Track 2: AI Agents and Feature Flags.

## Demo video

[Watch the walkthrough](docs/demo/flagsleuth-demo.webm) (30 seconds). The recording runs in `FLAGSLEUTH_DEMO_MODE=true`, so no credentials or production flags are exposed; the UI labels the data as synthetic throughout. The same engine drives live mode through the verified Flagsmith Management API and Python SDK, and the non-demo write path is covered by `backend/tests/test_live_path_mock.py`. A fuller narration script is in [docs/DEMO.md](docs/DEMO.md), and the [submission packet](docs/SUBMISSION.md) contains the final checklist.

---

## The problem

A checkout can fail because of one flag, two flags interacting, or a rollout that only affects premium customers in one country. Guessing from a dashboard is slow, and disabling flags until the bug disappears is risky: you can turn off a payment control, a fraud check, or an entire checkout flow by accident.

FlagSleuth treats the incident like a case file:

1. **Capture** the real Flagsmith environment document and hash it.
2. **Reproduce** the reported failure with a deterministic scenario.
3. **Probe** each flag in isolation.
4. **Minimise** the failure to the smallest required set with delta debugging.
5. **Prove** 1-minimality and, when the search space is small enough, check every configuration.
6. **Propose** the lowest-risk remediation and require explicit human approval.
7. **Apply** only after approval, re-check for configuration drift, then re-run the scenario and roll back automatically if the fix does not verify.

The deterministic engine owns every pass/fail result. The optional LLM only parses the bug report and explains verified evidence. It never chooses the minimal set, the fix, or the outcome.

---

## Demo scenario

The bundled scenario is a premium customer in India checking out with a two-item cart:

- `new_checkout` routes the customer through the rebuilt checkout.
- `tax_engine_v2` adds a concierge fee for premium customers in India.
- The new checkout trusts the v2 total, while the payment service still validates against the legacy tax calculation.
- The result is `payment_amount_mismatch`.

With the six demo flags enabled as seeded, the baseline fails. FlagSleuth's default run reproduces the failure, evaluates 31 configurations (with caching and repeated runs), and returns:

```json
{
  "minimal_set": ["new_checkout", "tax_engine_v2"],
  "one_minimal": true,
  "global_minimum": true,
  "exhaustive": true,
  "experiments_run": 31,
  "search_space_size": 64,
  "coverage": 0.4844
}
```

The recommended fix is to disable `tax_engine_v2` — the lower-risk member of the minimal set — not `new_checkout`, which would revert the whole checkout experience. The proposal is **not applied** until a human approves it and then confirms a separate apply step.

> Exact experiment counts and timings vary with the budget, repeats, and live environment. The evidence screen reports the actual numbers for each run.

---

## Architecture

```
┌─────────────────────────────┐        ┌──────────────────────────────────┐
│ React + TypeScript UI       │        │ FastAPI                          │
│ Workspace / Timeline        │  HTTP  │ JWT auth · audit log · approvals │
│ Findings / Approval / New   │◄──────►│                                  │
└─────────────────────────────┘        │  ┌────────────────────────────┐  │
                                       │  │ Deterministic investigator │  │
┌─────────────────────────────┐        │  │ capture → reproduce → probe│  │
│ Flagsmith Management API    │◄──────►│  │ → ddmin → exhaustive proof │  │
│ projects · environments     │        │  └────────────┬───────────────┘  │
│ documents · feature states  │        │               │                  │
└─────────────────────────────┘        │  ┌────────────▼───────────────┐  │
                                       │  │ Official Flagsmith Python  │  │
┌─────────────────────────────┐        │  │ SDK, offline local eval    │  │
│ PostgreSQL (prod) / SQLite  │◄──────►│  └────────────────────────────┘  │
│ snapshots · experiments     │        │                                  │
│ approvals · audit           │        │  Optional LLM: interpretation    │
└─────────────────────────────┘        │  and narrative only              │
                                       └──────────────────────────────────┘
```

### Backend

- **FastAPI** with SQLAlchemy 2.0, Pydantic v2, JWT (HS256), and `hashlib.scrypt`.
- **Flagsmith Management API** client for projects, environments, environment documents, feature states, feature creation, and feature-state updates.
- **Official `flagsmith` Python SDK** in offline mode with `LocalFileHandler` for candidate evaluation.
- **Deterministic minimiser**: baseline reproduction, single-flag probes, ddmin, 1-minimality check, and exhaustive verification up to a configurable limit.
- **Approval state machine**: `pending → approved/rejected → applied / rolled_back / verification_failed`.
- **SQLite** by default; **PostgreSQL** for Docker/production.

### Frontend

- **React 18 + TypeScript + Vite 6 + Tailwind CSS 3.4**.
- Five product views: **Workspace**, **Timeline**, **Findings**, **Approval**, **New Investigation**.
- A "case file / paper-and-ink forensic" visual language: hard shadows, mono evidence labels, stamped verdicts, and an explicit synthetic-data warning.
- The browser never receives a Flagsmith token or server key. It only talks to the FlagSleuth API.

---

## Quick start (local, live Flagsmith)

### Prerequisites

- Python **3.13** (3.11+ supported; 3.14 is not recommended yet for SDK compatibility).
- Node.js **20+** and npm.
- A Flagsmith account with a project and environment.
- A Flagsmith **Organisation Management API token** and a **server-side SDK key**.

### 1. Clone and configure

```powershell
git clone https://github.com/yeswanthreddy7560-lab/flagsleuth.git flagsleuth
cd flagsleuth
Copy-Item .env.example .env
```

Edit `.env`:

```dotenv
FLAGSMITH_API_TOKEN=<organisation management API token>
FLAGSMITH_SERVER_KEY=<server-side SDK key>
FLAGSLEUTH_PROJECT_NAME=flagsleuth-demo
FLAGSLEUTH_ENVIRONMENT_NAME=staging
FLAGSLEUTH_DEMO_MODE=false
JWT_SECRET=<at least 32 random characters>
```

Generate a JWT secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

In Flagsmith:

1. Create a project named `flagsleuth-demo` with an environment named `staging` (or change the two names above).
2. Create an organisation API token under **Organisation Settings → API Access**.
3. Copy the **server-side SDK key** from the environment's SDK keys page.
4. Keep both keys server-side. Never put them in a frontend environment variable.

### 2. Install the backend

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".\backend[dev]"
```

macOS/Linux:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e "./backend[dev]"
```

### 3. Verify the live connection

If you have not written the two secrets yet, this prompts for them with hidden input:

```powershell
.\.venv\Scripts\python.exe .\scripts\configure_flagsmith.py
```

Then verify the connection:

```powershell
python .\scripts\verify_flagsmith.py
```

This resolves the project and environment, fetches the real environment document, prints the document hash and flag count, and confirms that numeric feature-state IDs were resolved for the approval path. It performs no writes.

### 4. Seed the demo flags and local admin

```powershell
python .\scripts\seed_demo.py
```

This creates the six demo flags if they are missing, aligns their staging states with the scenario, and creates the local admin account. It is an explicit setup command, not part of an investigation.

Default local login:

```
admin@flagsleuth.local
flagsleuth-demo
```

Change it before exposing the instance.

### 5. Run the API

```powershell
uvicorn app.main:app --app-dir backend --reload
```

API: `http://127.0.0.1:8000` · docs: `http://127.0.0.1:8000/docs`

### 6. Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The Vite dev server proxies `/api` to `http://127.0.0.1:8000`.

### 7. Investigate

1. Sign in.
2. Open **New investigation**.
3. Use the example report or write your own.
4. Run it. The investigation is synchronous and returns the completed evidence trail.
5. Inspect **Timeline** for every experiment and **Findings** for the report.
6. Open **Approval** to approve or reject the proposal.

---

## Approval, apply, and rollback

The approval flow is deliberately two-step:

1. **Decision** — an admin reviews the evidence and ticks an explicit confirmation. Approving records the decision but does **not** write to Flagsmith.
2. **Apply** — a second explicit confirmation sends the approved change. Before writing, the API:
   - requires the expected snapshot hash,
   - re-captures the live environment,
   - rejects the apply if the configuration drifted since the investigation,
   - verifies the target flag still exists and is enabled,
   - PATCHes only the environment default feature state.

After the write, FlagSleuth re-captures the environment and re-runs the same deterministic scenario. If the scenario passes, the approval becomes `applied`. If it still fails, FlagSleuth automatically restores the previous enabled state and records `rolled_back`. If the rollback itself fails, the approval becomes `verification_failed` and the audit trail says to check Flagsmith immediately.

Synthetic investigations can never be applied: the API refuses with HTTP 409. This is intentional.

Only the environment default state is written. Identity overrides and segment overrides are not modified.

---

## API

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/health` | public | Liveness and configuration flags (no secrets) |
| `POST` | `/api/auth/login` | public | Email/password login, returns JWT |
| `GET` | `/api/auth/me` | user | Current user |
| `GET` | `/api/workspace` | user | Live/synthetic environment snapshot and recent cases |
| `GET` | `/api/investigations` | user | Case index |
| `POST` | `/api/investigations` | user | Run a full investigation |
| `GET` | `/api/investigations/{id}` | user | Case detail, evidence, report, approval |
| `GET` | `/api/investigations/{id}/experiments` | user | Experiment trail |
| `POST` | `/api/investigations/{id}/approval/decision` | admin | Approve or reject |
| `POST` | `/api/investigations/{id}/approval/apply` | admin | Apply an approved change |

---

## Determinism and proof

- **Oracle:** a deterministic checkout simulation. The same flags, identity, and cart always produce the same result. The bug report supplies context, not the pass/fail oracle.
- **Evaluation:** each candidate configuration mutates a private copy of the captured environment document and is evaluated by the official Flagsmith SDK in offline mode. Experiments never write to Flagsmith.
- **Stability:** each configuration is run `EXPERIMENT_REPEATS` times (default 2). Disagreement is treated as flaky and stops the investigation instead of producing a false minimum.
- **Minimisation:** delta debugging over the enabled flags, followed by a 1-minimality check.
- **Proof:** if the search space is at most `EXHAUSTIVE_LIMIT` (default 256), every smaller subset and every equally sized subset is checked. Only then is the result reported as a proven global minimum. Otherwise the report records the limitation.
- **Budget:** `EXPERIMENT_BUDGET` (default 64) caps the number of unique configurations. If the budget is exhausted, the result is explicitly marked as bounded rather than proven.

The minimiser tests include adversarial cases for 1-minimality, global-minimum proofs, budget exhaustion, flaky scenarios, and non-reproducible baselines.

---

## Optional LLM

The investigation engine works without an LLM. If configured, the LLM is restricted to two jobs:

1. Interpret the bug report into structured clues, choosing suspected flags only from the captured environment.
2. Rewrite the deterministic report narrative from verified facts.

It cannot choose the minimal set, decide pass/fail, or change the proposed fix. If the LLM call fails, FlagSleuth falls back to deterministic narration.

```dotenv
LLM_PROVIDER=none            # none | openai | openai_compatible | anthropic
LLM_API_KEY=
LLM_MODEL=
LLM_BASE_URL=                # required for openai_compatible
```

---

## Tests

From `backend/`:

```powershell
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check .
```

The suite covers the Flagsmith client (with `respx`), snapshot hashing and redaction, the checkout oracle, SDK-based evaluation, the experiment runner, the minimiser, the API and approval flow, secret non-exposure, role enforcement, snapshot drift, and login rate limiting. A separate integration test drives the **non-demo** Management API path over real HTTP against an in-process mock, including capture, minimisation, approval, apply, drift rejection, and automatic rollback.

The live Flagsmith test is skipped unless real credentials are configured:

```powershell
$env:FLAGSLEUTH_LIVE_TEST="1"
..\.venv\Scripts\python.exe -m pytest -q -m live
```

### Browser end-to-end test

The Playwright test runs the real UI against an isolated, synthetic backend. It never reads `.env` or writes to Flagsmith.

```powershell
cd frontend
npm install
npm run e2e
```

It starts a demo-mode API on `127.0.0.1:8000` with a throwaway `e2e.db`, starts Vite on `127.0.0.1:5173`, signs in, runs the example investigation, checks the minimal set, opens the findings, and approves the proposal. It requires Google Chrome (the config uses the installed Chrome channel). Delete `e2e.db` to reset the test state.

---

## Docker

Docker Compose runs PostgreSQL, the FastAPI backend, and an nginx-served frontend.

```powershell
Copy-Item .env.example .env
# Fill in FLAGSMITH_API_TOKEN, FLAGSMITH_SERVER_KEY, and a strong JWT_SECRET.
# Set POSTGRES_PASSWORD too if you do not want the local default.

docker compose up --build -d
docker compose --profile seed run --rm seed
```

Open `http://localhost:8080`. The frontend proxies `/api` to the backend inside the Compose network.

Production guardrails:

- `ENVIRONMENT=production` is set by Compose.
- The API refuses to start if `FLAGSLEUTH_DEMO_MODE=true`.
- The API refuses to start if `JWT_SECRET` is the default or shorter than 32 characters.

Database migrations: the demo uses SQLAlchemy `create_all` at startup. Add Alembic migrations before evolving a production schema.

---

## Security model

- **Server-side secrets only.** Flagsmith tokens and server keys are read from `.env` / environment variables and never returned by the API.
- **No secrets in snapshots served to the browser.** The environment document's `api_key` is redacted before persistence, and the full document is never returned by an API response.
- **Password hashing** with `hashlib.scrypt`; JWT sessions with HS256 plus issuer/audience validation.
- **Roles:** `admin` can decide and apply; `engineer` can investigate and read. Authorization re-reads the user from the database.
- **Explicit confirmation** for both approval and apply, enforced server-side.
- **Snapshot drift check** before every write.
- **Post-write verification and automatic rollback.**
- **Audit log** for creation, completion, decisions, applies, rollbacks, and failures.
- **Security headers** (`nosniff`, `DENY`, `no-referrer`, `no-store`) and a CORS allowlist.
- **Host allowlist** via optional `ALLOWED_HOSTS`, plus a 1 MiB request body cap.
- **Rate limiting:** login is limited to 10 attempts per minute per client; the limiter is in-process and single-instance.
- **Production guard:** refuses synthetic demo mode and weak/default JWT secrets.
- **Dependency audits** for Python and npm run in CI.

The full component map, trust boundaries, and known limitations are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Not included: SSO, multi-tenant organisation isolation, a shared Redis rate limiter, and fine-grained per-project RBAC. Those are listed as next steps rather than claimed.

---

## Project layout

```
backend/
  app/
    agent/          deterministic planner, optional LLM, reporter
    api/            auth, health, workspace, investigations
    demo/           synthetic environment document and demo scenario
    engine/         checkout oracle, SDK evaluator, runner, minimiser
    flagsmith/      Management API client, snapshot and redaction
    services/       Flagsmith orchestration, investigations, audit
    config.py       settings
    db.py           SQLite/PostgreSQL engine
    main.py         FastAPI entrypoint
  tests/            unit, API, security, and live tests
frontend/
  src/
    auth/           session context
    components/     layout, case tabs, evidence cards, UI primitives
    hooks/          async data and investigation polling
    lib/            API client and formatting
    pages/          Workspace, Timeline, Findings, Approval, New
scripts/
  verify_flagsmith.py   live connection check
  seed_demo.py          local admin + Flagsmith demo flags
docs/
  DEMO.md               recording script and judge walkthrough
```

---

## Synthetic demo mode

`FLAGSLEUTH_DEMO_MODE=true` uses a schema-valid synthetic environment document. It is useful for UI development without credentials, and it is clearly labelled in the workspace, investigation, findings, and approval views. Synthetic investigations never write to Flagsmith.

Keep it `false` for the live demo and submission. The production guard refuses to start with demo mode enabled.

---

## Limitations and next steps

- Investigations run synchronously. Large environments should move to a background worker with progress streaming.
- The checkout oracle is intentionally domain-specific. The engine is generic; adapt the oracle and scenario library for other failure domains.
- The in-process rate limiter assumes a single API instance. Use Redis for horizontal scaling.
- Schema creation uses `create_all` for the hackathon. Add Alembic migrations for production.
- The approval path targets environment default states only. Segment and identity override remediation is a deliberate future extension.
- The LLM is optional and never authoritative. A fully offline run is the default.

---

## Hackathon

- **Event:** WeMakeDevs x Flagsmith Toggle Wars
- **Track:** Track 2 — AI Agents and Feature Flags
- **Team:** 4 members
- **Deadline:** 29 November 2026, 8:00 PM IST

The demo video follows [`docs/DEMO.md`](docs/DEMO.md).

---

## License

MIT. See [`LICENSE`](LICENSE).
