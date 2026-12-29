import {
  ArrowLeft,
  ArrowUpRight,
  CalendarDays,
  ChartNoAxesColumn,
  CircleDashed,
  CircleCheck,
  Coins,
  ScanLine,
  Sparkles,
} from "lucide-react";
import Header from "../../components/Header";
import { read, runtime, runtimeDir } from "../../lib/bundle";
import "./evidence.css";

export const metadata = { title: "Forecast evidence · Backed" };
export const dynamic = "force-dynamic";

type Scores = {
  n: number;
  mae: number;
  log_mae: number;
  rmsle: number;
  spearman: number | null;
};
type Band = {
  n: number;
  nominal: number;
  coverage: number;
  coverage_95: number[];
  width: number;
  score: number;
};
type Slice = { model: Scores; average: Scores; interval: Band };
type Period = {
  start: string;
  end: string;
  labels_mature_at: string;
  n: number;
  creators: number;
};
type Replay = {
  budget: number;
  policy: string;
  n: number;
  views: number;
  spend: number;
  wins: number;
  losses: number;
  ties: number;
  coverage: number;
  minimum_views: number;
  per_rupee: number;
  bootstrap_95: number[] | null;
};
type Results = {
  full: { model: Scores; average: Scores; ridge: Scores };
  common: { model: Scores; average: Scores; llm: Scores } | null;
  llm: { model: string; requested: number; completed: number; failed: number };
  interval: Band;
  splits: Record<string, Period>;
  slices: Record<string, Record<string, Slice>>;
  replay: Replay[];
};

const number = (v: number, digits = 0) =>
  v.toLocaleString("en-IN", { maximumFractionDigits: digits });
const pct = (v: number) => number(v * 100, 1) + "%";
const rupees = (v: number) => "₹" + number(v);
const day = (s: string) =>
  new Date(s).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const names: Record<string, string> = {
  model: "Trained forecast",
  average: "Recent average",
  ridge: "Ridge",
  llm: "Gemini",
  downside: "Downside-aware",
  point: "Mean forecast",
  recent: "Recent average",
  followers: "Most followed",
  no_trend: "Without trend",
  no_review: "Without review cap",
  flat_downside: "Flat fee · planner",
  flat_followers: "Flat fee · followers",
  rank_low: "Lower rank estimate",
  history: "Mature history",
  topic: "Prior topic",
  decision_at: "Test date",
  seen: "Seen in training",
  magnitude: "Forecast size",
};
const periods = [
  ["train", "Train", "Learn from mature history"],
  ["tune", "Tune", "Select the mean forecast"],
  ["calibration", "Calibrate", "Adjust individual ranges"],
  ["test", "Test", "Score on later posts"],
];
const repo = "https://github.com/GauravSRC/backed-campaigns";

