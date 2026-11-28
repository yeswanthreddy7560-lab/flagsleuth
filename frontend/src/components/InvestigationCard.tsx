import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router-dom";
import { formatShortDate } from "../lib/format";
import type { InvestigationSummary } from "../types";
import { FlagPill, StatusPill } from "./ui";

export function InvestigationCard({
  investigation
}: {
  investigation: InvestigationSummary;
}) {
  return (
    <Link
      to={`/investigations/${investigation.id}`}
      className="dossier-sm group relative block overflow-hidden p-4 transition-all duration-150 hover:-translate-y-0.5 hover:bg-acid/20 hover:shadow-hard"
    >
      <div className="flex items-start justify-between gap-3">
        <span className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted">
          Case {investigation.id.slice(0, 8)}
        </span>
        <StatusPill status={investigation.status} />
      </div>
      <h3 className="mt-2 pr-6 font-display text-xl font-bold leading-tight tracking-[-0.01em]">
        {investigation.title}
      </h3>
      <ArrowUpRight className="absolute right-3 top-10 h-4 w-4 text-muted opacity-0 transition group-hover:opacity-100" />
      <div className="mt-3 flex min-h-6 flex-wrap gap-1.5">
        {investigation.minimal_set.length > 0 ? (
          investigation.minimal_set.map((flag) => (
            <FlagPill key={flag} name={flag} enabled compact />
          ))
        ) : (
          <span className="font-mono text-[10px] text-muted">
            No minimal set recorded
          </span>
        )}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-ink/10 pt-2 font-mono text-[9px] uppercase tracking-[0.1em] text-muted">
        <span>{formatShortDate(investigation.created_at)}</span>
        <span className="text-ink/20">/</span>
        <span>{investigation.data_source}</span>
        <span className="text-ink/20">/</span>
        <span>Approval: {investigation.approval_status ?? "none"}</span>
      </div>
    </Link>
  );
}
