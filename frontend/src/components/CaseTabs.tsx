import { Activity, FileSearch, ShieldCheck } from "lucide-react";
import { NavLink } from "react-router-dom";

const TABS = [
  { suffix: "", label: "Timeline", icon: Activity, end: true },
  { suffix: "/findings", label: "Findings", icon: FileSearch, end: false },
  { suffix: "/approval", label: "Approval", icon: ShieldCheck, end: false }
];

export function CaseTabs({ investigationId }: { investigationId: string }) {
  return (
    <nav className="mb-6 flex flex-wrap gap-1 border-b border-ink/25 pb-2">
      {TABS.map((tab) => {
        const Icon = tab.icon;
        return (
          <NavLink
            key={tab.label}
            to={`/investigations/${investigationId}${tab.suffix}`}
            end={tab.end}
            className={({ isActive }) =>
              `inline-flex items-center gap-2 border px-3 py-2 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] transition ${
                isActive
                  ? "border-ink bg-ink text-paper"
                  : "border-transparent text-muted hover:border-ink/30 hover:text-ink"
              }`
            }
          >
            <Icon className="h-3.5 w-3.5" />
            {tab.label}
          </NavLink>
        );
      })}
    </nav>
  );
}
