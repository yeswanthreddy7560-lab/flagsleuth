import type { CheckoutResult } from "../types";
import { StatusPill } from "./ui";

export function CheckoutCard({
  title,
  subtitle,
  checkout
}: {
  title: string;
  subtitle?: string;
  checkout: CheckoutResult | null;
}) {
  if (!checkout) {
    return (
      <div className="dossier-sm p-4">
        <div className="label-mono">{title}</div>
        <p className="mt-3 text-sm text-muted">No checkout result recorded.</p>
      </div>
    );
  }

  return (
    <div className="dossier-sm overflow-hidden">
      <div className="flex items-center justify-between gap-2 border-b border-ink/15 bg-ink px-4 py-2 text-paper">
        <div>
          <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-paper/50">
            {title}
          </div>
          {subtitle && (
            <div className="mt-0.5 font-mono text-[10px] text-paper/75">{subtitle}</div>
          )}
        </div>
        <StatusPill status={checkout.ok ? "pass" : "fail"} />
      </div>
      <div className="grid grid-cols-2 gap-px bg-ink/15 sm:grid-cols-4">
        {[
          ["Subtotal", checkout.subtotal],
          ["Tax", checkout.tax],
          ["Shipping", checkout.shipping],
          ["Total", checkout.total]
        ].map(([label, value]) => (
          <div key={label} className="bg-card p-3">
            <div className="label-mono">{label}</div>
            <div className="mt-1 font-mono text-sm font-semibold">{value}</div>
          </div>
        ))}
      </div>
      {checkout.error && (
        <div className="border-t border-rust/30 bg-rust/10 px-4 py-2 font-mono text-[11px] text-rust">
          {checkout.error}
        </div>
      )}
      <div className="border-t border-ink/15 p-3">
        <div className="label-mono mb-2">Execution trace</div>
        <div className="flex flex-wrap gap-1">
          {checkout.steps.map((step) => (
            <span
              key={step}
              className="border border-line bg-paper px-1.5 py-0.5 font-mono text-[9px] text-muted"
            >
              {step}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
