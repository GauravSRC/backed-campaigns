"use client";
import {
  ChartNoAxesCombined,
  Moon,
  Sun,
  PanelsTopLeft,
  History,
} from "lucide-react";
export default function Header({
  development,
  history,
  evaluation = false,
}: {
  development: boolean;
  history?: () => void;
  evaluation?: boolean;
}) {
  return (
    <header className="header">
      <div className="headin">
        <a className="brand" href="/">
          <svg width="33" height="34" viewBox="0 0 32 32" aria-hidden>
            <path d="M2 3h17a6.3 6.3 0 010 12.6H2z" fill="currentColor" />
            <path d="M2 17.5h22a6 6 0 010 12H2z" fill="var(--teal)" />
            <path stroke="var(--paper)" strokeWidth="3" d="M9 9.4h8m-8 14h12" />
          </svg>
          Backed
        </a>
        <nav>
          <a href="/" aria-current={!evaluation ? "page" : undefined}>
            <PanelsTopLeft size={16} />
            Planner
          </a>
          <a href="/evidence" aria-current={evaluation ? "page" : undefined}>
            <ChartNoAxesCombined size={17} />
            Evidence
          </a>
        </nav>
        <div className="row headtools">
          <span className="mode">
            <i />
            {development ? "Demo data" : "Historical data"}
          </span>
          {history && (
            <button
              className="icon"
              aria-label="Plan history"
              title="Plan history"
              onClick={history}
            >
              <History size={19} />
            </button>
          )}
          <button
            className="icon"
            aria-label="Toggle dark mode"
            onClick={() => {
              const r = document.documentElement;
              r.dataset.theme = r.dataset.theme === "dark" ? "light" : "dark";
              try {
                localStorage.theme = r.dataset.theme;
              } catch {}
            }}
          >
            <Moon className="moon" size={18} />
            <Sun className="sun" size={19} />
          </button>
        </div>
      </div>
    </header>
  );
}
