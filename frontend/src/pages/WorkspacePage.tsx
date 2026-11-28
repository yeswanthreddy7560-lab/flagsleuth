import {
  ArrowRight,
  Database,
  KeyRound,
  Plus,
  RefreshCw,
  ShieldCheck
} from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { formatDate, formatShortDate, shortHash } from "../lib/format";
import type { InvestigationSummary, Workspace } from "../types";
import { useAsync } from "../hooks/useAsync";
import { InvestigationCard } from "../components/InvestigationCard";
import {
  Callout,
  EmptyState,
  ErrorBanner,
  Hash,
  LoadingState,
  PageHeader,
  RiskPill,
  SectionTitle,
  StatusPill
} from "../components/ui";

interface WorkspaceData {
  workspace: Workspace;
  investigations: InvestigationSummary[];
}

export function WorkspacePage() {
  const { data, loading, error, reload } = useAsync<WorkspaceData>(async () => {
    const [workspace, investigations] = await Promise.all([
      api.workspace(),
      api.listInvestigations()
    ]);
    return { workspace, investigations };
  }, []);

  if (loading && !data) {
    return <LoadingState label="Reading the environment" />;
  }

  if (error && !data) {
    return (
      <div>
        <PageHeader
          kicker="Workspace"
          title="The evidence room."
          description="Capture the environment, inspect every flag, and open a case."
        />
        <ErrorBanner message={error} onRetry={() => void reload()} />
      </div>
    );
  }

  if (!data) return null;

  const { workspace, investigations } = data;
  const enabled = workspace.flags.filter((flag) => flag.enabled).length;
  const unavailable = workspace.data_source === "unavailable";
  const sourceStatus = workspace.connected
    ? "connected"
    : workspace.data_source === "synthetic"
      ? "synthetic"
      : "unavailable";

  return (
    <div>
      <PageHeader
        kicker="Workspace / environment"
        title="The evidence room."
        description="A real snapshot of the Flagsmith environment, the flags that shape it, and every case FlagSleuth has opened."
        meta={
          <StatusPill
            status={sourceStatus}
            label={
              workspace.connected
                ? "Live connection"
                : workspace.data_source === "synthetic"
                  ? "Synthetic data"
                  : "Not connected"
            }
          />
        }
        actions={
          <>
            <button
              type="button"
              className="btn-ghost"
              onClick={() => void reload()}
              disabled={loading}
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
            <Link to="/investigations/new" className="btn-primary">
              <Plus className="h-4 w-4" />
              New investigation
            </Link>
          </>
        }
      />

      <div className="dossier mb-6 flex flex-wrap items-center justify-between gap-4 px-4 py-3">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center border border-ink bg-acid">
            <Database className="h-4 w-4" />
          </div>
          <div>
            <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted">
              Target
            </div>
            <div className="font-mono text-sm font-semibold">
              {workspace.project} / {workspace.environment}
            </div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
          <div>
            <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted">
              Snapshot
            </div>
            <div className="mt-1">
              <Hash value={workspace.document_hash} />
            </div>
          </div>
          <div>
            <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted">
              Captured
            </div>
            <div className="mt-1 font-mono text-[11px] text-ink/75">
              {formatDate(workspace.fetched_at)}
            </div>
          </div>
        </div>
      </div>

      {workspace.message && (
        <div className="mb-6">
          <Callout
            tone={unavailable ? "danger" : workspace.data_source === "synthetic" ? "warn" : "info"}
            title={
              unavailable
                ? "Live environment unavailable"
                : workspace.data_source === "synthetic"
                  ? "Synthetic demo mode"
                  : "Environment note"
            }
          >
            {workspace.message}
          </Callout>
        </div>
      )}

      {unavailable && (
        <div className="dossier mb-6 p-5">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-signal" />
            <h2 className="font-display text-xl font-bold">Connect Flagsmith</h2>
          </div>
          <ol className="mt-3 space-y-2 text-sm leading-6 text-muted">
            <li>
              <span className="font-mono text-ink">1.</span> Copy{" "}
              <span className="font-mono text-ink">.env.example</span> to{" "}
              <span className="font-mono text-ink">.env</span>.
            </li>
            <li>
              <span className="font-mono text-ink">2.</span> Add{" "}
              <span className="font-mono text-ink">FLAGSMITH_API_TOKEN</span> and{" "}
              <span className="font-mono text-ink">FLAGSMITH_SERVER_KEY</span>.
            </li>
            <li>
              <span className="font-mono text-ink">3.</span> Set{" "}
              <span className="font-mono text-ink">FLAGSLEUTH_PROJECT_NAME</span> and{" "}
              <span className="font-mono text-ink">FLAGSLEUTH_ENVIRONMENT_NAME</span>.
            </li>
            <li>
              <span className="font-mono text-ink">4.</span> Restart the API and press
              Refresh.
            </li>
          </ol>
        </div>
      )}

      <div className="mb-10 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="dossier-sm p-4">
          <div className="label-mono">Flags captured</div>
          <div className="mt-2 font-display text-4xl font-black">{workspace.flags.length}</div>
          <div className="mt-1 font-mono text-[10px] text-muted">
            environment defaults
          </div>
        </div>
        <div className="dossier-sm p-4">
          <div className="label-mono">Enabled</div>
          <div className="mt-2 font-display text-4xl font-black text-forest">
            {enabled}
            <span className="text-lg text-muted">/{workspace.flags.length}</span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-muted">live states</div>
        </div>
        <div className="dossier-sm p-4">
          <div className="label-mono">Cases opened</div>
          <div className="mt-2 font-display text-4xl font-black">
            {investigations.length}
          </div>
          <div className="mt-1 font-mono text-[10px] text-muted">
            {investigations.filter((item) => item.approval_status === "pending").length}{" "}
            awaiting approval
          </div>
        </div>
        <div className="dossier-sm p-4">
          <div className="label-mono">Engine</div>
          <div className="mt-2 font-display text-2xl font-bold leading-tight">
            Deterministic
          </div>
          <div className="mt-1 flex items-center gap-1.5 font-mono text-[10px] text-muted">
            <ShieldCheck className="h-3 w-3 text-forest" />
            human approval required
          </div>
        </div>
      </div>

      <section className="mb-10">
        <SectionTitle
          index="01"
          title="Captured flags"
          aside={
            <span className="label-mono">
              {enabled} enabled / {workspace.flags.length} total
            </span>
          }
        />
        <div className="dossier overflow-hidden">
          <div className="hidden grid-cols-[1.1fr_0.55fr_0.45fr_1.6fr] gap-4 border-b border-ink bg-ink px-4 py-2.5 font-mono text-[9px] uppercase tracking-[0.16em] text-paper/60 sm:grid">
            <span>Flag</span>
            <span>State</span>
            <span>Risk</span>
            <span>Purpose</span>
          </div>
          {workspace.flags.map((flag, index) => (
            <div
              key={flag.name}
              className={`flex flex-col gap-2 px-4 py-3 sm:grid sm:grid-cols-[1.1fr_0.55fr_0.45fr_1.6fr] sm:items-center sm:gap-4 ${
                index > 0 ? "border-t border-ink/15" : ""
              }`}
            >
              <div className="min-w-0">
                <div className="truncate font-mono text-[13px] font-semibold">
                  {flag.name}
                </div>
                <div className="mt-0.5 font-mono text-[9px] text-muted sm:hidden">
                  {flag.feature_type} · {shortHash(flag.featurestate_uuid)}
                </div>
              </div>
              <div>
                <span
                  className={`inline-flex items-center gap-1.5 border px-2 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-[0.1em] ${
                    flag.enabled
                      ? "border-forest bg-acid text-ink"
                      : "border-line bg-paper text-muted"
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 ${
                      flag.enabled ? "bg-forest" : "bg-muted/40"
                    }`}
                  />
                  {flag.enabled ? "Enabled" : "Disabled"}
                </span>
              </div>
              <div>
                <RiskPill risk={flag.risk} />
              </div>
              <p className="text-[11px] leading-5 text-muted">
                {flag.description || "No description recorded in Flagsmith."}
              </p>
            </div>
          ))}
          {workspace.flags.length === 0 && (
            <div className="p-6 text-sm text-muted">
              No flags are visible in this environment.
            </div>
          )}
        </div>
      </section>

      <section>
        <SectionTitle
          index="02"
          title="Case files"
          aside={
            <Link
              to="/investigations/new"
              className="inline-flex items-center gap-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-signal hover:text-ink"
            >
              Open a case
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          }
        />
        {investigations.length === 0 ? (
          <EmptyState
            title="No cases on the board yet."
            description="Run the first investigation to capture the environment, reproduce the failure, and produce a minimal flag set with evidence."
            icon={<Database className="h-5 w-5" />}
            action={
              <Link to="/investigations/new" className="btn-primary">
                <Plus className="h-4 w-4" />
                Start an investigation
              </Link>
            }
          />
        ) : (
          <>
            <div className="grid gap-3 md:grid-cols-2">
              {investigations.slice(0, 6).map((investigation) => (
                <InvestigationCard
                  key={investigation.id}
                  investigation={investigation}
                />
              ))}
            </div>
            {investigations.length > 6 && (
              <p className="mt-3 font-mono text-[10px] uppercase tracking-[0.12em] text-muted">
                Showing the 6 most recent of {investigations.length} cases.
              </p>
            )}
          </>
        )}
      </section>

      <div className="mt-10 flex flex-wrap items-center justify-between gap-2 border-t border-ink/20 pt-4 font-mono text-[9px] uppercase tracking-[0.14em] text-muted">
        <span>
          Last refreshed {formatShortDate(workspace.fetched_at)} ·{" "}
          {workspace.llm_configured ? "LLM narration enabled" : "deterministic narration"}
        </span>
        <span>No keys are sent to the browser</span>
      </div>
    </div>
  );
}
