"use client";
import { useEffect, useState, useMemo, useRef } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { motion, MotionConfig } from "motion/react";
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  Download,
  FileText,
  History,
  Lock,
  LockOpen,
  Send,
  ShieldCheck,
  SlidersHorizontal,
  TrendingUp,
  ChartNoAxesColumn,
  Users,
  UserMinus,
  X,
  LoaderCircle,
  Undo2,
} from "lucide-react";
import type { Runtime } from "../lib/bundle";
import {
  audit,
  hash,
  inventory,
  lambda,
  priceSweep,
  recent,
  solve,
  tariff,
  type Candidate,
  type Policy,
} from "../lib/engine/allocate";
import {
  assessments,
  calculate,
  day,
  diff,
  exportPlan,
  fmt,
  label,
  limitation,
  direction,
  revise,
  rs,
  start,
  type Draft,
} from "../lib/plan";
import { money, risks, type Intent } from "../lib/intent";
import Brief from "./Brief";
import Header from "./Header";

type Panel =
  | "history"
  | "review"
  | "settings"
  | "approve"
  | "alternative"
  | "facts"
  | "approved"
  | "";
const colors = [
  "#86c7ad",
  "#efae78",
  "#a69bdd",
  "#e8c56b",
  "#78bcc6",
  "#e39eae",
  "#a3c479",
];
const color = (alias: string) => colors[hash(alias) % colors.length];
const toggle = (xs: string[], id: string) =>
  xs.includes(id) ? xs.filter((x) => x !== id) : [...xs, id];
const signs = (n: number, unit = fmt) =>
  (n >= 0 ? "+" : "−") + unit(Math.abs(n));
