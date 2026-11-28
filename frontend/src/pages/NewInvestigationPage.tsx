import {
  ArrowRight,
  Beaker,
  FileSearch,
  Loader2,
  LockKeyhole,
  Play,
  ScanSearch,
  ShieldCheck,
  Sparkles
} from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import type { Workspace } from "../types";
import { useAsync } from "../hooks/useAsync";
import {
  Callout,
  ErrorBanner,
  PageHeader,
  SectionTitle,
  StatusPill
} from "../components/ui";

const EXAMPLE_TITLE = "Premium checkout fails in India";

const EXAMPLE_REPORT =
  "Premium customers in India cannot complete checkout. The payment step returns payment_amount_mismatch. Standard customers and premium customers outside India are fine. This started after the new checkout and tax engine rollout.";

const STEPS = [
  {
    icon: FileSearch,
    title: "Capture",
    body: "Fetch the real environment document and hash it."
  },
  {
    icon: Beaker,
    title: "Reproduce",
    body: "Run the deterministic checkout against the captured flags."
  },
  {
    icon: ScanSearch,
    title: "Minimise",
    body: "Toggle flags, delta-debug, and prove the smallest set."
  },
  {
    icon: ShieldCheck,
    title: "Approve",
    body: "Prepare a low-risk fix; a human decides whether to apply it."
  }
];

