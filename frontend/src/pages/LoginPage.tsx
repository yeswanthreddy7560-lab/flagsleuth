import {
  ArrowRight,
  Beaker,
  Fingerprint,
  Loader2,
  ScanSearch,
  ShieldCheck
} from "lucide-react";
import { useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Logo } from "../components/Logo";
import { ErrorBanner } from "../components/ui";

const PROOF_POINTS = [
  {
    icon: Fingerprint,
    title: "Capture the real config",
    body: "The Flagsmith environment document is snapshotted and hashed."
  },
  {
    icon: Beaker,
    title: "Run controlled experiments",
    body: "Every candidate configuration is evaluated by the official SDK."
  },
  {
    icon: ScanSearch,
    title: "Prove the minimal set",
    body: "Delta debugging plus an exhaustive check when the space is small."
  },
  {
    icon: ShieldCheck,
    title: "Require a human",
    body: "No Flagsmith write happens without an explicit approval."
  }
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/";

  const [email, setEmail] = useState("admin@flagsleuth.local");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const fillDemo = () => {
    setEmail("admin@flagsleuth.local");
    setPassword("flagsleuth-demo");
    setError(null);
  };

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(email.trim(), password);
      navigate(from, { replace: true });
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.08fr_0.92fr]">
      <section className="relative flex flex-col justify-between overflow-hidden bg-ink p-7 text-paper lg:p-14">
        <div className="dotgrid pointer-events-none absolute inset-0 opacity-[0.09]" />
        <div className="pointer-events-none absolute -right-28 top-1/3 h-80 w-80 rotate-12 border-[28px] border-signal/20" />

        <div className="relative">
          <Logo />
        </div>

        <div className="relative max-w-2xl py-12 lg:py-0">
          <div className="stamp border-acid text-acid">Toggle Wars / Track 2</div>
          <h1 className="mt-6 font-display text-[clamp(3rem,7vw,5.8rem)] font-semibold italic leading-[0.9] tracking-[-0.045em]">
            Find the flag
            <br />
            that broke it.
          </h1>
          <p className="mt-6 max-w-lg text-[15px] leading-7 text-paper/65">
            FlagSleuth treats a production failure like a case file: capture the
            real Flagsmith configuration, reproduce the bug, isolate the smallest
            failing combination, and put the evidence in front of a human before
            anything changes.
          </p>

          <div className="mt-9 grid gap-3 sm:grid-cols-2">
            {PROOF_POINTS.map((point, index) => {
              const Icon = point.icon;
              return (
                <div
                  key={point.title}
                  className="border border-paper/15 bg-paper/[0.035] p-3.5"
                >
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[9px] text-acid">
                      0{index + 1}
                    </span>
                    <Icon className="h-3.5 w-3.5 text-acid" />
                  </div>
                  <div className="mt-2 text-[12px] font-semibold text-paper/90">
                    {point.title}
                  </div>
                  <p className="mt-1 text-[11px] leading-5 text-paper/45">
                    {point.body}
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        <div className="relative flex flex-wrap items-center justify-between gap-2 border-t border-paper/15 pt-4 font-mono text-[9px] uppercase tracking-[0.16em] text-paper/35">
          <span>Flagsmith Management API / local evaluation</span>
          <span>Evidence before action</span>
        </div>
      </section>

      <section className="flex items-center justify-center px-5 py-10 lg:px-12">
        <div className="w-full max-w-md">
          <div className="mb-6 flex items-start justify-between gap-4">
            <div>
              <div className="label-mono">Case access</div>
              <h2 className="mt-1 font-display text-4xl font-black tracking-[-0.03em]">
                Sign in
              </h2>
            </div>
            <div className="stamp">Authorized</div>
          </div>

          <form onSubmit={onSubmit} className="dossier p-5 sm:p-6">
            {error && (
              <div className="mb-4">
                <ErrorBanner message={error} />
              </div>
            )}

            <label className="block">
              <span className="label-mono">Email</span>
              <input
                className="field mt-2"
                type="email"
                autoComplete="username"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </label>

            <label className="mt-4 block">
              <span className="label-mono">Password</span>
              <input
                className="field mt-2"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </label>

            <button
              type="submit"
              className="btn-primary mt-5 w-full"
              disabled={submitting}
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Opening case file
                </>
              ) : (
                <>
                  Enter workspace
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>

            <div className="mt-4 flex items-center justify-between gap-3 border-t border-ink/15 pt-3">
              <span className="font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
                Local demo account
              </span>
              <button
                type="button"
                onClick={fillDemo}
                className="font-mono text-[10px] font-semibold uppercase tracking-[0.1em] text-signal underline underline-offset-4 hover:text-ink"
              >
                Fill demo credentials
              </button>
            </div>
          </form>

          <div className="mt-4 border border-ink/20 bg-card/60 p-4">
            <div className="label-mono">Seeded account</div>
            <p className="mt-2 font-mono text-[11px] leading-5 text-ink/75">
              admin@flagsleuth.local
              <br />
              flagsleuth-demo
            </p>
            <p className="mt-2 text-[11px] leading-5 text-muted">
              Created by <span className="font-mono">scripts/seed_demo.py</span>.
              Change the password before exposing this instance.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