const span = (xs: number[]) => xs.map(fmt).join(" – ");
function Avatar({ id }: { id: string }) {
  const i = Number(id.slice(1));
  return (
    <svg
      width="36"
      height="36"
      className="avatar"
      viewBox="0 0 36 36"
      aria-hidden
      style={{ background: color(id) }}
    >
      <g transform={`rotate(${i * 45} 18 18)`}>
        <ellipse cx="18" cy="9" rx={6 + (i % 7)} ry="13" fill="#ffffff98" />
        <path d="M-2 30Q18 1 38 30V39H-2Z" fill="#193f3ad9" />
        <circle cx="18" cy="17" r={5 + (i % 4)} fill="white" opacity=".85" />
      </g>
    </svg>
  );
}
export default function Desk({ b }: { b: Runtime }) {
  const [history, setHistory] = useState<Draft[]>([]),
    [version, select] = useState(""),
    [text, setText] = useState(""),
    [edit, setEdit] = useState("");
  const [panel, show] = useState<Panel>(""),
    [focus, setFocus] = useState(""),
    [notice, say] = useState(""),
    [error, warn] = useState(""),
    [busy, setBusy] = useState(false);
  const [quote, setQuote] = useState(""),
    [search, find] = useState("");
  const storage =
    "backed-v3-" +
    b.manifest.model_version +
    "-" +
    hash(JSON.stringify(b.manifest.checksums));
  const activeRequest = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const key = (x: Draft) => x.id + "/" + x.version;
  const draft = history.find((x) => key(x) === version);
  const terms = draft?.terms;
  const plan = useMemo(() => (terms ? calculate(b, terms) : null), [b, terms]);
  const previous = history.find(
    (x) => x.id === draft?.id && x.version === draft.version - 1,
  );
  const change =
    previous && plan ? diff(calculate(b, previous.terms), plan) : null;
  const topics = useMemo(
    () =>
      [...new Set(b.creators.map((c) => c.topic))].sort(
        (a, t) =>
          b.creators.filter((c) => c.topic === t).length -
          b.creators.filter((c) => c.topic === a).length,
      ),
    [b],
  );
  const lookup = (alias: string) => b.creators.find((c) => c.alias === alias)!;
  const selected = lookup(focus);
  const alt = useMemo(() => {
    if (!terms || !plan || !focus || panel !== "alternative") return;
    const result = calculate(b, {
      ...terms,
      locks: [...new Set([...terms.locks, focus])],
    });
    return {
      result,
      delta: diff(plan, result),
      sweep: priceSweep(b.creators, terms, focus),
    };
  }, [b, terms, focus, plan, panel]);
  const agents = useMemo(
    () => (draft && plan ? assessments(b, draft, plan) : []),
    [b, draft, plan],
  );
  const clarification = useMemo(() => {
    if (!terms || plan?.reason || !plan || terms.risk !== "balanced") return;
    const safer = calculate(b, { ...terms, risk: "cautious" });
    const n = diff(plan, safer).added.length;
    return n || Math.abs(safer.spend - plan.spend) >= terms.budget * 0.05
      ? safer
      : null;
  }, [terms, b, plan]);
  useEffect(() => {
    document.body.dataset.interactive = "true";
    try {
      const saved = JSON.parse(localStorage.getItem(storage) ?? "[]");
      if (Array.isArray(saved))
        setHistory(
          saved.filter(
            (x) => x.model === b.manifest.model_version && x.terms && x.version,
          ),
        );
    } catch {
      warn("Browser storage unavailable. Export your plan before leaving.");
    }
  }, [b.manifest.model_version, storage]);
  function toast(s: string) {
    say(s);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => say(""), 3800);
  }
  function save(x: Draft) {
    const items = [x, ...history.filter((y) => key(y) !== key(x))].slice(
      0,
      100,
    );
    setHistory(items);
    select(key(x));
    show("");
    warn("");
    try {
      localStorage.setItem(storage, JSON.stringify(items));
    } catch {
      toast("Storage full. Export before closing.");
    }
  }
  function update(patch: Partial<Policy>, description: string) {
    activeRequest.current++;
    if (!draft) return;
    const x = revise(draft, patch, description);
    if (JSON.stringify(x.terms) === JSON.stringify(draft.terms)) {
      show("");
      return;
    }
    x.version =
      1 +
      Math.max(
        ...history.filter((h) => h.id === draft.id).map((h) => h.version),
      );
    save(x);
    toast("Saved v" + x.version + " · " + description);
  }
  function examine(id: string, mode: Panel = "review") {
    setFocus(id);
    setQuote(String(terms?.quotes[id] ?? tariff(id)));
    find("");
    show(mode);
  }
  function compare(id?: string) {
    const alias = id ?? plan?.others[0]?.alias;
    if (!alias || !plan?.others.some((c) => c.alias === alias)) {
      if (
        id &&
        b.creators.some((c) => c.alias === id) &&
        !plan?.offers.some((o) => o.alias === id)
      ) {
        examine(id, "alternative");
        return;
      }
      toast("Choose a creator outside the selected plan.");
      return;
    }
    examine(alias, "alternative");
  }
  function openDraft(d: Draft) {
    activeRequest.current++;
    select(key(d));
    show("");
    warn("");
    setEdit("");
  }
  async function ask(local = false) {
    if (busy) return;
    const original = (draft ? edit : text).trim();
    if (original.length < 2) {
      warn("Describe a campaign or choose an example.");
      return;
    }
    setBusy(true);
    const token = ++activeRequest.current;
    warn("");
    try {
      const version = draft?.version ?? 0;
      const res = await fetch("/api/brief", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version, text: original, local }),
        signal: AbortSignal.timeout(18000),
      });
      const data = await res.json();
      if (token !== activeRequest.current) return;
      if (!res.ok || data.version !== version) throw Error();
      const i: Intent = data.intent;
      if (!draft) {
        save(start(original, i, data.source, b.manifest.model_version));
        window.scrollTo(0, 0);
      } else {
        const id = i.alias;
        switch (i.action) {
          case "compare_creator":
            compare(id ?? undefined);
            break;
          case "lock_creator":
            if (id)
              update(
                { locks: [...new Set([...draft.terms.locks, id])] },
                "Locked " + id,
              );
            break;
          case "exclude_creator":
            if (id)
              update(
                { excluded: [...new Set([...draft.terms.excluded, id])] },
                "Excluded " + id,
              );
            break;
          case "set_budget":
            if (i.budget) update({ budget: i.budget }, "Budget revised");
            break;
          case "revise_topic":
            if (i.topic) update({ topics: [i.topic] }, "Topic revised");
            break;
          case "change_risk":
            if (i.risk) update({ risk: i.risk }, "Risk revised");
            break;
          case "request_approval":
            if (!plan?.reason) show("approve");
            break;
          case "explain_fact":
            show("facts");
            break;
          default:
            warn(
              "This edit isn’t supported. Use plan settings for budget, scope or risk.",
            );
            return;
        }
        setEdit("");
      }
    } catch {
      warn(
        "Couldn’t confirm this request. Check the amount or use local rules. Your plan is unchanged.",
      );
    } finally {
      setBusy(false);
    }
  }
  function download() {
    if (!draft?.approved || !plan) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(exportPlan(b, draft, plan), null, 2)], {
        type: "application/json",
      }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "Backed-v" + draft.version + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
    toast("Approved plan exported");
  }
  const alert = error && (
    <div className="error" role="alert">
      {error}{" "}
      <button type="button" className="link" onClick={() => ask(true)}>
        Try local rules
      </button>
    </div>
  );
  const exportButtons = (
    <div className="row">
      <button
        className="outline"
        onClick={() => {
          show("");
          setTimeout(() => window.print(), 200);
        }}
      >
        <FileText size={16} />
        Print / PDF
      </button>
      <button className="primary" onClick={download}>
        <Download size={16} />
        Export JSON
      </button>
    </div>
  );
  const button = (id: string) => {
    const locked = terms?.locks.includes(id);
    return (
      <button
        className={"icon " + (locked ? "active" : "")}
        title={locked ? "Unlock creator" : "Lock creator"}
        aria-label={(locked ? "Unlock " : "Lock ") + id}
        onClick={() =>
          update(
            { locks: toggle(terms!.locks, id) },
            (locked ? "Unlocked " : "Locked ") + id,
          )
        }
      >
        {locked ? <Lock size={16} /> : <LockOpen size={16} />}
      </button>
    );
  };
  const trial =
    plan?.others.find(
      (c) =>
        !solve(b.creators, { ...terms!, locks: [...terms!.locks, c.alias] })
          .reason,
    ) ?? plan?.others[0];
  return (
    <MotionConfig reducedMotion="user">
      <Header development={b.development} history={() => show("history")} />
      {!draft || !plan || !terms ? (
        <Brief
          busy={busy}
          value={text}
          set={setText}
          submit={() => ask()}
          error={alert}
          resume={history.length ? () => openDraft(history[0]) : undefined}
        />
      ) : (
        <main
          className="workspace"
          data-testid="workspace"
          data-source={draft.source}
          data-version={draft.version}
          data-views={plan.views}
          data-spend={plan.spend}
        >
          <div className="row between toolbar">
            <button
              className="link muted"
              onClick={() => {
                select("");
                setText("");
                warn("");
              }}
            >
              <ArrowLeft size={16} />
              New brief
            </button>
            <div className="row">
              <button className="outline" onClick={() => show("settings")}>
                <SlidersHorizontal size={16} />
                Edit plan
              </button>
              {draft.approved ? (
                exportButtons
              ) : (
                <button
                  disabled={!!plan.reason}
                  className="primary"
                  onClick={() => show("approve")}
                >
                  <Check size={17} />
                  Approve plan
                </button>
              )}
            </div>
          </div>
          <div className="row titleline">
            <h1>{label(terms.topics[0] ?? "All topics")} campaign</h1>
            <span className="tag">
              {draft.approved ? "Approved" : "Provisional"} · v{draft.version}
            </span>
          </div>
          <p className="subtitle">{draft.original}</p>
          <div className="contextline">
            Historical as of {day(b.asOf)} UTC ·{" "}
            {b.development ? "Development fixture" : "SMTPD"} · {draft.source} ·{" "}
            {terms.basis === "model" ? "Model forecast" : "Average comparison"}
            {!b.development && <> · Model {b.manifest.model_version}</>}
          </div>
          <motion.div
            key={version}
            initial={{ opacity: 0.8, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            <div className="stats">
              <div>
                <small>Planned spend</small>
                <strong>{rs(plan.spend)}</strong>
                <span>
                  of {rs(terms.budget)} · {rs(plan.unspent)} left
                </span>
              </div>
              <div>
                <small>
                  {terms.basis === "model"
                    ? "Forecast Day 7 views"
                    : "Recent-average views"}
                </small>
                <strong>{plan.reason ? "—" : fmt(plan.views)}</strong>
                <span>
                  {plan.offers.length} creators ·{" "}
                  {plan.offers.reduce((n, o) => n + o.posts, 0)} posts
                </span>
              </div>
              <div>
                <small>Campaign scenario range</small>
                <strong>{plan.reason ? "—" : span(plan.range)}</strong>
                <button className="link" onClick={() => show("facts")}>
                  How it’s calculated <ArrowUpRight size={15} />
                </button>
              </div>
            </div>
            {b.comparison && (
              <aside className="forecast-check">
                <span>
                  <b>Mean absolute error</b> · {fmt(b.comparison.model)} views
                  for the model vs {fmt(b.comparison.recent)} for the recent
                  average across {fmt(b.comparison.count)} posts. Lower is
                  better.
                </span>
                <a href="/evidence#errors">
                  Inspect results <ArrowUpRight size={14} />
                </a>
              </aside>
            )}
            {change && (
              <div className="change" role="status">
                <div>
                  <b>
                    v{draft.version} · {draft.description}
                  </b>{" "}
                  {signs(change.spend, rs)} · {signs(change.views)} views
                  <span>
                    {change.added.length
                      ? " Added " + change.added.join(", ")
                      : ""}
                    {change.removed.length
                      ? " Removed " + change.removed.join(", ")
                      : ""}
                    {change.resized.length
                      ? " Resized " + change.resized.join(", ")
                      : ""}
                  </span>
                </div>
                <button
                  className="link"
                  onClick={() =>
                    update(previous!.terms, "Restored v" + previous!.version)
                  }
                >
                  <Undo2 size={16} />
                  Undo
                </button>
              </div>
            )}
          </motion.div>
          <div className="grid">
            <section className="panel allocation">
              <div className="row between">
                <h2>Creator allocation</h2>
                <span className="muted small">
                  Simulated fees unless quoted
                </span>
              </div>
              {plan.reason ? (
                <div className="empty">
                  <Users />
                  <h3>Plan needs an adjustment</h3>
                  <p>
                    {plan.reason} Your budget is still {rs(terms.budget)}.
                  </p>
                  <button className="outline" onClick={() => show("settings")}>
                    Review constraints
                  </button>
                  {topics
                    .filter(
                      (t) =>
                        !terms.topics.includes(t) &&
                        !solve(b.creators, { ...terms, topics: [t] }).reason,
                    )
                    .slice(0, 2)
                    .map((t) => (
                      <button
                        className="outline"
                        key={t}
                        onClick={() => update({ topics: [t] }, "Topic changed")}
                      >
                        Try {t}
                      </button>
                    ))}
                </div>
              ) : (
                <>
                  <div
                    className="bar"
                    role="img"
                    aria-label="Share of budget per creator"
                  >
                    {plan.offers.map((o) => (
                      <div
                        title={o.alias + " · " + rs(o.price)}
                        key={o.alias}
                        style={{
                          width: (100 * o.price) / terms.budget + "%",
                          background: color(o.alias),
                        }}
                      />
                    ))}
                  </div>
                  <div className="tablerow th">
                    <span>Creator</span>
                    <span>Posts</span>
                    <span>Spend</span>
                    <span>Day 7 views</span>
                    <span />
                  </div>
                  {plan.offers.map((o) => (
                    <div className="tablerow" key={o.alias}>
                      <button
                        className="profile"
                        onClick={() => examine(o.alias)}
                      >
                        <Avatar id={o.alias} />
                        <span>
                          <b>{o.alias}</b>
                          <small>
                            {o.review ? "Review" : label(lookup(o.alias).topic)}
                          </small>
                        </span>
                      </button>
                      <span>{o.posts}</span>
                      <span>{rs(o.price)}</span>
                      <strong>{fmt(o.mean)}</strong>
                      <div className="row">
                        {button(o.alias)}
                        <button
                          className="icon"
                          aria-label={"Evidence " + o.alias}
                          onClick={() => examine(o.alias)}
                        >
                          <ChevronRight size={17} />
                        </button>
                      </div>
                    </div>
                  ))}
                  <div className="row between tableend">
                    <span>
                      {plan.binding.join(" · ") || "No additional cap binds"}
                    </span>
                    {trial && (
                      <button
                        className="link"
                        data-testid="why"
                        onClick={() => compare(trial.alias)}
                      >
                        Why not {trial.alias}? <ArrowRight size={16} />
                      </button>
                    )}
                  </div>
                </>
              )}
            </section>
            <aside>
              <section className="panel">
                <h2>Decision notes</h2>
                {agents.map(({ name, finding, action }, i) => {
                  const Icon = [TrendingUp, ChartNoAxesColumn, ShieldCheck][i];
                  return (
                    <div className="agent" key={name}>
                      <Icon size={19} />
                      <div>
                        <small>{name}</small>
                        <b>{finding}</b>
                        <p>{action}</p>
                      </div>
                    </div>
                  );
                })}
                <button className="link" onClick={() => show("facts")}>
                  See calculation details <ArrowUpRight size={15} />
                </button>
              </section>
              <section className="panel limits">
                {!plan.reason && (
                  <>
                    <h3>Suggested content</h3>
                    <p>{direction(draft)}</p>
                  </>
                )}
                <h3>Planning assumptions</h3>
                <p>
                  Next observed post within {b.manifest.event_window_days} days.
                  Catalog of {b.creators.length} creators.
                </p>
                <p>
                  {terms.topics.includes("lifestyle")
                    ? "Lifestyle is a broad content proxy. "
                    : ""}
                  {draft.audience !== "Unspecified"
                    ? "Audience request · " + draft.audience + ". "
                    : ""}
                  {limitation}
                </p>
                <p>
                  {plan.constraints.join(" · ")} · {label(terms.risk)} · Up to{" "}
                  {terms.maxPosts} post{terms.maxPosts === 2 ? "s" : ""} each
                </p>
                {draft.unsupported.map((t) => (
                  <p key={t}>{t}</p>
                ))}
                {plan.rounded && (
                  <p>
                    Quotes rounded up to ₹1,000 for capacity. Actual spend uses
                    exact rupees.
                  </p>
                )}
                {clarification && (
                  <button
                    className="link"
                    onClick={() =>
                      update({ risk: "cautious" }, "Cautious plan")
                    }
                  >
                    Prefer a cautious split at {rs(clarification.spend)}?{" "}
                    <ArrowRight size={15} />
                  </button>
                )}
              </section>
            </aside>
          </div>
          <form
            className="ask"
            onSubmit={(e) => {
              e.preventDefault();
              ask();
            }}
          >
            <div className="row">
              <input
                value={edit}
                maxLength={600}
                onChange={(e) => setEdit(e.target.value)}
                aria-label="Revise plan"
                placeholder="Ask why, lock a creator or change the budget…"
              />
              <button
                aria-label="Send revision"
                className="primary"
                disabled={busy}
              >
                {busy ? (
                  <LoaderCircle className="spin" size={17} />
                ) : (
                  <Send size={17} />
                )}
              </button>
            </div>
            {alert}
            <div className="chips">
              {terms.budget !== 600000 && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => update({ budget: 600000 }, "Budget cut")}
                >
                  Cut to ₹6 lakh
                </button>
              )}
              {trial && (
                <button type="button" onClick={() => compare(trial.alias)}>
                  Why not this creator?
                </button>
              )}
              <button
                type="button"
                onClick={() =>
                  update(
                    { basis: terms.basis === "model" ? "recent" : "model" },
                    "Scoring basis changed",
                  )
                }
              >
                {terms.basis === "model"
                  ? "Compare recent average"
                  : "Use model"}
              </button>
            </div>
          </form>
        </main>
      )}
      <Dialog.Root
        open={!!panel}
        onOpenChange={(v) => {
          if (!v) show("");
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="overlay" />
          <Dialog.Content className="drawer" aria-describedby={undefined}>
            <div className="row between">
              <Dialog.Title>
                {
                  {
                    history: "Plan history",
                    review: "Creator evidence",
                    alternative: "Forced inclusion",
                    approve: "Approve this version?",
                    approved: "Plan approved",
                    settings: "Edit assumptions",
                    facts: "Calculation details",
                    "": "",
                  }[panel]
                }
              </Dialog.Title>
              <Dialog.Close className="icon" aria-label="Close">
                <X size={20} />
              </Dialog.Close>
            </div>
            {panel === "history" && (
              <>
                <p>Saved on this browser. Up to 100 versions.</p>
                {!history.length && <p>No saved plans yet.</p>}
                {history.map((x) => (
                  <button
                    key={key(x)}
                    className="historic"
                    onClick={() => openDraft(x)}
                  >
                    <History size={18} />
                    <span>
                      {x.original}
                      <small>
                        v{x.version} · {rs(x.terms.budget)} ·{" "}
                        {x.approved ? "Approved" : "Draft"}
                      </small>
                    </span>
                  </button>
                ))}
              </>
            )}
            {draft && plan && terms && (
              <>
                {panel === "settings" && (
                  <Settings d={draft} topics={topics} update={update} />
                )}
                {panel === "review" && selected && (
                  <>
                    <Profile c={selected} b={b} />
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        const n = Number(quote);
                        if (Number.isSafeInteger(n) && n > 0 && n <= 10000000)
                          update(
                            { quotes: { ...terms.quotes, [focus]: n } },
                            "Quote updated",
                          );
                      }}
                    >
                      <label>Per-post quote in rupees</label>
                      <div className="row">
                        <input
                          aria-label="Per-post quote"
                          type="number"
                          min="1"
                          max="10000000"
                          required
                          value={quote}
                          onChange={(e) => setQuote(e.target.value)}
                        />
                        <button className="outline">Save quote</button>
                      </div>
                    </form>
                    <div className="row actions">
                      {button(focus)}
                      <button
                        className="outline"
                        onClick={() =>
                          update(
                            { excluded: [...terms.excluded, focus] },
                            "Excluded " + focus,
                          )
                        }
                      >
                        <UserMinus size={16} />
                        Exclude
                      </button>
                      {trial && (
                        <button
                          className="primary"
                          onClick={() => compare(trial.alias)}
                        >
                          Alternatives
                        </button>
                      )}
                    </div>
                  </>
                )}
                {panel === "alternative" && alt && selected && (
                  <>
                    <label>Choose an alternative</label>
                    <input
                      aria-label="Find an alternative"
                      placeholder="Search by alias"
                      value={search}
                      onChange={(e) => find(e.target.value)}
                    />
                    <select
                      aria-label="Alternative creator"
                      value={focus}
                      onChange={(e) => setFocus(e.target.value)}
                    >
                      {[
                        selected,
                        ...plan.others.filter(
                          (c) =>
                            c.alias !== focus &&
                            c.alias.includes(search.toUpperCase()),
                        ),
                      ].map((c) => (
                        <option key={c.alias} value={c.alias}>
                          {c.alias} ·{" "}
                          {rs(terms.quotes[c.alias] ?? tariff(c.alias))}
                        </option>
                      ))}
                    </select>
                    <h3>Why not {focus}?</h3>
                    {alt.result.reason ? (
                      <p className="error">{alt.result.reason}</p>
                    ) : (
                      <>
                        <p data-testid="displacement">
                          {alt.delta.removed.length
                            ? "Displaces " + alt.delta.removed.join(", ") + "."
                            : "No displacement."}{" "}
                          {alt.delta.added.length
                            ? "Adds " + alt.delta.added.join(", ") + "."
                            : ""}{" "}
                          {alt.delta.resized.length
                            ? "Resizes " + alt.delta.resized.join(", ") + "."
                            : ""}
                        </p>
                        <div className="compare">
                          <span>Current</span>
                          <span>With {focus}</span>
                          <span>Change</span>
                          <b>{rs(plan.spend)}</b>
                          <b>{rs(alt.result.spend)}</b>
                          <b>{signs(alt.delta.spend, rs)}</b>
                          <b>{fmt(plan.views)}</b>
                          <b>{fmt(alt.result.views)}</b>
                          <b>{signs(alt.delta.views)}</b>
                        </div>
                        <p>
                          Spend and expected Day 7 views. The risk-adjusted
                          score changes by{" "}
                          {signs(alt.result.utility - plan.utility)}.
                        </p>
                        <p>
                          Scenario range moves from {span(plan.range)} to{" "}
                          {span(alt.result.range)} views. Binding rules ·{" "}
                          {alt.result.binding.join(", ")}
                        </p>
                        <button
                          className="primary"
                          onClick={() =>
                            update(
                              { locks: [...new Set([...terms.locks, focus])] },
                              "Required " + focus,
                            )
                          }
                        >
                          Use this plan <ArrowRight size={16} />
                        </button>
                      </>
                    )}
                    <h3>What would change the choice?</h3>
                    <p>
                      {alt.sweep.prices.length
                        ? "Highest tested entry price " +
                          rs(alt.sweep.prices.at(-1)!) +
                          " per post."
                        : "No entry on the tested grid."}{" "}
                      Steps of {rs(alt.sweep.step)} up to {rs(alt.sweep.top)}.{" "}
                      {alt.sweep.nonmonotone ? "Selection has gaps." : ""}
                    </p>
                    <p>
                      Other constraints stay fixed. This is a planning scenario.
                    </p>
                    <button className="link" onClick={() => examine(focus)}>
                      Inspect creator evidence <ArrowRight size={16} />
                    </button>
                  </>
                )}
                {panel === "facts" && (
                  <>
                    <h3>Where the numbers come from</h3>
                    <p>
                      {rs(plan.spend)} in fees + {rs(plan.unspent)} unspent ={" "}
                      {rs(terms.budget)} ceiling.{" "}
                      {plan.rounded
                        ? "Quotes use conservative upward rounding."
                        : "Exact allocation on the supported grid."}
                    </p>
                    <p>
                      {fmt(plan.views)} views sums unrounded{" "}
                      {terms.basis === "model"
                        ? "count forecasts"
                        : "recent averages"}
                      . Each offer’s score subtracts {lambda[terms.risk] * 100}%
                      of downside to its lower reference. Two posts assume
                      linear views and a shared creator shock.
                    </p>
                    <h3>Scenario sensitivity</h3>
                    <p>
                      Independent shocks · {span(plan.range)}
                      <br />
                      Shared shock · {span(plan.shared)}
                    </p>
                    <p>
                      400 draws from {b.shocks.support} earlier calibration
                      residuals, summed before taking the 10th and 90th
                      percentiles. Portfolio coverage is untested.
                    </p>
                    <p>
                      {b.manifest.model_version} · calibrated by{" "}
                      {day(b.calibration.available_at)}.{" "}
                      {b.development
                        ? "Constructed fixture only."
                        : "SMTPD · archived subscriber rank has unknown snapshot timing."}
                    </p>
                    <p>
                      {limitation} Archived creative can change after
                      publication.
                    </p>
                    <a className="link" href="/evidence">
                      Review evaluation <ArrowRight size={15} />
                    </a>
                  </>
                )}
                {panel === "approve" && (
                  <>
                    <h3>
                      v{draft.version} · {rs(plan.spend)}
                    </h3>
                    <p>
                      {plan.offers.length} creators · {fmt(plan.views)} expected
                      views.{" "}
                      {plan.reviewSpend
                        ? rs(plan.reviewSpend) +
                          " of this plan requires review."
                        : ""}
                    </p>
                    <p>
                      Approval records these assumptions on this device. No
                      creators will be contacted and no money will be spent.
                    </p>
                    <button
                      className="primary"
                      onClick={() => {
                        save({ ...draft, approved: new Date().toISOString() });
                        show("approved");
                      }}
                    >
                      <Check size={18} />
                      Confirm approval
                    </button>
                  </>
                )}
                {panel === "approved" && (
                  <>
                    <p>
                      Version {draft.version} is saved on this device. Any
                      change creates a fresh draft.
                    </p>
                    {exportButtons}
                  </>
                )}
              </>
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
      {notice && (
        <div className="toast" role="status">
          {notice}
        </div>
      )}
    </MotionConfig>
  );
}
function Profile({ c, b }: { c: Candidate; b: Runtime }) {
  const verdict = audit(c),
    avg = recent(c);
  return (
    <>
      <div className="row profilehead">
        <Avatar id={c.alias} />
        <h3>
          {c.alias} · {label(c.topic)}
        </h3>
      </div>
      <small>
        {b.development ? "Fixture history" : "Mature history"} · {c.count} posts
        through {day(c.latest)}
      </small>
      <div className="spark">
        {c.history.map((v, i) => (
          <div
            key={i}
            title={fmt(v) + " views"}
            style={{
              height: Math.max(2, (100 * v) / Math.max(...c.history, 1)) + "%",
            }}
          />
        ))}
      </div>
      <small>{c.history.map(fmt).join(" · ")} views, oldest first</small>
      <h3>{fmt(c.mean)} expected views</h3>
      <p>
        {signs(c.mean - avg)} vs {fmt(avg)} recent average · {fmt(c.median!)}{" "}
        typical median
      </p>
      <div className="note">
        <b>
          {fmt(c.lower)} – {fmt(c.upper!)} views
        </b>
        <p>
          Individual Day 7 interval · nominal 80%, conditional on an observed
          post. Temporal drift can change coverage.
          {c.upper != null && (c.mean > c.upper || c.mean < c.lower) && (
            <>
              {" "}
              The mean falls outside this range. Separate models estimate the
              mean and the interval. Check the recent average before booking.
            </>
          )}
        </p>
      </div>
      <h3>{label(verdict.state)}</h3>
      <p>
        {verdict.reasons.join(". ") || "Meets current support rules."}{" "}
        {verdict.state === "review"
          ? "Review exposure is capped. Variation can be genuine."
          : ""}
      </p>
      <p>
        {b.manifest.model_version} ·{" "}
        {b.development
          ? "Constructed example"
          : "SMTPD, anonymous creator history"}
        . {limitation}
      </p>
    </>
  );
}
function Settings({
  d,
  topics,
  update,
}: {
  d: Draft;
  topics: string[];
  update: (p: Partial<Policy>, description: string) => void;
}) {
  const [p, set] = useState(d.terms),
    [amount, enter] = useState(String(d.terms.budget)),
    [error, warn] = useState("");
  return (
    <form
      className="settings"
      onSubmit={(e) => {
        e.preventDefault();
        try {
          const budget = money("₹" + amount);
          if (!budget) throw Error();
          update({ ...p, budget }, "Assumptions updated");
        } catch {
          warn("Enter a valid budget up to ₹1 crore.");
        }
      }}
    >
      <label>
        Budget in rupees
        <input
          required
          value={amount}
          onChange={(e) => enter(e.target.value)}
        />
      </label>
      <label>
        Historical topic
        <select
          value={p.topics[0] ?? ""}
          onChange={(e) =>
            set({ ...p, topics: e.target.value ? [e.target.value] : [] })
          }
        >
          <option value="">All supported topics</option>
          {[...new Set([...p.topics, ...topics])].map((t) => (
            <option key={t} value={t}>
              {label(t)}
            </option>
          ))}
        </select>
      </label>
      <label>Downside preference</label>
      <div className="seg">
        {risks.map((r) => (
          <button
            key={r}
            type="button"
            aria-pressed={p.risk === r}
            onClick={() => set({ ...p, risk: r })}
          >
            {label(r)}
          </button>
        ))}
      </div>
      <small>
        Deduct {lambda[p.risk] * 100}% of the gap to the lower reference.
      </small>
      <div className="row">
        <label>
          Creator cap %
          <input
            type="number"
            min={1}
            max={100}
            required
            value={p.cap}
            onChange={(e) => set({ ...p, cap: Number(e.target.value) })}
          />
        </label>
        <label>
          Review cap %
          <input
            type="number"
            min={0}
            max={100}
            required
            value={p.reviewCap}
            onChange={(e) => set({ ...p, reviewCap: Number(e.target.value) })}
          />
        </label>
      </div>
      <label>
        <input
          type="checkbox"
          checked={p.maxPosts === 2}
          onChange={(e) => set({ ...p, maxPosts: e.target.checked ? 2 : 1 })}
        />{" "}
        Allow two posts per creator
      </label>
      <label>
        <input
          type="checkbox"
          checked={p.trend}
          onChange={(e) => set({ ...p, trend: e.target.checked })}
        />{" "}
        Prioritize trending topics in shortlist
      </label>
      {(["locks", "excluded"] as const).map((k) => (
        <div key={k} className="chips">
          {p[k].map((id) => (
            <button
              type="button"
              key={id}
              onClick={() => set({ ...p, [k]: toggle(p[k], id) })}
            >
              {k} · {id} ×
            </button>
          ))}
        </div>
      ))}
      {error && <p className="error">{error}</p>}
      <button className="primary">
        Recalculate plan <ArrowRight size={16} />
      </button>
    </form>
  );
}
