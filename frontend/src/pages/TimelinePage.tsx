import {
  Activity,
  ArrowRight,
  Beaker,
  Check,
  ChevronRight,
  CircleDot,
  Clock,
  Filter,
  GitBranch,
  ShieldCheck,
  X
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CaseTabs } from "../components/CaseTabs";
import { CheckoutCard } from "../components/CheckoutCard";
import {
  Callout,
  EmptyState,
  ErrorBanner,
  FlagPill,
  Hash,
  LoadingState,
  PageHeader,
  ProgressBar,
  SectionTitle,
  StatusPill
} from "../components/ui";
import { useInvestigation } from "../hooks/useInvestigation";
import {
  formatDate,
  formatDuration,
  formatPercent,
  titleCase
} from "../lib/format";
import type { Experiment, InvestigationDetail } from "../types";

type ExperimentFilter = "all" | "fail" | "pass";

function sameConfig(
  left: Record<string, boolean> | undefined,
  right: Record<string, boolean> | undefined
): boolean {
  if (!left || !right) return false;
  const leftKeys = Object.keys(left).sort();
  const rightKeys = Object.keys(right).sort();
  if (leftKeys.length !== rightKeys.length) return false;
  return leftKeys.every((key, index) => key === rightKeys[index] && left[key] === right[key]);
}

function ExperimentRow({
  experiment,
  investigation
}: {
  experiment: Experiment;
  investigation: InvestigationDetail;
}) {
  const enabled = Object.entries(experiment.config)
    .filter(([, value]) => value)
    .map(([name]) => name);
  const disabledCount = Object.keys(experiment.config).length - enabled.length;
  const isBaseline = sameConfig(experiment.config, investigation.result?.baseline_config);
  const isMinimal = sameConfig(experiment.config, investigation.result?.minimal_config);

  return (
    <details className="group border-t border-ink/15 first:border-t-0">
      <summary className="flex cursor-pointer list-none flex-wrap items-center gap-2 px-4 py-3 transition hover:bg-acid/10 [&::-webkit-details-marker]:hidden">
        <span className="font-mono text-[10px] font-semibold text-muted">
          #{String(experiment.sequence).padStart(2, "0")}
        </span>
        <StatusPill status={experiment.status} />
        <span className="flex flex-wrap gap-1">
          {enabled.map((flag) => (
            <FlagPill key={flag} name={flag} enabled compact />
          ))}
          {disabledCount > 0 && (
            <span className="inline-flex items-center border border-line bg-paper px-1.5 py-0.5 font-mono text-[10px] text-muted">
              +{disabledCount} off
            </span>
          )}
        </span>
        {isBaseline && (
          <span className="border border-ink bg-ink px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-[0.1em] text-paper">
            Baseline
          </span>
        )}
        {isMinimal && (
          <span className="border border-signal bg-signal px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-[0.1em] text-white">
            Minimal
          </span>
        )}
        <span className="ml-auto flex items-center gap-3 font-mono text-[10px] text-muted">
          {experiment.checkout?.error && (
            <span className="hidden text-rust sm:inline">{experiment.checkout.error}</span>
          )}
          <span>{formatDuration(experiment.duration_ms)}</span>
          <ChevronRight className="h-3.5 w-3.5 transition group-open:rotate-90" />
        </span>
      </summary>
      <div className="grid gap-3 border-t border-ink/10 bg-paper/60 p-4 lg:grid-cols-[1.1fr_0.9fr]">
        <CheckoutCard
          title={`Experiment #${experiment.sequence}`}
          subtitle={`${experiment.repeats} repeat${experiment.repeats === 1 ? "" : "s"} · ${formatDate(experiment.created_at)}`}
          checkout={experiment.checkout}
        />
        <div className="dossier-sm p-4">
          <div className="label-mono">Resolved configuration</div>
          <div className="mt-3 grid gap-1.5 sm:grid-cols-2">
            {Object.entries(experiment.config)
              .sort(([a], [b]) => a.localeCompare(b))
              .map(([name, value]) => (
                <div
                  key={name}
                  className="flex items-center justify-between gap-2 border border-ink/10 bg-card px-2 py-1 font-mono text-[10px]"
                >
                  <span className="truncate">{name}</span>
                  <span className={value ? "font-semibold text-forest" : "text-muted"}>
                    {value ? "on" : "off"}
                  </span>
                </div>
              ))}
          </div>
          {experiment.error && (
            <div className="mt-3 border border-rust/30 bg-rust/10 p-2 font-mono text-[10px] text-rust">
              {experiment.error}
            </div>
          )}
          <div className="mt-3 grid grid-cols-2 gap-2">
            <div className="border border-ink/15 bg-card p-2">
              <div className="label-mono">Status</div>
              <div className="mt-1 font-mono text-[11px]">{titleCase(experiment.status)}</div>
            </div>
            <div className="border border-ink/15 bg-card p-2">
              <div className="label-mono">Duration</div>
              <div className="mt-1 font-mono text-[11px]">
                {formatDuration(experiment.duration_ms)}
              </div>
            </div>
          </div>
        </div>
      </div>
    </details>
  );
}

