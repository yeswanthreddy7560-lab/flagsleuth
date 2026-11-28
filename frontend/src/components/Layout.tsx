import {
  Beaker,
  FileSearch,
  LayoutDashboard,
  LogOut,
  Plus,
  ScanSearch,
  ShieldCheck
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Logo } from "./Logo";

const NAV_ITEMS = [
  { to: "/", label: "Workspace", icon: LayoutDashboard, end: true },
  { to: "/investigations/new", label: "New case", icon: Plus, end: false }
];

const PROTOCOL = [
  { icon: FileSearch, label: "Capture the environment" },
  { icon: Beaker, label: "Reproduce and probe" },
  { icon: ScanSearch, label: "Minimise the failure set" },
  { icon: ShieldCheck, label: "Approve before any write" }
];

function NavItems({ compact = false }: { compact?: boolean }) {
  return (
    <nav className="flex gap-1">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              `group flex items-center gap-2 border px-3 py-2 font-mono text-[10px] font-semibold uppercase tracking-[0.1em] transition ${
                compact ? "flex-1 justify-center" : "w-full"
              } ${
                isActive
                  ? "border-acid bg-acid text-ink"
                  : "border-transparent text-paper/65 hover:border-paper/25 hover:text-paper"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}

export function Layout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen lg:flex">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[276px] flex-col justify-between border-r-2 border-ink bg-ink px-5 py-6 text-paper lg:flex">
        <div>
          <Logo />
          <div className="mt-8 border-t border-paper/15 pt-5">
            <div className="mb-3 font-mono text-[9px] uppercase tracking-[0.2em] text-paper/40">
              Case navigation
            </div>
            <NavItems />
          </div>

          <div className="mt-8 border-t border-paper/15 pt-5">
            <div className="mb-3 font-mono text-[9px] uppercase tracking-[0.2em] text-paper/40">
              Protocol
            </div>
            <ol className="space-y-3">
              {PROTOCOL.map((step, index) => {
                const Icon = step.icon;
                return (
                  <li key={step.label} className="flex items-start gap-2.5">
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center border border-paper/25 font-mono text-[9px] text-acid">
                      {index + 1}
                    </span>
                    <span className="flex items-start gap-1.5 text-[11px] leading-4 text-paper/60">
                      <Icon className="mt-0.5 h-3 w-3 shrink-0 text-paper/35" />
                      {step.label}
                    </span>
                  </li>
                );
              })}
            </ol>
          </div>

          <div className="mt-8 border border-paper/20 p-3">
            <div className="font-mono text-[9px] uppercase tracking-[0.16em] text-acid">
              Deterministic core
            </div>
            <p className="mt-2 text-[11px] leading-4 text-paper/55">
              The engine owns every pass/fail result. The LLM only interprets the
              report and explains verified evidence.
            </p>
          </div>
        </div>

        <div className="border-t border-paper/15 pt-4">
          <div className="font-mono text-[9px] uppercase tracking-[0.18em] text-paper/35">
            Signed in
          </div>
          <div className="mt-1 truncate text-sm text-paper/90">{user?.email}</div>
          <div className="mt-2 flex items-center gap-2">
            <span className="border border-paper/30 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-[0.12em] text-paper/60">
              {user?.role ?? "engineer"}
            </span>
            <span className="font-mono text-[9px] uppercase tracking-[0.12em] text-paper/35">
              Toggle Wars · T2
            </span>
          </div>
          <button
            type="button"
            onClick={logout}
            className="mt-4 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-paper/50 transition hover:text-acid"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-w-0 flex-1 lg:ml-[276px]">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b-2 border-ink bg-ink px-4 py-3 text-paper lg:hidden">
          <Logo />
          <button
            type="button"
            onClick={logout}
            className="flex h-9 w-9 items-center justify-center border border-paper/30 text-paper/70 hover:border-acid hover:text-acid"
            aria-label="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
          <div className="w-full">
            <NavItems compact />
          </div>
        </div>

        <div className="border-b border-ink/15 bg-card/70 px-5 py-2 lg:px-10">
          <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 font-mono text-[9px] uppercase tracking-[0.16em] text-muted">
            <span>Case protocol / deterministic engine</span>
            <span className="hidden sm:inline">Flagsmith × Toggle Wars · Track 2</span>
          </div>
        </div>

        <main className="mx-auto max-w-6xl px-5 py-8 lg:px-10 lg:py-12">
          <Outlet />
        </main>

        <footer className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 border-t border-ink/15 px-5 py-5 font-mono text-[9px] uppercase tracking-[0.14em] text-muted lg:px-10">
          <span>FlagSleuth / evidence before action</span>
          <span>Local evaluation · human approval required</span>
        </footer>
      </div>
    </div>
  );
}
