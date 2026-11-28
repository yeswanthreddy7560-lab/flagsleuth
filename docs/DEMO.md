# FlagSleuth demo script

A 3–4 minute recording for the Toggle Wars submission. The goal is to show real Flagsmith data, a deterministic investigation, a proven minimal set, and the two-step human approval gate.

## Before recording

- [ ] `.env` contains real `FLAGSMITH_API_TOKEN` and `FLAGSMITH_SERVER_KEY`.
- [ ] `FLAGSLEUTH_DEMO_MODE=false`.
- [ ] `python scripts/verify_flagsmith.py` succeeds and prints the expected project/environment.
- [ ] `python scripts/seed_demo.py` has created the six flags and the admin account.
- [ ] The Flagsmith staging environment has `new_checkout`, `tax_engine_v2`, `premium_features`, `express_shipping`, and `fraud_check_v2` enabled; `payment_retries` disabled.
- [ ] Backend and frontend are running.
- [ ] Browser is signed in, zoom at 100%, notifications hidden.
- [ ] A previous synthetic case is **not** visible, or the workspace clearly shows a live capture.

Keep the Flagsmith dashboard open in a second tab to prove the write at the end.

## 0:00 — The problem (15 seconds)

**On screen:** the Workspace page.

**Say:**

> Feature flags are now a production control plane. When a checkout breaks, the hard question is not "is a flag involved?" It is "which combination, and what is the smallest change that fixes it?" FlagSleuth treats that like a forensic case.

Point at the target header: project, environment, snapshot hash, and the **Live connection** stamp.

## 0:20 — Capture and open a case (25 seconds)

1. Click **New investigation**.
2. Point at the **Live environment** stamp.
3. Click **Use example report**.
4. Read the title and the first sentence of the report.
5. Click **Run investigation**.

**Say:**

> The report is context. The pass/fail oracle is a deterministic checkout scenario. FlagSleuth captures the real Flagsmith environment document, hashes it, and evaluates every candidate configuration with the official Flagsmith SDK in offline mode. No experiment writes to Flagsmith.

## 0:45 — Timeline and evidence (60 seconds)

On the case page:

1. Point at the **Minimal failing set** card: `new_checkout`, `tax_engine_v2`.
2. Point at **1-minimal · global minimum proven**.
3. Point at the experiment count, coverage, and search time.
4. Open the **Agent plan** panel and read the constraint lines.
5. Expand one failing experiment. Show the checkout trace: `checkout:new`, `tax:concierge_fee_applied`, `payment:amount_mismatch`.
6. Expand one passing experiment. Show that removing either required flag removes the mismatch.

**Say:**

> The baseline reproduces the failure. Single-flag probes rule out flags that do not change the outcome. Delta debugging reduces the failing set, and because the space is small, FlagSleuth checks every smaller and equally sized subset before calling it a global minimum. If the budget were exhausted, the report would say the result is bounded, not proven.

## 1:45 — Findings (40 seconds)

1. Click **Findings**.
2. Read the headline and root cause.
3. Point at the **Evidence integrity** panel: snapshot hash, experiment count, coverage, verdict.
4. Point at **Single-flag probes** and **Ruled out**.
5. Scroll to **Recommended remediation**: `tax_engine_v2`, low risk, current `enabled = true`, proposed `enabled = false`.

**Say:**

> The engine recommends disabling `tax_engine_v2`, not `new_checkout`. Both are required to reproduce the failure, but disabling the tax engine is the narrower, lower-risk fix. The proposal is still just a proposal.

## 2:25 — Approval gate (45 seconds)

1. Click **Review approval gate**.
2. Point at the **Pending** stamp and the risk badge.
3. Read the **Why this flag**, **Expected effect**, and **Rollback** panels.
4. Type a short note: "Reviewed evidence; low-risk rollback."
5. Tick **I reviewed the evidence and authorize this proposal**.
6. Click **Approve proposal**.
7. Show that the status becomes **Approved** and the apply panel appears.

**Say:**

> Approving records a decision. It does not write to Flagsmith. The apply step is separate and requires a second confirmation.

## 3:10 — Apply and verify (40 seconds)

1. Tick **Apply tax_engine_v2 to staging**.
2. Click **Apply approved change**.
3. Wait for the result.
4. Show **Applied and verified**, the before/after snapshot hashes, and the post-approval checkout that now passes.
5. Switch to the Flagsmith dashboard and show `tax_engine_v2` disabled in staging.

**Say:**

> Before writing, the API re-captures the environment and rejects the change if the configuration drifted. After the PATCH it re-runs the same scenario. If the scenario still failed, FlagSleuth would restore the previous state automatically and record a rollback.

## 3:50 — Close (10 seconds)

**On screen:** the Workspace or the Findings page.

**Say:**

> Real Flagsmith configuration, deterministic experiments, a proven minimal set, and a human in control of every write. That is FlagSleuth.

## Fallback if the live write is unavailable

Do **not** fake the write. Instead:

1. Keep the investigation on live captured data.
2. Show the approval decision (approved, not applied).
3. Explain that the apply endpoint refuses synthetic data and requires live credentials, drift-free configuration, and an explicit confirmation.
4. Show the automated test that covers drift rejection and the apply refusal:
   `backend/tests/test_security.py` and `backend/tests/test_api.py`.

## Commands for the recording shell

```powershell
# Terminal 1
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --app-dir backend --reload

# Terminal 2
cd frontend
npm run dev
```

If you need to reset the staging flags between takes, re-run `python scripts/seed_demo.py`. It is idempotent and only aligns the six demo flags.