export function TimelinePage() {
  const { investigationId } = useParams<{ investigationId: string }>();
  const { data, loading, error, reload } = useInvestigation(investigationId);
  const [filter, setFilter] = useState<ExperimentFilter>("all");

  const filtered = useMemo(() => {
    if (!data) return [];
    if (filter === "all") return data.experiments;
    return data.experiments.filter((experiment) => experiment.status === filter);
  }, [data, filter]);

  if (loading && !data) {
    return <LoadingState label="Opening the case file" />;
  }

  if (error && !data) {
    return (
      <div>
        <PageHeader
          kicker="Case file / timeline"
          title="The investigation could not be loaded."
          description="The API returned an error before the case file could be read."
        />
        <ErrorBanner message={error} onRetry={() => void reload()} />
      </div>
    );
  }

  if (!data) return null;

  const result = data.result;
  const counts = {
    all: data.experiments.length,
    fail: data.experiments.filter((item) => item.status === "fail").length,
    pass: data.experiments.filter((item) => item.status === "pass").length
  };

  return (
    <div>
      <PageHeader
        kicker="Case file / timeline"
        title={data.title}
        description={data.bug_report}
        meta={
          <>
            <StatusPill status={data.status} />
            <StatusPill
              status={data.data_source === "live" ? "live" : "synthetic"}
              label={data.data_source === "live" ? "Live capture" : "Synthetic capture"}
            />
          </>
        }
        actions={
          <>
            <button
              type="button"
              className="btn-ghost"
              onClick={() => void reload()}
              disabled={loading}
            >
              <Clock className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
            <Link to={`/investigations/${data.id}/findings`} className="btn-primary">
              Read findings
              <ArrowRight className="h-4 w-4" />
            </Link>
          </>
        }
      />

      <CaseTabs investigationId={data.id} />

      <div className="dossier mb-6 flex flex-wrap items-center justify-between gap-4 px-4 py-3">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 font-mono text-[10px] text-muted">
          <span>
            <span className="uppercase tracking-[0.12em]">Target:</span>{" "}
            <span className="text-ink">
              {data.project_name} / {data.environment_name}
            </span>
          </span>
          <span>
            <span className="uppercase tracking-[0.12em]">Created:</span>{" "}
            <span className="text-ink">{formatDate(data.created_at)}</span>
          </span>
          <span>
            <span className="uppercase tracking-[0.12em]">Completed:</span>{" "}
            <span className="text-ink">{formatDate(data.completed_at)}</span>
          </span>
        </div>
        <Hash value={data.snapshot_hash} />
      </div>

      {data.error && (
        <div className="mb-6">
          <Callout tone="danger" title={`Investigation ${data.status}`}>
            {data.error}
          </Callout>
        </div>
      )}

      {data.status === "running" && (
        <div className="dossier mb-6 p-4">
          <div className="mb-2 flex items-center justify-between gap-3">
            <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-muted">
              {data.progress.message}
            </span>
            <span className="font-mono text-[10px] text-signal">
              {data.progress.percent}%
            </span>
          </div>
          <ProgressBar percent={data.progress.percent} />
        </div>
      )}

      {result && (
        <div className="mb-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="dossier-sm p-4 sm:col-span-2">
            <div className="label-mono">Minimal failing set</div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {result.minimal_set.length > 0 ? (
                result.minimal_set.map((flag) => (
                  <FlagPill key={flag} name={flag} enabled />
                ))
              ) : (
                <span className="font-mono text-sm text-muted">No flag required</span>
              )}
            </div>
            <div className="mt-2 font-mono text-[10px] text-muted">
              {result.one_minimal ? "1-minimal" : "not 1-minimal"} ·{" "}
              {result.global_minimum ? "global minimum proven" : "not proven global"}
            </div>
          </div>
          <div className="dossier-sm p-4">
            <div className="label-mono">Experiments</div>
            <div className="mt-2 font-display text-3xl font-black">
              {result.experiments_run}
            </div>
            <div className="mt-1 font-mono text-[10px] text-muted">
              {formatPercent(result.coverage)} of {result.search_space_size} configs
            </div>
          </div>
          <div className="dossier-sm p-4">
            <div className="label-mono">Search time</div>
            <div className="mt-2 font-display text-3xl font-black">
              {formatDuration(result.duration_ms)}
            </div>
            <div className="mt-1 font-mono text-[10px] text-muted">
              budget {result.budget} configs
            </div>
          </div>
        </div>
      )}

      <section className="mb-10">
        <SectionTitle
          index="01"
          title="Agent plan"
          aside={
            <span className="inline-flex items-center gap-1.5 border border-ink bg-card px-2 py-1 font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
              <GitBranch className="h-3 w-3" />
              {data.agent_plan.llm.used ? "LLM-assisted interpretation" : "Deterministic planner"}
            </span>
          }
        />
        <div className="dossier overflow-hidden">
          <div className="grid gap-0 lg:grid-cols-[1.05fr_0.95fr]">
            <div className="border-b border-ink/15 p-5 lg:border-b-0 lg:border-r">
              <div className="flex items-center gap-2">
                <Beaker className="h-4 w-4 text-signal" />
                <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                  Interpretation
                </span>
              </div>
              <p className="mt-3 text-sm leading-6 text-ink/80">
                {data.agent_plan.interpretation.summary}
              </p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                <span className="border border-ink bg-paper px-2 py-0.5 font-mono text-[9px] uppercase tracking-[0.1em] text-muted">
                  flow: {data.agent_plan.interpretation.affected_flow}
                </span>
                <span className="border border-ink bg-paper px-2 py-0.5 font-mono text-[9px] uppercase tracking-[0.1em] text-muted">
                  confidence: {data.agent_plan.interpretation.confidence}
                </span>
                {data.agent_plan.llm.used && (
                  <span className="border border-ink bg-acid px-2 py-0.5 font-mono text-[9px] uppercase tracking-[0.1em]">
                    {data.agent_plan.llm.provider} / {data.agent_plan.llm.model}
                  </span>
                )}
              </div>
              {data.agent_plan.suspected_flags.length > 0 && (
                <div className="mt-4">
                  <div className="label-mono">Flags mentioned in the report</div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {data.agent_plan.suspected_flags.map((flag) => (
                      <FlagPill
                        key={flag.name}
                        name={flag.name}
                        enabled={Boolean(flag.enabled)}
                        risk={flag.risk}
                        compact
                      />
                    ))}
                  </div>
                </div>
              )}
              <div className="mt-4 border-t border-ink/15 pt-3">
                <div className="label-mono mb-2">Engine constraints</div>
                <ul className="space-y-1.5">
                  {data.agent_plan.constraints.map((constraint) => (
                    <li
                      key={constraint}
                      className="flex items-start gap-2 text-[11px] leading-5 text-muted"
                    >
                      <ShieldCheck className="mt-0.5 h-3 w-3 shrink-0 text-forest" />
                      {constraint}
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="p-5">
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-signal" />
                <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                  Investigation steps
                </span>
              </div>
              <ol className="mt-4 space-y-0">
                {data.agent_plan.steps.map((step, index) => {
                  const Icon =
                    step.status === "completed"
                      ? Check
                      : step.status === "failed"
                        ? X
                        : CircleDot;
                  const tone =
                    step.status === "completed"
                      ? "bg-acid text-ink border-ink"
                      : step.status === "failed"
                        ? "bg-rust text-white border-rust"
                        : "bg-card text-muted border-line";
                  return (
                    <li key={step.id} className="relative flex gap-3 pb-4 last:pb-0">
                      {index < data.agent_plan.steps.length - 1 && (
                        <span className="absolute left-[11px] top-6 h-full w-px bg-ink/20" />
                      )}
                      <span
                        className={`relative z-10 flex h-6 w-6 shrink-0 items-center justify-center border ${tone}`}
                      >
                        <Icon className="h-3 w-3" />
                      </span>
                      <div className="min-w-0 pt-0.5">
                        <div className="font-mono text-[10px] font-semibold uppercase tracking-[0.08em]">
                          {step.title}
                        </div>
                        <p className="mt-1 text-[11px] leading-5 text-muted">{step.detail}</p>
                      </div>
                    </li>
                  );
                })}
              </ol>
            </div>
          </div>
        </div>
      </section>

      <section>
        <SectionTitle
          index="02"
          title="Experiment timeline"
          aside={
            <div className="flex flex-wrap items-center gap-1">
              <span className="mr-1 hidden items-center gap-1 font-mono text-[9px] uppercase tracking-[0.12em] text-muted sm:inline-flex">
                <Filter className="h-3 w-3" />
                Filter
              </span>
              {(["all", "fail", "pass"] as const).map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => setFilter(option)}
                  className={`border px-2 py-1 font-mono text-[9px] font-semibold uppercase tracking-[0.1em] transition ${
                    filter === option
                      ? "border-ink bg-ink text-paper"
                      : "border-ink/20 bg-card text-muted hover:border-ink hover:text-ink"
                  }`}
                >
                  {option} ({counts[option]})
                </button>
              ))}
            </div>
          }
        />
        {filtered.length === 0 ? (
          <EmptyState
            title="No experiments match this filter."
            description="Switch the filter or refresh the case file."
            icon={<Filter className="h-5 w-5" />}
          />
        ) : (
          <div className="dossier overflow-hidden">
            <div className="flex items-center justify-between gap-2 border-b border-ink bg-ink px-4 py-2.5 font-mono text-[9px] uppercase tracking-[0.16em] text-paper/60">
              <span>Sequence / resolved flags / outcome</span>
              <span>{filtered.length} shown</span>
            </div>
            {filtered.map((experiment) => (
              <ExperimentRow
                key={experiment.sequence}
                experiment={experiment}
                investigation={data}
              />
            ))}
          </div>
        )}
        <p className="mt-3 font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
          Expand any row to inspect the checkout trace and every resolved flag.
          Experiments are cached by configuration.
        </p>
      </section>
    </div>
  );
}
