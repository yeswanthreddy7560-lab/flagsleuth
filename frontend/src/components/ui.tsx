import {
  AlertTriangle,
  Check,
  Copy,
  Loader2,
  RefreshCw
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { statusLabel } from "../lib/format";

export function PageHeader({
  kicker,
  title,
  description,
  actions,
  meta
}: {
  kicker: string;
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  meta?: ReactNode;
}) {
  return (
    <header className="animate-rise mb-8 border-b border-ink pb-6">
      <div className="flex flex-wrap items-start justify-between gap-5">
        <div className="max-w-3xl">
          <div className="mb-3 flex flex-wrap items-center gap-3">
            <span className="label-mono">{kicker}</span>
            {meta}
          </div>
          <h1 className="font-display text-[2.6rem] font-semibold italic leading-[0.98] tracking-[-0.035em] sm:text-6xl">
            {title}
          </h1>
          {description && (
            <p className="mt-5 max-w-2xl text-[15px] leading-7 text-muted">
              {description}
            </p>
          )}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
      </div>
    </header>
  );
}

export function SectionTitle({
  index,
  title,
  aside
}: {
  index?: string;
  title: string;
  aside?: ReactNode;
}) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div className="flex items-baseline gap-3">
        {index && (
          <span className="font-mono text-[11px] font-semibold tracking-[0.16em] text-signal">
            {index}
          </span>
        )}
        <h2 className="font-display text-2xl font-bold tracking-[-0.02em]">{title}</h2>
      </div>
      {aside}
    </div>
  );
}

const STATUS_STYLES: Record<string, string> = {
  pass: "border-forest bg-forest text-paper",
  completed: "border-forest bg-forest text-paper",
  applied: "border-forest bg-forest text-paper",
  connected: "border-forest bg-forest text-paper",
  ok: "border-forest bg-forest text-paper",
  healthy: "border-forest bg-forest text-paper",
  fail: "border-rust bg-rust text-white",
  failed: "border-rust bg-rust text-white",
  error: "border-rust bg-rust text-white",
  not_reproducible: "border-rust bg-rust text-white",
  verification_failed: "border-rust bg-rust text-white",
  pending: "border-amber bg-amber text-ink",
  queued: "border-amber bg-amber text-ink",
  running: "border-amber bg-amber text-ink",
  approved: "border-amber bg-amber text-ink",
  synthetic: "border-sky bg-sky text-white",
  live: "border-forest bg-acid text-ink",
  rejected: "border-muted bg-muted text-paper",
  rolled_back: "border-muted bg-muted text-paper",
  flaky: "border-muted bg-muted text-paper",
  unavailable: "border-muted bg-card text-muted"
};

export function StatusPill({
  status,
  label
}: {
  status: string;
  label?: string;
}) {
  const key = status.toLowerCase();
  const style = STATUS_STYLES[key] ?? "border-ink bg-card text-ink";
  return (
    <span
      className={`inline-flex items-center gap-1.5 border px-2 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] ${style}`}
    >
      <span className="h-1.5 w-1.5 bg-current" aria-hidden="true" />
      {label ?? statusLabel(status)}
    </span>
  );
}

const RISK_STYLES: Record<string, string> = {
  low: "border-forest bg-acid text-ink",
  medium: "border-amber bg-amber/20 text-ink",
  high: "border-rust bg-rust/10 text-rust"
};

export function RiskPill({ risk }: { risk: string }) {
  const key = risk.toLowerCase();
  return (
    <span
      className={`inline-flex items-center border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.1em] ${
        RISK_STYLES[key] ?? "border-line bg-card text-muted"
      }`}
    >
      {risk} risk
    </span>
  );
}

