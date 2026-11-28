import {
  ArrowRight,
  Check,
  FileCheck2,
  Loader2,
  LockKeyhole,
  RotateCcw,
  ShieldCheck,
  ShieldX,
  X
} from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { CaseTabs } from "../components/CaseTabs";
import { CheckoutCard } from "../components/CheckoutCard";
import {
  Callout,
  ConfirmCheckbox,
  EmptyState,
  ErrorBanner,
  Hash,
  LoadingState,
  PageHeader,
  RiskPill,
  SectionTitle,
  StatusPill
} from "../components/ui";
import { useInvestigation } from "../hooks/useInvestigation";
import { api } from "../lib/api";
import { formatDate, titleCase } from "../lib/format";

type BusyAction = "approve" | "reject" | "apply" | null;

export function ApprovalPage() {
  const { investigationId } = useParams<{ investigationId: string }>();
  const { user } = useAuth();
  const { data, loading, error, reload, setData } =
    useInvestigation(investigationId);

  const [note, setNote] = useState("");
  const [approveConfirmed, setApproveConfirmed] = useState(false);
  const [applyConfirmed, setApplyConfirmed] = useState(false);
  const [busy, setBusy] = useState<BusyAction>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  if (loading && !data) {
    return <LoadingState label="Reading the approval gate" />;
  }

  if (error && !data) {
    return (
      <div>
        <PageHeader
          kicker="Case file / approval gate"
          title="The approval could not be loaded."
          description="The API returned an error before the proposal could be read."
        />
        <ErrorBanner message={error} onRetry={() => void reload()} />
      </div>
    );
  }

  if (!data) return null;

  const approval = data.approval;
  const isApprover = user?.role === "admin";
  const busyLabel = busy === "apply" ? "Applying change" : "Recording decision";

  const decide = async (decision: "approve" | "reject") => {
    if (!approval) return;
    if (decision === "approve" && !approveConfirmed) {
      setActionError("Tick the confirmation box before approving this change.");
      return;
    }
    setBusy(decision);
    setActionError(null);
    setSuccess(null);
    try {
      const updated = await api.decideApproval(
        data.id,
        decision,
        note.trim(),
        decision === "approve"
      );
      setData(updated);
      setApproveConfirmed(false);
      setSuccess(
        decision === "approve"
          ? "Proposal approved. The change is still not applied; use the apply step when you are ready."
          : "Proposal rejected. No Flagsmith write will be attempted."
      );
    } catch (caught) {
      setActionError(
        caught instanceof Error ? caught.message : "The decision could not be recorded."
      );
    } finally {
      setBusy(null);
    }
  };

  const apply = async () => {
    if (!approval || !data.snapshot_hash) return;
    if (!applyConfirmed) {
      setActionError("Tick the apply confirmation before writing to Flagsmith.");
      return;
    }
    setBusy("apply");
    setActionError(null);
    setSuccess(null);
    try {
      const response = await api.applyApproval(
        data.id,
        data.snapshot_hash,
        true
      );
      setSuccess(response.message);
      setApplyConfirmed(false);
      await reload();
    } catch (caught) {
      setActionError(
        caught instanceof Error ? caught.message : "The change could not be applied."
      );
    } finally {
      setBusy(null);
    }
  };

  return (
    <div>
      <PageHeader
        kicker="Case file / approval gate"
        title="A human decides."
        description="The engine has produced a recommendation and the evidence behind it. Nothing is written to Flagsmith until an approver confirms the change and applies it."
        meta={
          approval ? (
            <>
              <StatusPill status={approval.status} />
              <RiskPill risk={approval.risk} />
            </>
          ) : undefined
        }
        actions={
          <Link to={`/investigations/${data.id}/findings`} className="btn-ghost">
            Back to findings
            <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      <CaseTabs investigationId={data.id} />

      {!approval ? (
        <EmptyState
          title="No approval request."
          description={
            data.error ??
            "This investigation did not produce a flag-level remediation. There is nothing to approve."
          }
          icon={<ShieldCheck className="h-5 w-5" />}
          action={
            <Link to={`/investigations/${data.id}/findings`} className="btn-ghost">
              Read the findings
              <ArrowRight className="h-4 w-4" />
            </Link>
          }
        />
      ) : (
        <>
          {actionError && (
            <div className="mb-4">
              <ErrorBanner message={actionError} />
            </div>
          )}
          {success && (
            <div className="mb-4">
              <Callout tone="success" title="Recorded">
                {success}
              </Callout>
            </div>
          )}
          {!isApprover && (
            <div className="mb-4">
              <Callout tone="warn" title="Approver role required">
                You can review this case, but only an admin can approve or apply a
                change. Signed in as <span className="font-mono">{user?.role}</span>.
              </Callout>
            </div>
          )}

          <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border border-ink bg-card px-4 py-3 shadow-hardSm">
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 font-mono text-[10px] text-muted">
              <span>
                <span className="uppercase tracking-[0.12em]">Requested:</span>{" "}
                <span className="text-ink">{formatDate(approval.created_at)}</span>
              </span>
              <span>
                <span className="uppercase tracking-[0.12em]">Decided:</span>{" "}
                <span className="text-ink">{formatDate(approval.decided_at)}</span>
              </span>
              <span>
                <span className="uppercase tracking-[0.12em]">Applied:</span>{" "}
                <span className="text-ink">{formatDate(approval.applied_at)}</span>
              </span>
            </div>
            <div className="flex items-center gap-2 font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
              <LockKeyhole className="h-3.5 w-3.5 text-forest" />
              approval-gated write
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1.12fr_0.88fr]">
            <div className="space-y-6">
              <section>
                <SectionTitle
                  index="01"
                  title="Proposal"
                  aside={<span className="label-mono">{approval.proposal.action}</span>}
                />
                <div className="dossier overflow-hidden">
                  <div className="border-b border-ink bg-ink p-5 text-paper">
                    <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-paper/45">
                      Target flag
                    </div>
                    <div className="mt-1 flex flex-wrap items-center justify-between gap-3">
                      <span className="font-display text-3xl font-black tracking-[-0.02em]">
                        {approval.proposal.flag ?? "No flag selected"}
                      </span>
                      <RiskPill risk={approval.risk} />
                    </div>
                    <div className="mt-3 flex flex-wrap items-center gap-2 font-mono text-[10px] text-paper/60">
                      <span>{approval.proposal.project}</span>
                      <span className="text-paper/25">/</span>
                      <span>{approval.proposal.environment}</span>
                      <span className="text-paper/25">/</span>
                      <span>{approval.proposal.scope}</span>
                    </div>
                  </div>

                  <div className="grid gap-3 p-5 sm:grid-cols-2">
                    <div className="border border-ink/15 bg-card p-3">
                      <div className="label-mono">Current state</div>
                      <div className="mt-1 font-mono text-sm">
                        {approval.proposal.current_enabled
                          ? "enabled = true"
                          : "enabled = false"}
                      </div>
                    </div>
                    <div className="border border-signal/50 bg-signal/5 p-3">
                      <div className="label-mono">Proposed state</div>
                      <div className="mt-1 font-mono text-sm font-semibold text-signal">
                        {approval.proposal.proposed_enabled
                          ? "enabled = true"
                          : "enabled = false"}
                      </div>
                    </div>
                  </div>

                  <div className="space-y-4 px-5 pb-5">
                    <div>
                      <div className="label-mono">Why this flag</div>
                      <p className="mt-1 text-sm leading-6 text-ink/80">
                        {approval.proposal.why_this_flag}
                      </p>
                    </div>
                    <div>
                      <div className="label-mono">Expected effect</div>
                      <p className="mt-1 text-sm leading-6 text-ink/80">
                        {approval.proposal.expected_effect}
                      </p>
                    </div>
                    <div>
                      <div className="label-mono">Risk rationale</div>
                      <p className="mt-1 text-sm leading-6 text-muted">
                        {approval.proposal.risk_rationale}
                      </p>
                    </div>
                    <div className="grid gap-2 sm:grid-cols-2">
                      <div className="border border-ink/15 bg-card p-3">
                        <div className="label-mono">Feature-state id</div>
                        <div className="mt-1 font-mono text-[11px]">
                          {approval.proposal.featurestate_id ?? "not available"}
                        </div>
                      </div>
                      <div className="border border-ink/15 bg-card p-3">
                        <div className="label-mono">Snapshot hash</div>
                        <div className="mt-1">
                          <Hash value={data.snapshot_hash} />
                        </div>
                      </div>
                    </div>
                    <div className="border border-ink/15 bg-paper/70 p-3">
                      <div className="label-mono">Rollback</div>
                      <p className="mt-1 text-[11px] leading-5 text-ink/75">
                        {approval.rollback}
                      </p>
                    </div>
                    {approval.proposal.verification_plan && (
                      <div>
                        <div className="label-mono mb-2">Post-approval verification</div>
                        <ol className="space-y-1.5">
                          {approval.proposal.verification_plan.map((step, index) => (
                            <li
                              key={step}
                              className="flex items-start gap-2 text-[11px] leading-5 text-muted"
                            >
                              <span className="font-mono text-[9px] text-signal">
                                0{index + 1}
                              </span>
                              {step}
                            </li>
                          ))}
                        </ol>
                      </div>
                    )}
                  </div>
                </div>
              </section>

              {approval.apply_result && (
                <section>
                  <SectionTitle index="02" title="Application result" />
                  <div className="dossier overflow-hidden">
                    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink bg-ink px-4 py-3 text-paper">
                      <div className="flex items-center gap-2">
                        {approval.apply_result.verified_fix ? (
                          <FileCheck2 className="h-4 w-4 text-acid" />
                        ) : (
                          <ShieldX className="h-4 w-4 text-signal" />
                        )}
                        <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                          {approval.apply_result.verified_fix
                            ? "Applied and verified"
                            : "Verification failed"}
                        </span>
                      </div>
                      <StatusPill status={approval.status} />
                    </div>
                    <div className="grid gap-3 p-4 sm:grid-cols-2">
                      <div className="border border-ink/15 bg-card p-3">
                        <div className="label-mono">Before</div>
                        <div className="mt-1">
                          <Hash value={approval.apply_result.before_hash} />
                        </div>
                      </div>
                      <div className="border border-ink/15 bg-card p-3">
                        <div className="label-mono">After</div>
                        <div className="mt-1">
                          <Hash value={approval.apply_result.after_hash} />
                        </div>
                      </div>
                    </div>
                    <div className="px-4 pb-4">
                      <CheckoutCard
                        title="Post-approval verification"
                        subtitle={`${approval.apply_result.flag} disabled`}
                        checkout={approval.apply_result.verification.checkout}
                      />
                      {approval.apply_result.rollback.performed && (
                        <div className="mt-3 border border-amber bg-amber/15 p-3 font-mono text-[10px] text-ink/80">
                          <RotateCcw className="mr-1 inline h-3.5 w-3.5" />
                          The previous flag state was restored automatically after
                          verification failed.
                        </div>
                      )}
                      {approval.apply_result.rollback.error && (
                        <div className="mt-3 border border-rust bg-rust/10 p-3 font-mono text-[10px] text-rust">
                          Rollback error: {approval.apply_result.rollback.error}
                        </div>
                      )}
                    </div>
                  </div>
                </section>
              )}
            </div>

            <aside className="space-y-5">
              <div className="dossier p-5">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-forest" />
                  <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                    Decision
                  </span>
                </div>

                {approval.status === "pending" ? (
                  <>
                    <p className="mt-2 text-[11px] leading-5 text-muted">
                      Approving records your decision. It does not write to
                      Flagsmith. A separate apply step is required.
                    </p>
                    <label className="mt-4 block">
                      <span className="label-mono">Decision note</span>
                      <textarea
                        className="field mt-2 min-h-[96px] resize-y leading-5"
                        value={note}
                        maxLength={2000}
                        onChange={(event) => setNote(event.target.value)}
                        placeholder="Why are you approving or rejecting this change?"
                      />
                    </label>
                    <div className="mt-3">
                      <ConfirmCheckbox
                        checked={approveConfirmed}
                        onChange={setApproveConfirmed}
                        label="I reviewed the evidence and authorize this proposal"
                        description="This records an approval only. The change is not applied yet."
                        disabled={!isApprover || busy !== null}
                      />
                    </div>
                    <div className="mt-4 grid gap-2">
                      <button
                        type="button"
                        className="btn-primary w-full"
                        disabled={!isApprover || !approveConfirmed || busy !== null}
                        onClick={() => void decide("approve")}
                      >
                        {busy === "approve" ? (
                          <>
                            <Loader2 className="h-4 w-4 animate-spin" />
                            {busyLabel}
                          </>
                        ) : (
                          <>
                            <Check className="h-4 w-4" />
                            Approve proposal
                          </>
                        )}
                      </button>
                      <button
                        type="button"
                        className="btn-danger w-full"
                        disabled={!isApprover || busy !== null}
                        onClick={() => void decide("reject")}
                      >
                        {busy === "reject" ? (
                          <>
                            <Loader2 className="h-4 w-4 animate-spin" />
                            {busyLabel}
                          </>
                        ) : (
                          <>
                            <X className="h-4 w-4" />
                            Reject proposal
                          </>
                        )}
                      </button>
                    </div>
                  </>
                ) : (
                  <div className="mt-3">
                    <StatusPill status={approval.status} />
                    <p className="mt-3 text-[11px] leading-5 text-muted">
                      {approval.decision_note
                        ? `Decision note: ${approval.decision_note}`
                        : "No decision note was recorded."}
                    </p>
                  </div>
                )}
              </div>

              {approval.status === "approved" && (
                <div className="dossier border-signal p-5">
                  <div className="flex items-center gap-2">
                    <LockKeyhole className="h-4 w-4 text-signal" />
                    <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.12em]">
                      Apply change
                    </span>
                  </div>
                  {data.data_source !== "live" ? (
                    <div className="mt-3">
                      <Callout tone="warn" title="Synthetic evidence cannot be applied">
                        This case was produced from synthetic data. The apply
                        endpoint deliberately refuses to write. Re-run the
                        investigation against a live Flagsmith environment.
                      </Callout>
                    </div>
                  ) : (
                    <>
                      <p className="mt-2 text-[11px] leading-5 text-muted">
                        This will PATCH the environment default feature state in{" "}
                        <span className="font-mono text-ink">
                          {approval.proposal.environment}
                        </span>
                        . The API re-captures the environment, checks for drift,
                        applies the change, and verifies the fix.
                      </p>
                      <div className="mt-3 border border-ink/15 bg-card p-3">
                        <div className="label-mono">Expected snapshot hash</div>
                        <div className="mt-1">
                          <Hash value={data.snapshot_hash} />
                        </div>
                      </div>
                      <div className="mt-3">
                        <ConfirmCheckbox
                          checked={applyConfirmed}
                          onChange={setApplyConfirmed}
                          label={`Apply ${approval.proposal.flag} to ${approval.proposal.environment}`}
                          description="This is the write. It cannot be undone by FlagSleuth without another explicit action."
                          disabled={!isApprover || busy !== null}
                        />
                      </div>
                      <button
                        type="button"
                        className="btn-primary mt-3 w-full"
                        disabled={!isApprover || !applyConfirmed || busy !== null}
                        onClick={() => void apply()}
                      >
                        {busy === "apply" ? (
                          <>
                            <Loader2 className="h-4 w-4 animate-spin" />
                            {busyLabel}
                          </>
                        ) : (
                          <>
                            <ShieldCheck className="h-4 w-4" />
                            Apply approved change
                          </>
                        )}
                      </button>
                    </>
                  )}
                </div>
              )}

              {approval.status === "rejected" && (
                <Callout tone="danger" title="Rejected">
                  No Flagsmith write was attempted. The case remains available for
                  review and a future investigation.
                </Callout>
              )}

              {(approval.status === "applied" ||
                approval.status === "rolled_back" ||
                approval.status === "verification_failed") && (
                <Callout
                  tone={
                    approval.status === "applied"
                      ? "success"
                      : approval.status === "rolled_back"
                        ? "warn"
                        : "danger"
                  }
                  title={titleCase(approval.status)}
                >
                  {approval.status === "applied"
                    ? "The change was applied and the deterministic scenario now passes."
                    : approval.status === "rolled_back"
                      ? "The post-approval verification failed, so the previous state was restored."
                      : "The change did not verify and the automatic rollback did not complete. Check Flagsmith immediately."}
                </Callout>
              )}

              <div className="dossier-sm p-4">
                <div className="label-mono">Audit trail</div>
                <ul className="mt-2 space-y-2 font-mono text-[10px] leading-5 text-muted">
                  <li>Requested {formatDate(approval.created_at)}</li>
                  <li>Decided {formatDate(approval.decided_at)}</li>
                  <li>Applied {formatDate(approval.applied_at)}</li>
                  <li className="border-t border-ink/15 pt-2 text-ink/70">
                    Every decision and write is recorded in the audit log.
                  </li>
                </ul>
              </div>
            </aside>
          </div>
        </>
      )}
    </div>
  );
}