export function NewInvestigationPage() {
  const navigate = useNavigate();
  const workspaceState = useAsync<Workspace>(() => api.workspace(), []);
  const workspace = workspaceState.data;

  const [title, setTitle] = useState("");
  const [bugReport, setBugReport] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const useExample = () => {
    setTitle(EXAMPLE_TITLE);
    setBugReport(EXAMPLE_REPORT);
    setError(null);
  };

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const investigation = await api.createInvestigation({
        title: title.trim(),
        bug_report: bugReport.trim()
      });
      navigate(`/investigations/${investigation.id}`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The investigation failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const valid = title.trim().length >= 3 && bugReport.trim().length >= 10;

  return (
    <div>
      <PageHeader
        kicker="New investigation / intake"
        title="Open a case."
        description="Describe the failure in plain language. FlagSleuth captures the current Flagsmith configuration, reproduces the bug, and returns the smallest failing flag set with evidence."
        actions={
          workspace && (
            <StatusPill
              status={workspace.data_source === "live" ? "connected" : workspace.data_source}
              label={
                workspace.data_source === "live"
                  ? "Live environment"
                  : workspace.data_source === "synthetic"
                    ? "Synthetic demo"
                    : "Environment unavailable"
              }
            />
          )
        }
      />

      <div className="grid gap-6 lg:grid-cols-[1.18fr_0.82fr]">
        <form onSubmit={onSubmit} className="dossier p-5 sm:p-6">
          {workspace?.demo_mode && (
            <div className="mb-5">
              <Callout tone="warn" title="Synthetic demo mode is active">
                The engine will run against a synthetic Flagsmith document. The
                investigation is real and deterministic, but no live Flagsmith
                data or write is involved. Set{" "}
                <span className="font-mono">FLAGSLEUTH_DEMO_MODE=false</span> for
                the live path.
              </Callout>
            </div>
          )}

          {workspace?.data_source === "unavailable" && (
            <div className="mb-5">
              <Callout tone="danger" title="Flagsmith is not connected">
                {workspace.message ??
                  "Configure the server-side Flagsmith credentials before running a live investigation."}
              </Callout>
            </div>
          )}

          {error && (
            <div className="mb-5">
              <ErrorBanner message={error} />
            </div>
          )}

          <div className="flex items-center justify-between gap-3">
            <span className="label-mono">Bug report</span>
            <button
              type="button"
              onClick={useExample}
              className="inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-[0.1em] text-signal underline underline-offset-4 hover:text-ink"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Use example report
            </button>
          </div>

          <label className="mt-4 block">
            <span className="label-mono">Case title</span>
            <input
              className="field mt-2"
              value={title}
              maxLength={200}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Premium checkout fails in India"
              required
            />
          </label>

          <label className="mt-4 block">
            <span className="label-mono">What is failing?</span>
            <textarea
              className="field mt-2 min-h-[220px] resize-y leading-6"
              value={bugReport}
              maxLength={5000}
              onChange={(event) => setBugReport(event.target.value)}
              placeholder="Describe the customer, the flow, the error, and when it started. Mention any flags or rollouts you suspect."
              required
            />
          </label>

          <div className="mt-2 flex items-center justify-between gap-2 font-mono text-[9px] uppercase tracking-[0.1em] text-muted">
            <span>{bugReport.trim().length} / 5000 characters</span>
            <span>The report is interpreted, not trusted as a diagnosis.</span>
          </div>

          <div className="mt-6 border-t border-ink/15 pt-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
                <LockKeyhole className="h-3.5 w-3.5 text-forest" />
                Experiments never write to Flagsmith
              </div>
              <button
                type="submit"
                className="btn-primary"
                disabled={!valid || submitting}
              >
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Running investigation
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    Run investigation
                  </>
                )}
              </button>
            </div>
            {submitting && (
              <p className="mt-3 font-mono text-[10px] leading-5 text-muted">
                Capturing the environment, reproducing the failure, and exploring
                the flag space. This usually takes a few seconds.
              </p>
            )}
          </div>
        </form>

        <aside className="space-y-5">
          <div className="dossier-sm overflow-hidden">
            <div className="border-b border-ink bg-ink px-4 py-3 text-paper">
              <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-paper/50">
                Default scenario
              </div>
              <div className="mt-1 font-display text-xl font-bold">
                Premium checkout in India
              </div>
            </div>
            <div className="space-y-3 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="label-mono">Identity</div>
                  <div className="mt-1 font-mono text-[11px]">
                    priya.premium@example.com
                  </div>
                  <div className="mt-1 font-mono text-[10px] text-muted">
                    plan=premium · country=IN · currency=INR
                  </div>
                </div>
                <StatusPill status="live" label="Deterministic" />
              </div>
              <div className="rule" />
              <div>
                <div className="label-mono">Cart</div>
                <div className="mt-2 space-y-1.5 font-mono text-[11px]">
                  <div className="flex justify-between gap-3">
                    <span>Merino travel jacket ×1</span>
                    <span>3200.00</span>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span>Packable daypack ×1</span>
                    <span>1300.00</span>
                  </div>
                  <div className="flex justify-between gap-3 border-t border-ink/15 pt-1.5 font-semibold">
                    <span>Subtotal</span>
                    <span>4500.00</span>
                  </div>
                </div>
              </div>
              <div className="rule" />
              <p className="text-[11px] leading-5 text-muted">
                The scenario is deterministic: the same flags and identity always
                produce the same checkout result. The bug report supplies context,
                not the pass/fail oracle.
              </p>
            </div>
          </div>

          <div className="dossier-sm p-4">
            <SectionTitle index="01" title="What happens next" />
            <ol className="space-y-3">
              {STEPS.map((step, index) => {
                const Icon = step.icon;
                return (
                  <li key={step.title} className="flex gap-3">
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center border border-ink bg-acid">
                      <Icon className="h-3.5 w-3.5" />
                    </div>
                    <div>
                      <div className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                        0{index + 1} / {step.title}
                      </div>
                      <p className="mt-0.5 text-[11px] leading-5 text-muted">
                        {step.body}
                      </p>
                    </div>
                  </li>
                );
              })}
            </ol>
          </div>

          <div className="border border-ink bg-acid/30 p-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-forest" />
              <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                Approval gate
              </span>
            </div>
            <p className="mt-2 text-[11px] leading-5 text-ink/75">
              The investigation can recommend a fix, but it cannot apply one. The
              approval page requires a separate, explicit confirmation before any
              Flagsmith write.
            </p>
          </div>

          <div className="flex items-center justify-between gap-2 border-t border-ink/20 pt-3 font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
            <span>Budget: 64 configurations</span>
            <span className="inline-flex items-center gap-1">
              Findings
              <ArrowRight className="h-3 w-3" />
            </span>
          </div>
        </aside>
      </div>
    </div>
  );
}