export function FlagPill({
  name,
  enabled,
  risk,
  compact = false
}: {
  name: string;
  enabled: boolean;
  risk?: string;
  compact?: boolean;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 border font-mono ${
        compact ? "px-1.5 py-0.5 text-[10px]" : "px-2 py-1 text-[11px]"
      } ${
        enabled
          ? "border-ink bg-acid text-ink"
          : "border-line bg-card text-muted line-through decoration-muted/50"
      }`}
      title={`${name}: ${enabled ? "enabled" : "disabled"}${
        risk ? ` (${risk} risk)` : ""
      }`}
    >
      <span
        className={`h-1.5 w-1.5 shrink-0 ${
          enabled ? "bg-forest" : "bg-muted/50"
        }`}
        aria-hidden="true"
      />
      {name}
    </span>
  );
}

export function Stat({
  label,
  value,
  detail,
  tone = "default"
}: {
  label: string;
  value: ReactNode;
  detail?: ReactNode;
  tone?: "default" | "signal" | "forest" | "rust";
}) {
  const toneClass =
    tone === "signal"
      ? "text-signal"
      : tone === "forest"
        ? "text-forest"
        : tone === "rust"
          ? "text-rust"
          : "text-ink";
  return (
    <div className="dossier-sm p-4">
      <div className="label-mono">{label}</div>
      <div className={`mt-2 font-display text-3xl font-bold tracking-[-0.02em] ${toneClass}`}>
        {value}
      </div>
      {detail && <div className="mt-1 font-mono text-[11px] text-muted">{detail}</div>}
    </div>
  );
}

export function Hash({ value }: { value: string | null | undefined }) {
  const [copied, setCopied] = useState(false);

  if (!value) return <span className="font-mono text-xs text-muted">—</span>;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1400);
    } catch {
      setCopied(false);
    }
  };

  return (
    <button
      type="button"
      onClick={copy}
      className="group inline-flex max-w-full items-center gap-2 border border-line bg-card px-2 py-1 font-mono text-[10px] text-muted transition hover:border-ink hover:text-ink"
      title={value}
    >
      <span className="truncate">{value.slice(0, 16)}…{value.slice(-8)}</span>
      {copied ? (
        <Check className="h-3 w-3 shrink-0 text-forest" />
      ) : (
        <Copy className="h-3 w-3 shrink-0 opacity-60 group-hover:opacity-100" />
      )}
    </button>
  );
}

export function ConfirmCheckbox({
  checked,
  onChange,
  label,
  description,
  disabled = false
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  label: string;
  description?: string;
  disabled?: boolean;
}) {
  return (
    <label
      className={`flex cursor-pointer items-start gap-3 border border-ink p-3 transition ${
        checked ? "bg-acid/50" : "bg-card hover:bg-acid/20"
      } ${disabled ? "cursor-not-allowed opacity-50" : ""}`}
    >
      <span
        className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center border border-ink ${
          checked ? "bg-ink text-acid" : "bg-card"
        }`}
      >
        {checked && <Check className="h-3.5 w-3.5" strokeWidth={3} />}
      </span>
      <input
        type="checkbox"
        className="sr-only"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>
        <span className="block font-mono text-[11px] font-semibold uppercase tracking-[0.08em]">
          {label}
        </span>
        {description && (
          <span className="mt-1 block text-xs leading-5 text-muted">{description}</span>
        )}
      </span>
    </label>
  );
}

export function Callout({
  tone = "info",
  title,
  children
}: {
  tone?: "info" | "warn" | "danger" | "success";
  title: string;
  children?: ReactNode;
}) {
  const styles = {
    info: "border-sky bg-sky/10",
    warn: "border-amber bg-amber/15",
    danger: "border-rust bg-rust/10",
    success: "border-forest bg-acid/30"
  }[tone];
  return (
    <div className={`border-l-4 border-y border-r border-y-ink/15 border-r-ink/15 p-4 ${styles}`}>
      <div className="flex items-center gap-2">
        <AlertTriangle className="h-4 w-4 shrink-0" />
        <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em]">
          {title}
        </div>
      </div>
      {children && <div className="mt-2 text-sm leading-6 text-ink/80">{children}</div>}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
  icon
}: {
  title: string;
  description: string;
  action?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <div className="dossier dotgrid flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center border border-ink bg-card shadow-hardSm">
        {icon ?? <AlertTriangle className="h-5 w-5" />}
      </div>
      <h3 className="font-display text-2xl font-bold">{title}</h3>
      <p className="mt-2 max-w-md text-sm leading-6 text-muted">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

export function LoadingState({ label = "Loading case file" }: { label?: string }) {
  return (
    <div className="flex min-h-[320px] flex-col items-center justify-center gap-4">
      <Loader2 className="h-7 w-7 animate-spin text-signal" />
      <div className="font-mono text-[11px] uppercase tracking-[0.18em] text-muted">
        {label}
      </div>
      <div className="mt-2 w-56 space-y-2">
        <div className="h-2 animate-pulse bg-ink/10" />
        <div className="h-2 w-4/5 animate-pulse bg-ink/10" />
        <div className="h-2 w-3/5 animate-pulse bg-ink/10" />
      </div>
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border border-rust bg-rust/10 px-4 py-3">
      <div className="flex items-start gap-2">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rust" />
        <p className="text-sm leading-5 text-rust">{message}</p>
      </div>
      {onRetry && (
        <button type="button" className="btn-ghost !py-1.5" onClick={onRetry}>
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </button>
      )}
    </div>
  );
}

export function ProgressBar({ percent }: { percent: number }) {
  return (
    <div className="h-2 w-full border border-ink bg-card">
      <div
        className="h-full bg-signal transition-all duration-500"
        style={{ width: `${Math.max(0, Math.min(100, percent))}%` }}
      />
    </div>
  );
}
