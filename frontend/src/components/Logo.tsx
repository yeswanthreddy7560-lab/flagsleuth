interface LogoProps {
  className?: string;
  markOnly?: boolean;
}

export function Logo({ className = "", markOnly = false }: LogoProps) {
  return (
    <div className={`flex items-center gap-3 ${className}`}>
      <svg
        viewBox="0 0 48 48"
        className="h-10 w-10 shrink-0"
        aria-hidden="true"
        fill="none"
      >
        <rect x="1.5" y="1.5" width="45" height="45" fill="#c6ef4b" stroke="#15170f" strokeWidth="2" />
        <path d="M12 8v32" stroke="#15170f" strokeWidth="2.5" strokeLinecap="square" />
        <path
          d="M12 10h20l-4.5 6.5L32 23H12"
          fill="#e8551f"
          stroke="#15170f"
          strokeWidth="2"
          strokeLinejoin="miter"
        />
        <circle cx="30.5" cy="30.5" r="6" fill="#faf6ea" stroke="#15170f" strokeWidth="2.2" />
        <path d="M35 35l6 6" stroke="#15170f" strokeWidth="2.6" strokeLinecap="square" />
      </svg>
      {!markOnly && (
        <div className="leading-none">
          <div className="font-display text-[25px] font-black tracking-[-0.03em] text-paper">
            Flag<span className="text-acid">Sleuth</span>
          </div>
          <div className="mt-1 font-mono text-[9px] uppercase tracking-[0.24em] text-paper/55">
            flag forensics
          </div>
        </div>
      )}
    </div>
  );
}
