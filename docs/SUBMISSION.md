# Toggle Wars submission packet

**Project:** FlagSleuth — feature-flag forensics for Flagsmith
**Track:** 02 — AI Agents and Feature Flags
**Repository:** https://github.com/yeswanthreddy7560-lab/flagsleuth
**Demo video:** [`docs/demo/flagsleuth-demo.webm`](demo/flagsleuth-demo.webm)
**Deadline:** 29 November 2026, 8:00 PM IST

## One-paragraph pitch

FlagSleuth takes a bug report plus a real Flagsmith environment, reproduces the
failure with a deterministic checkout oracle, evaluates candidate flag
configurations with the official Flagsmith Python SDK in offline mode, proves
the smallest failure-inducing flag combination, and prepares a low-risk fix.
A human must approve the fix, and a separate apply step re-captures Flagsmith,
rejects snapshot drift, writes only the approved environment-default feature
state, re-runs the scenario, and rolls back automatically if verification
fails. The LLM is limited to interpreting bug reports and narrating verified
evidence.

## How Flagsmith is used

- **Management API:** resolved project/environment, fetched the environment
  document, mapped numeric feature-state IDs, seeded demo flags, and applied
  one approved write.
- **Python SDK:** offline local evaluation of every experiment against private
  copies of the captured environment document. Experiments never write.
- **Safety:** no browser holds a key; all credentials are server-side. Writes
  require two explicit confirmations, a matching snapshot hash, and a
  drift-free live capture.
- **Verification against the published OpenAPI spec:** the feature-state PATCH
  payload `{"enabled": false}` matches
  `PatchedFeatureStateSerializerCreate`, and the project feature POST payload
  matches `ListFeature`.

## Verification performed

| Check | Result |
| --- | --- |
| Backend tests | 51 passed, 1 skipped (live credentials test) |
| Ruff | clean |
| Frontend production build | passes |
| Playwright five-page browser flow | passes |
| Mock-live HTTP test (capture → approve → apply → drift → rollback) | passes |
| `npm audit` | 0 vulnerabilities |
| `pip-audit` | no known vulnerabilities |
| GitHub Actions CI | runs on every push |

The recorded video uses `FLAGSLEUTH_DEMO_MODE=true` so no credentials or
production flags are exposed; the UI labels the data as synthetic. Live SaaS
verification requires the two Flagsmith keys described below.

## Required before submission

- [ ] All four team members are registered on the WeMakeDevs portal.
- [ ] `.env` contains real `FLAGSMITH_API_TOKEN` and `FLAGSMITH_SERVER_KEY`, with `FLAGSLEUTH_DEMO_MODE=false`.
- [ ] `python scripts/verify_flagsmith.py` prints `OK`.
- [ ] `python scripts/seed_demo.py` seeds the six flags.
- [ ] Optional: run one live investigation and approve/apply it, then record an updated video using `docs/DEMO.md`.
- [ ] Submit the repository URL and demo video URL on the hackathon portal before 8:00 PM IST.

## Setup commands

```powershell
git clone https://github.com/yeswanthreddy7560-lab/flagsleuth.git flagsleuth
cd flagsleuth
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".\backend[dev]"
Copy-Item .env.example .env
.\.venv\Scripts\python.exe .\scripts\configure_flagsmith.py
python .\scripts\verify_flagsmith.py
python .\scripts\seed_demo.py
uvicorn app.main:app --app-dir backend --reload
```

In a second shell:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Default login:
`admin@flagsleuth.local` / `flagsleuth-demo`. Change it before exposing the app.

## What I cannot do for you

I cannot fill in the WeMakeDevs submission form or obtain your Flagsmith keys
without credentials. The repository, video, README, tests, and CI are ready.