function ErrorTable({ data }: { data: Record<string, Scores> }) {
  const max = Math.max(1, ...Object.values(data).map((s) => s.mae));
  return (
    <div
      className="ev-scroll"
      role="region"
      aria-label="Error table"
      tabIndex={0}
    >
      <table>
        <thead>
          <tr>
            <th>Method</th>
            <th>Posts</th>
            <th>MAE · views</th>
            <th>Log MAE</th>
            <th>RMSLE</th>
            <th>Spearman</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(data).map(([id, s]) => (
            <tr key={id}>
              <th>{names[id]}</th>
              <td>{number(s.n)}</td>
              <td>
                <div className="ev-meter">
                  <span aria-hidden>
                    <i style={{ width: pct(s.mae / max) }} />
                  </span>
                  {number(s.mae, 1)}
                </div>
              </td>
              <td>{number(s.log_mae, 3)}</td>
              <td>{number(s.rmsle, 3)}</td>
              <td>{s.spearman == null ? "—" : number(s.spearman, 3)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ReplayTable({ rows }: { rows: Replay[] }) {
  return (
    <div
      className="ev-scroll"
      role="region"
      aria-label="Allocation comparisons"
      tabIndex={0}
    >
      <table>
        <thead>
          <tr>
            <th>Selection rule</th>
            <th>Observed views</th>
            <th>Spent</th>
            <th>Unspent</th>
            <th>Views / ₹</th>
            <th>Posts observed</th>
            <th>Lowest views</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.policy}>
              <th>{names[r.policy] ?? r.policy}</th>
              <td>{number(r.views)}</td>
              <td>{rupees(r.spend)}</td>
              <td>{rupees(r.n * r.budget - r.spend)}</td>
              <td>{number(r.per_rupee, 3)}</td>
              <td>{pct(r.coverage)}</td>
              <td>{number(r.minimum_views)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ResultsDetail({ m, ridge }: { m: Results; ridge: boolean }) {
  const worst = Object.entries(m.slices.history).sort(
    ([, a], [, b]) => b.model.mae - a.model.mae,
  )[0];
  return (
    <>
      <section id="errors" className="panel ev-detail">
        <h2>Forecast errors</h2>
        <p className="muted">
          Mean absolute error (MAE) is the average difference in views, ignoring
          direction. Lower is better. Spearman measures ranking, with 1
          indicating perfect agreement.
        </p>
        {ridge && (
          <p>
            Ridge ranked posts slightly better than the recent average. The
            difference has no established statistical significance. Ridge had
            higher absolute error in both views and log views.
          </p>
        )}
        <ErrorTable
          data={
            ridge ? { ridge: m.full.ridge, average: m.full.average } : m.full
          }
        />
        <h3>Same posts for all three methods</h3>
        <p className="muted">
          {m.llm.model} returned {number(m.llm.completed)} usable estimates from{" "}
          {number(m.llm.requested)} requests. {number(m.llm.failed)} failed. A
          small or selective sample may distort comparisons.
        </p>
        {m.common && (
          <ErrorTable
            data={
              ridge
                ? {
                    ridge: m.common.model,
                    average: m.common.average,
                    llm: m.common.llm,
                  }
                : m.common
            }
          />
        )}
      </section>
      <section className="panel ev-detail">
        <h2>Where the forecast struggles</h2>
        <p>
          {worst && (
            <>
              The largest average error by history was{" "}
              {number(worst[1].model.mae)} views for creators with {worst[0]}{" "}
              mature posts ({number(worst[1].model.n)} test cases).{" "}
            </>
          )}
          The individual interval averaged {number(m.interval.width)} views wide
          with an interval score of {number(m.interval.score, 1)}. The
          descriptive 95% interval for coverage is{" "}
          {m.interval.coverage_95.map(pct).join(" – ")}. Repeated creators and
          drift can make that interval too narrow.
        </p>
        {Object.entries(m.slices).map(([key, group]) => (
          <details key={key}>
            <summary>{names[key] ?? key}</summary>
            <div
              className="ev-scroll"
              role="region"
              aria-label={names[key]}
              tabIndex={0}
            >
              <table>
                <thead>
                  <tr>
                    <th>Group</th>
                    <th>Cases</th>
                    <th>Model MAE</th>
                    <th>Average MAE</th>
                    <th>Coverage</th>
                    <th>Width</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(group).map(([name, s]) => (
                    <tr key={name}>
                      <th>{key === "decision_at" ? day(name) : name}</th>
                      <td>{number(s.model.n)}</td>
                      <td>{number(s.model.mae, 1)}</td>
                      <td>{number(s.average.mae, 1)}</td>
                      <td>{pct(s.interval.coverage)}</td>
                      <td>{number(s.interval.width)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        ))}
      </section>
      <section id="replay" className="panel ev-detail">
        <h2>Historical spending replay</h2>
        <p>
          Only two decisions per budget support these totals. A reliable
          bootstrap comparison needs more dates. Removing Trend Scout left the
          observed totals unchanged at both budgets.
        </p>
        <div className="ev-summary">
          {m.replay
            .filter((r) => r.policy === "downside")
            .map((r) => {
              const match = (policy: string) =>
                m.replay.find(
                  (x) => x.policy === policy && x.budget === r.budget,
                );
              return (
                <div key={r.budget}>
                  <h3>₹{r.budget / 100000} lakh · observed views</h3>
                  {["recent", "downside", "followers"].map((k) => {
                    const row = match(k);
                    return (
                      row && (
                        <div key={k} className="row between">
                          <span>{names[k]}</span>
                          <b>{number(row.views)}</b>
                        </div>
                      )
                    );
                  })}
                </div>
              );
            })}
        </div>
        <p className="muted">
          Each policy gets the same eligible pool, one post per creator and a
          simulated fee schedule. The comparison uses archived subscriber rank
          with unknown snapshot timing. Missing posts contribute zero observed
          views. This archive may omit real deliveries.
        </p>
        {m.replay
          .filter((r) => r.policy === "downside")
          .map((r) => (
            <div key={r.budget}>
              <h3>{rupees(r.budget)} per decision</h3>
              <p>
                Across {r.n} {r.n === 1 ? "decision" : "decisions"}, the
                downside-aware plan had {r.wins} wins, {r.losses} losses and{" "}
                {r.ties} ties against the most followed creators.
                {r.bootstrap_95 && (
                  <>
                    {" "}
                    A cutoff bootstrap puts the 95% range for the mean
                    difference at{" "}
                    {r.bootstrap_95.map((v) => number(v)).join(" to ")} views.
                  </>
                )}
              </p>
              <ReplayTable
                rows={m.replay.filter((s) => s.budget === r.budget)}
              />
            </div>
          ))}
        <p className="muted">
          Totals span complete test windows. The last five rows vary a policy
          constraint, rank aggregation or tariff. Observed views do not measure
          sales, incremental lift or paid-campaign returns.
        </p>
      </section>
    </>
  );
}

export default function EvidencePage() {
  const b = runtime();
  const m: Results | null = b.development
    ? null
    : read(runtimeDir(), "metrics.json");
  const readiness = b.development
    ? null
    : read(runtimeDir(), "data_readiness.json");
  const winner = b.development
    ? null
    : read(runtimeDir(), "manifest.json").selection.winner;
  const model = winner === "ridge" ? "Ridge" : "Tweedie";
  const cards = [
    {
      label: m ? model + " forecast" : "Recent average",
      icon: ChartNoAxesColumn,
      unit: "Mean absolute error",
      value: m ? number(m.full.model.mae) + " views" : null,
      detail: m
        ? "Compared with " +
          number(m.full.average.mae) +
          " for the recent average. Lower error is better."
        : "Compare the trained forecast with the last five mature posts for each creator.",
    },
    {
      label: "Gemini baseline",
      icon: Sparkles,
      unit: "Error on the common sample",
      value: m?.common ? number(m.common.llm.mae) + " views" : null,
      detail: m?.common
        ? "Recent average error was " +
          number(m.common.average.mae) +
          " on the same " +
          number(m.common.llm.n) +
          " posts."
        : "Ask Gemini to predict from the same anonymous history without seeing the model forecast.",
    },
    {
      label: "Individual ranges",
      icon: ScanLine,
      unit: "Observed coverage",
      value: m ? number(100 * m.interval.coverage, 2) + "%" : null,
      detail: m
        ? "Target 80% across " +
          number(m.interval.n) +
          " later posts. Campaign totals use separate scenarios."
        : "Check how often later outcomes fall inside the individual 80% range and how wide it is.",
    },
    {
      label: "Spending replay",
      icon: Coins,
      unit: "Same pool and simulated fees",
      value: m ? "Two dates" : null,
      detail: m
        ? "Recent averages led at both budgets. The downside plan beat follower rank at ₹10 lakh and trailed at ₹6 lakh."
        : "Replay ₹10 lakh and ₹6 lakh plans against the most followed creators under matching constraints.",
    },
  ];
  const source = repo + "/blob/main";
  return (
    <>
      <Header development={b.development} evaluation />
      <main className="workspace evidence" data-testid="evidence">
        <div className="row between ev-top">
          <a href="/" className="ev-link">
            <ArrowLeft size={16} />
            Planner
          </a>
          <span className="row ev-status">
            {m ? <CircleCheck size={16} /> : <CircleDashed size={16} />}
            {m ? "Historical test complete" : "Real evaluation pending"}
          </span>
        </div>
        <h1>Forecast evidence</h1>
        <p className="ev-deck muted">
          {m
            ? "Day 7 organic views on " +
              number(m.full.model.n) +
              " later posts from " +
              number(m.splits.test.creators) +
              " creators."
            : "The planner uses synthetic examples. Real results will appear here after training on public posts."}
        </p>
        {m && (
          <section className="ev-verdict">
            <div>
              <h2>The recent average had lower error</h2>
              <p>
                Mean absolute error in Day 7 views, conditional on observing the
                next post. Compare the recent average before approving a plan.
              </p>
            </div>
            <div>
              <span>{model}</span>
              <strong>{number(m.full.model.mae)}</strong>
            </div>
            <div>
              <span>Recent average</span>
              <strong>{number(m.full.average.mae)}</strong>
            </div>
          </section>
        )}
        <section className="panel ev-timeline" aria-labelledby="ev-method">
          <div className="row between">
            <h2 id="ev-method">
              <CalendarDays size={19} />
              Chronological test
            </h2>
            <span className="muted">
              {m ? "Decision dates · UTC" : "Evaluation design"}
            </span>
          </div>
          <ol>
            {periods.map(([key, title, description], idx) => {
              const p = m?.splits[key];
              return (
                <li key={key}>
                  <span className="ev-step">0{idx + 1}</span>
                  <div>
                    <strong>{title}</strong>
                    <span>
                      {p
                        ? day(p.start) +
                          (p.end !== p.start ? " & " + day(p.end) : "")
                        : description}
                    </span>
                    {p && (
                      <small>
                        {number(p.n)} posts · {number(p.creators)} creators
                      </small>
                    )}
                  </div>
                </li>
              );
            })}
          </ol>
          {m && (
            <p className="ev-method">
              The original calendar check failed. We used six cutoffs across
              separate runs, each with a complete seven-day search window. Prior
              labels matured after eight days. Later activity helped select
              these dates, which can bias results. {model} had the lowest tuning
              RMSE among supervised candidates. The recent average was a
              separate benchmark.
            </p>
          )}
        </section>
        <section className="ev-cards" aria-label="Evaluation checks">
          {cards.map(({ label, icon: Icon, value, detail, unit }) => (
            <article className="panel" key={label}>
              <h2>
                <Icon size={19} />
                {label}
              </h2>
              {value ? (
                <>
                  <span className="ev-unit muted">{unit}</span>
                  <strong className="ev-score">{value}</strong>
                </>
              ) : null}
              <p className="muted">{detail}</p>
            </article>
          ))}
        </section>
        {m && <ResultsDetail m={m} ridge={winner === "ridge"} />}
        <section className="panel ev-detail">
          <h2>What the data can tell us</h2>
          <p>
            {readiness && (
              <>
                The {winner === "ridge" ? "Ridge" : "Tweedie"} model used SMTPD
                histories. Publication lookup confirmed{" "}
                {number(readiness.counts.public)} public posts from{" "}
                {number(readiness.counts.cohort)} requested. The search window
                was {readiness.window_days} days.{" "}
              </>
            )}
            Each forecast assumes a next post is observed. Day 7 counts become
            usable after one additional day. Archive curation, later
            public-status checks and repeated creators can bias the result.
          </p>
          <p>
            Historical organic performance cannot verify sponsorship effects,
            delivery compliance, buyer location or audience age. Campaign fees
            and availability are simulated.
          </p>
          <div className="ev-foot">
            <a className="ev-link" href={source + "/docs/MODEL.md"}>
              Model and tests <ArrowUpRight size={15} />
            </a>
            <a className="ev-link" href={source + "/docs/DATA.md"}>
              Data and limitations <ArrowUpRight size={15} />
            </a>
            <a
              className="ev-link"
              href={source + "/docs/ADAPTIVE_CALENDAR_PROTOCOL.md"}
            >
              Calendar protocol <ArrowUpRight size={15} />
            </a>
          </div>
          {m && (
            <p className="muted ev-commit">
              Model {b.manifest.model_version} · Training commit{" "}
              {b.manifest.code_sha}
            </p>
          )}
        </section>
      </main>
    </>
  );
}
