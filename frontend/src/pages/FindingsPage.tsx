import {
  ArrowRight,
  Check,
  Download,
  FileSearch,
  ShieldCheck,
  Sparkles
} from "lucide-react";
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
  RiskPill,
  SectionTitle,
  StatusPill
} from "../components/ui";
import { useInvestigation } from "../hooks/useInvestigation";
import { formatDuration, formatPercent, titleCase } from "../lib/format";
import type { Report } from "../types";

function downloadReport(id: string, report: Report) {
  const blob = new Blob([JSON.stringify(report, null, 2)], {
    type: "application/json"
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `flagsleuth-${id.slice(0, 8)}-evidence.json`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export function FindingsPage() {
  const { investigationId } = useParams<{ investigationId: string }>();
  const { data, loading, error, reload } = useInvestigation(investigationId);

  if (loading && !data) {
    return <LoadingState label="Reading the findings" />;
  }

  if (error && !data) {
    return (
      <div>
        <PageHeader
          kicker="Case file / findings"
          title="The findings could not be loaded."
          description="The API returned an error before the report could be read."
        />
        <ErrorBanner message={error} onRetry={() => void reload()} />
      </div>
    );
  }

  if (!data) return null;

  const report = data.report;

  return (
    <div>
      <PageHeader
        kicker="Case file / findings"
        title={report?.headline ?? "Findings are not available yet."}
        description={
          report?.summary ??
          data.progress.message ??
          "This investigation has not produced a report."
        }
        meta={
          <>
            <StatusPill status={data.status} />
            {report && (
              <span className="stamp border-forest bg-acid/60">
                {report.confidence} confidence
              </span>
            )}
          </>
        }
        actions={
          report && (
            <button
              type="button"
              className="btn-ghost"
              onClick={() => downloadReport(data.id, report)}
            >
              <Download className="h-4 w-4" />
              Export evidence
            </button>
          )
        }
      />

      <CaseTabs investigationId={data.id} />

      {data.data_source !== "live" && (
        <div className="mb-6">
          <Callout tone="warn" title="Synthetic evidence">
            These findings were produced from a synthetic Flagsmith document. The
            engine is real and deterministic, but this is not a live environment
            capture.
          </Callout>
        </div>
      )}

      {!report ? (
        <EmptyState
          title="No report on file."
          description={
            data.error ??
            "The investigation did not reach the reporting stage. Open the timeline to inspect what happened."
          }
          icon={<FileSearch className="h-5 w-5" />}
          action={
            <Link to={`/investigations/${data.id}`} className="btn-ghost">
              Open timeline
              <ArrowRight className="h-4 w-4" />
            </Link>
          }
        />
      ) : (
        <>
          <section className="mb-10">
            <div className="dossier overflow-hidden">
              <div className="grid gap-0 lg:grid-cols-[1.25fr_0.75fr]">
                <div className="p-5 sm:p-6">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="stamp rotate-0 border-forest bg-acid/50 text-forest">
                      Verified root cause
                    </span>
                    <span className="font-mono text-[9px] uppercase tracking-[0.14em] text-muted">
                      {report.narrative_source === "llm"
                        ? `narrated by ${report.llm.provider}`
                        : "deterministic narration"}
                    </span>
                  </div>
                  <h2 className="sr-only">Root cause detail</h2>
                  <p className="mt-4 text-sm leading-7 text-ink/80">{report.root_cause}</p>
                  <p className="mt-3 text-sm leading-7 text-muted">{report.summary}</p>
                  <div className="mt-5 flex flex-wrap items-center gap-3">
                    <span className="label-mono">Minimal set</span>
                    {report.minimal_set.length > 0 ? (
                      report.minimal_set.map((flag) => (
                        <FlagPill key={flag} name={flag} enabled />
                      ))
                    ) : (
                      <span className="font-mono text-[11px] text-muted">
                        no flag required
                      </span>
                    )}
                  </div>
                </div>

                <div className="border-t border-ink/15 bg-ink p-5 text-paper lg:border-l lg:border-t-0">
                  <div className="font-mono text-[9px] uppercase tracking-[0.18em] text-paper/45">
                    Evidence integrity
                  </div>
                  <div className="mt-3 space-y-3">
                    <div>
                      <div className="font-mono text-[9px] uppercase tracking-[0.14em] text-paper/40">
                        Snapshot
                      </div>
                      <div className="mt-1">
                        <Hash value={data.snapshot_hash} />
                      </div>
                    </div>
                    <div className="border-t border-paper/15 pt-3">
                      <div className="font-mono text-[9px] uppercase tracking-[0.14em] text-paper/40">
                        Search
                      </div>
                      <div className="mt-1 font-mono text-[11px] text-paper/80">
                        {report.evidence.search.experiments_run} experiments ·{" "}
                        {formatPercent(report.evidence.search.coverage)} coverage
                      </div>
                    </div>
                    <div className="border-t border-paper/15 pt-3">
                      <div className="font-mono text-[9px] uppercase tracking-[0.14em] text-paper/40">
                        Verdict
                      </div>
                      <div className="mt-1 flex flex-wrap gap-1.5">
                        <span className="border border-acid/50 bg-acid/10 px-2 py-0.5 font-mono text-[9px] uppercase tracking-[0.1em] text-acid">
                          {report.evidence.search.global_minimum
                            ? "global minimum"
                            : "not proven global"}
                        </span>
                        <span className="border border-paper/20 px-2 py-0.5 font-mono text-[9px] uppercase tracking-[0.1em] text-paper/60">
                          {report.evidence.search.one_minimal ? "1-minimal" : "not 1-minimal"}
                        </span>
                      </div>
                    </div>
                    <div className="border-t border-paper/15 pt-3 font-mono text-[9px] uppercase tracking-[0.12em] text-paper/35">
                      {report.verified_by}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <section className="mb-10">
            <SectionTitle
              index="01"
              title="Baseline vs. minimal set"
              aside={
                <span className="label-mono">
                  {formatDuration(report.evidence.search.duration_ms)} search time
                </span>
              }
            />
            <div className="grid gap-3 lg:grid-cols-2">
              <CheckoutCard
                title="Baseline / captured configuration"
                subtitle={`${Object.values(report.evidence.baseline?.config ?? {}).filter(Boolean).length} flags enabled`}
                checkout={report.evidence.baseline?.checkout ?? null}
              />
              <CheckoutCard
                title="Minimal failing configuration"
                subtitle={`${report.minimal_set.length} flags enabled`}
                checkout={report.evidence.minimal?.checkout ?? null}
              />
            </div>
          </section>

          <section className="mb-10 grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
            <div>
              <SectionTitle index="02" title="Single-flag probes" />
              <div className="dossier overflow-hidden">
                <div className="grid grid-cols-[1.2fr_0.7fr_0.8fr] gap-2 border-b border-ink bg-ink px-3 py-2 font-mono text-[9px] uppercase tracking-[0.12em] text-paper/60">
                  <span>Flag</span>
                  <span>Probe</span>
                  <span>Effect</span>
                </div>
                {report.evidence.single_flag_effects.map((effect) => (
                  <div
                    key={effect.flag}
                    className="grid grid-cols-[1.2fr_0.7fr_0.8fr] items-center gap-2 border-t border-ink/10 px-3 py-2.5 font-mono text-[10px]"
                  >
                    <span className="truncate">{effect.flag}</span>
                    <span className="text-muted">{effect.action}</span>
                    <span
                      className={
                        effect.fixes_failure
                          ? "font-semibold text-forest"
                          : "text-muted"
                      }
                    >
                      {effect.fixes_failure ? "removes failure" : "no change"}
                    </span>
                  </div>
                ))}
                {report.evidence.single_flag_effects.length === 0 && (
                  <div className="p-4 text-sm text-muted">
                    No single-flag probes were recorded.
                  </div>
                )}
              </div>
              <p className="mt-2 text-[11px] leading-5 text-muted">
                A probe toggles exactly one flag from the captured baseline. A flag
                that removes the failure alone is not necessarily the whole story:
                the minimal set captures the required interaction.
              </p>
            </div>

            <div>
              <SectionTitle index="03" title="Ruled out" />
              <div className="dossier p-4">
                <div className="flex flex-wrap gap-1.5">
                  {report.ruled_out.length > 0 ? (
                    report.ruled_out.map((flag) => (
                      <span
                        key={flag}
                        className="inline-flex items-center gap-1.5 border border-line bg-paper px-2 py-1 font-mono text-[10px] text-muted line-through"
                      >
                        <Check className="h-3 w-3 text-forest" />
                        {flag}
                      </span>
                    ))
                  ) : (
                    <span className="text-sm text-muted">Nothing was ruled out.</span>
                  )}
                </div>
                <div className="mt-4 border-t border-ink/15 pt-3">
                  <div className="label-mono mb-2">Search coverage</div>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="border border-ink/15 bg-card p-2">
                      <div className="label-mono">Experiments</div>
                      <div className="mt-1 font-display text-xl font-bold">
                        {report.evidence.search.experiments_run}
                      </div>
                    </div>
                    <div className="border border-ink/15 bg-card p-2">
                      <div className="label-mono">Space</div>
                      <div className="mt-1 font-display text-xl font-bold">
                        {report.evidence.search.search_space_size}
                      </div>
                    </div>
                    <div className="border border-ink/15 bg-card p-2">
                      <div className="label-mono">Coverage</div>
                      <div className="mt-1 font-display text-xl font-bold">
                        {formatPercent(report.evidence.search.coverage)}
                      </div>
                    </div>
                    <div className="border border-ink/15 bg-card p-2">
                      <div className="label-mono">Proof</div>
                      <div className="mt-1 font-mono text-[11px] font-semibold">
                        {report.evidence.search.exhaustive ? "exhaustive" : "bounded"}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <section className="mb-10">
            <SectionTitle
              index="04"
              title="Recommended remediation"
              aside={<RiskPill risk={report.remediation.risk} />}
            />
            <div className="dossier overflow-hidden">
              <div className="grid gap-0 lg:grid-cols-[1.1fr_0.9fr]">
                <div className="p-5">
                  <div className="label-mono">Proposed action</div>
                  <div className="mt-2 flex flex-wrap items-center gap-3">
                    <span className="font-display text-3xl font-black">
                      {report.remediation.flag ?? "No change"}
                    </span>
                    <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-muted">
                      {titleCase(report.remediation.action)}
                    </span>
                  </div>
                  <p className="mt-3 text-sm leading-6 text-ink/75">
                    {report.remediation.why_this_flag}
                  </p>
                  <p className="mt-2 text-[11px] leading-5 text-muted">
                    {report.remediation.expected_effect}
                  </p>
                  <div className="mt-4 grid gap-2 sm:grid-cols-2">
                    <div className="border border-ink/15 bg-card p-3">
                      <div className="label-mono">Current</div>
                      <div className="mt-1 font-mono text-sm">
                        {report.remediation.current_enabled ? "enabled = true" : "enabled = false"}
                      </div>
                    </div>
                    <div className="border border-signal/40 bg-signal/5 p-3">
                      <div className="label-mono">Proposed</div>
                      <div className="mt-1 font-mono text-sm text-signal">
                        {report.remediation.proposed_enabled ? "enabled = true" : "enabled = false"}
                      </div>
                    </div>
                  </div>
                </div>
                <div className="border-t border-ink/15 bg-paper/60 p-5 lg:border-l lg:border-t-0">
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-forest" />
                    <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                      Human approval required
                    </span>
                  </div>
                  <p className="mt-2 text-[11px] leading-5 text-muted">
                    {report.remediation.scope} The proposal is not written to
                    Flagsmith until an approver confirms it and applies it.
                  </p>
                  <div className="mt-3 border border-ink/15 bg-card p-3">
                    <div className="label-mono">Rollback</div>
                    <p className="mt-1 text-[11px] leading-5 text-ink/75">
                      {report.remediation.rollback}
                    </p>
                  </div>
                  <Link
                    to={`/investigations/${data.id}/approval`}
                    className="btn-primary mt-4 w-full"
                  >
                    Review approval gate
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </div>
            </div>
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <div>
              <SectionTitle index="05" title="Limitations" />
              {report.limitations.length === 0 ? (
                <div className="dossier-sm flex items-start gap-2 p-4">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-forest" />
                  <p className="text-sm leading-6 text-ink/75">
                    No limitations were recorded. The search space was small enough
                    for exhaustive verification, and every experiment was stable.
                  </p>
                </div>
              ) : (
                <div className="space-y-2">
                  {report.limitations.map((limitation) => (
                    <Callout key={limitation} tone="warn" title="Recorded limitation">
                      {limitation}
                    </Callout>
                  ))}
                </div>
              )}
            </div>
            <div>
              <SectionTitle index="06" title="Narration" />
              <div className="dossier-sm p-4">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-signal" />
                  <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                    {report.narrative_source === "llm"
                      ? "LLM-assisted explanation"
                      : "Deterministic explanation"}
                  </span>
                </div>
                <p className="mt-2 text-[11px] leading-5 text-muted">
                  {report.narrative_source === "llm"
                    ? "The narrative was written by the configured LLM from verified facts. The engine remains the sole source of pass/fail results, the minimal set, and the proposed fix."
                    : "No LLM was used. The narrative was generated deterministically from the captured configuration and the experiment results."}
                </p>
                <div className="mt-3 border-t border-ink/15 pt-2 font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
                  {report.data_source} data · {report.evidence.search.experiments_run}{" "}
                  experiments · {report.confidence} confidence
                </div>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
