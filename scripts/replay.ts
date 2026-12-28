import { readFileSync, writeFileSync } from "node:fs";
import {
  type Candidate,
  inventory,
  makeOffer,
  policy,
  solve,
  sum,
} from "../lib/engine/allocate";

type Row = Candidate & { actual: number | null; status: string };
type Cutoff = { as_of: string; creators: Row[] };
const observed = "observed_post_with_outcome";
const statuses = [
  observed,
  "right_censored",
  "no_observed_post_with_complete_window",
  "unavailable_outcome",
];
const policies = [
  "followers",
  "recent",
  "point",
  "downside",
  "no_trend",
  "no_review",
  "rank_low",
  "flat_downside",
  "flat_followers",
];
function decision({ as_of, creators }: Cutoff, budget: number, name: string) {
  const p = policy(budget);
  if (name === "recent") {
    p.basis = "recent";
    p.risk = "exploratory";
  }
  if (name === "point") p.risk = "exploratory";
  if (name === "no_trend") p.trend = false;
  if (name === "no_review") p.reviewCap = 100;
  if (name.startsWith("flat"))
    p.quotes = Object.fromEntries(creators.map((c) => [c.alias, 125000]));
  // Freeze candidate universe before revealing delivery or outcomes.
  const pool = inventory(creators, p);
  let aliases: string[] = [];
  if (name.endsWith("followers") || name === "rank_low") {
    const rank = (c: Candidate) =>
      name === "rank_low" ? (c.rank_low ?? c.rank) : c.rank;
    let used = 0,
      review = 0;
    for (const c of pool.sort(
      (a, b) => rank(b) - rank(a) || a.alias.localeCompare(b.alias),
    )) {
      const o = makeOffer(c, 1, p);
      if (
        used + o.price > budget ||
        o.price * 100 > budget * p.cap ||
        (o.review && (review + o.price) * 100 > budget * p.reviewCap)
      )
        continue;
      aliases.push(c.alias);
      used += o.price;
      if (o.review) review += o.price;
    }
  } else aliases = solve(pool, p).offers.map((o) => o.alias);
  const selected = creators.filter((c) => aliases.includes(c.alias));
  const costs = selected.map((c) => makeOffer(c, 1, p).price),
    spend = sum(costs);
  const delivered = selected.filter((c) => c.status === observed);
  const views = sum(delivered.map((c) => c.actual!));
  return {
    policy: name,
    budget,
    as_of,
    spend,
    unspent: budget - spend,
    views,
    per_rupee: views / Math.max(1, spend),
    concentration: Math.max(0, ...costs) / Math.max(1, spend),
    selected: selected.length,
    observed: delivered.length,
    statuses: Object.fromEntries(
      statuses.map((s) => [s, selected.filter((c) => c.status === s).length]),
    ),
    aliases,
  };
}
function interval(deltas: number[]) {
  if (deltas.length < 3) return null;
  let seed = 2027;
  const next = () =>
    ((seed = Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  const means = Array.from(
    { length: 500 },
    () =>
      sum(deltas.map(() => deltas[Math.floor(next() * deltas.length)])) /
      deltas.length,
  ).sort((a, b) => a - b);
  return [means[12], means[487]];
}
export function replay(cutoffs: Cutoff[]) {
  const budgets = [1000000, 600000];
  for (const window of cutoffs)
    for (const c of window.creators) {
      if (
        !statuses.includes(c.status) ||
        (c.status === observed &&
          (c.actual === null || !Number.isFinite(c.actual) || c.actual < 0))
      )
        throw Error("Invalid replay outcome");
    }
  const supported = cutoffs.filter(
    (w) =>
      w.creators.length &&
      !w.creators.some((c) => c.status === "right_censored"),
  );
  const rows = supported.flatMap((c) =>
    budgets.flatMap((b) => policies.map((n) => decision(c, b, n))),
  );
  const summary = budgets.flatMap((budget) =>
    policies.map((policy) => {
      const a = rows.filter((r) => r.budget === budget && r.policy === policy);
      const base = rows.filter(
        (r) =>
          r.budget === budget &&
          r.policy ===
            (policy.startsWith("flat") ? "flat_followers" : "followers"),
      );
      const diff = a.map((r, i) => r.views - base[i].views),
        views = sum(a.map((r) => r.views)),
        spend = sum(a.map((r) => r.spend));
      return {
        policy,
        budget,
        n: a.length,
        views,
        spend,
        wins: diff.filter((x) => x > 0).length,
        losses: diff.filter((x) => x < 0).length,
        ties: diff.filter((x) => x === 0).length,
        coverage:
          sum(a.map((r) => r.observed)) /
          Math.max(1, sum(a.map((r) => r.selected))),
        per_rupee: views / Math.max(1, spend),
        minimum_views: a.length ? Math.min(...a.map((r) => r.views)) : 0,
        bootstrap_95: interval(diff),
      };
    }),
  );
  const main = summary.filter((a) =>
    ["followers", "downside"].includes(a.policy),
  );
  const measured =
    main.every((a) => a.n && a.spend) && main.some((a) => a.coverage > 0);
  return {
    status: measured ? "complete" : "blocked_required",
    rows,
    summary,
    excluded_cutoffs: cutoffs.length - supported.length,
    interpretation:
      "Observed yield only. Missing deliveries contribute no observed views. Corpus absence does not prove non-delivery. Bootstrap resamples cutoff differences vs rank, assuming independent cutoffs.",
  };
}
if (process.argv[1]?.endsWith("replay.ts")) {
  const data = JSON.parse(readFileSync(process.argv[2], "utf8"));
  writeFileSync(process.argv[3], JSON.stringify(replay(data.cutoffs)));
}
