import { type Runtime } from "./bundle";
import {
  type Policy,
  policy,
  solve,
  recent,
  sum,
  audit,
  inventory,
  tariff,
  makeOffer,
  lambda,
  hash,
} from "./engine/allocate";
import { distribution } from "./engine/inference";
import { type Intent } from "./intent";
export const fmt = (n: number) => Math.round(n).toLocaleString("en-IN");
export const rs = (n: number) => "₹" + fmt(n);
export const label = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const day = (s: string) =>
  new Date(s).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
export const limitation =
  "Organic post patterns only. Sponsor effects, booking, audience age and geography are unverified.";
export function direction(d: Draft) {
  const topic = d.terms.topics[0];
  if (topic === "lifestyle" && /sunscreen/i.test(d.original))
    return "Show a morning skincare routine before a day on campus.";
  if (topic === "technology")
    return "Demonstrate one product feature in a familiar daily routine.";
  if (topic === "gaming")
    return "Show a first playthrough and ask viewers to try the same challenge.";
  return "Open with a practical question and show the product in use.";
}
export type Draft = {
  id: string;
  version: number;
  original: string;
  source: string;
  terms: Policy;
  created: string;
  unsupported: string[];
  audience: string;
  approved?: string;
  description: string;
  model: string;
};
export function start(
  text: string,
  intent: Intent,
  source: string,
  model: string,
): Draft {
  const audience = /college|student/i.test(text)
    ? "College students"
    : (text.match(/\bfor ([^.,]{3,45}?)(?: with | at | on |$)/i)?.[1] ??
      "Unspecified");
  return {
    id: crypto.randomUUID(),
    version: 1,
    original: text,
    source,
    terms: {
      ...policy(intent.budget ?? 1000000),
      risk: intent.risk ?? "balanced",
      topics: [intent.topic ?? "unknown"],
      excluded:
        intent.alias && /exclude|avoid|without/i.test(text)
          ? [intent.alias]
          : [],
      locks:
        intent.alias && /\b(?:lock|include|pin)\b/i.test(text)
          ? [intent.alias]
          : [],
    },
    created: new Date().toISOString(),
    audience,
    unsupported: [
      ...(!intent.budget
        ? ["Provisional ₹10 lakh budget. Edit to confirm."]
        : []),
      ...(/sales|roi|conversion|revenue|reach/i.test(text)
        ? [
            "Only Day 7 views are supported. Sales, unique reach and ROI cannot be estimated.",
          ]
        : []),
      ...(/exclude|avoid|except|without/i.test(text)
        ? [
            "Review exclusions manually. Only explicit creator exclusions are enforced.",
          ]
        : []),
    ],
    description: "First plan",
    model,
  };
}
export function revise(
  d: Draft,
  terms: Partial<Policy>,
  description: string,
): Draft {
  return {
    ...d,
    version: d.version + 1,
    terms: { ...d.terms, ...terms },
    approved: undefined,
    created: new Date().toISOString(),
    description,
    unsupported: d.unsupported.filter(
      (s) => !terms.budget || !s.startsWith("Provisional"),
    ),
  };
}
export function calculate(b: Runtime, p: Policy) {
  const a = solve(b.creators, p);
  const candidates = inventory(b.creators, p);
  const selected = new Set(a.offers.map((o) => o.alias));
  const others = candidates
    .filter((c) => !selected.has(c.alias))
    .sort((x, y) => makeOffer(y, 1, p).utility - makeOffer(x, 1, p).utility);
  const reviewSpend = sum(a.offers.filter((o) => o.review).map((o) => o.price));
  const range = distribution(a, b.shocks),
    shared = distribution(a, b.shocks, true);
  const constraints = [
    p.cap + "% per creator",
    p.reviewCap + "% in review",
    ...p.locks.map((id) => id + " locked"),
    ...p.excluded.map((id) => id + " excluded"),
  ];
  const binding = [...p.locks.map((id) => id + " required")];
  if (others.some((c) => (p.quotes[c.alias] ?? tariff(c.alias)) > a.unspent))
    binding.push("Budget");
  if (
    others.some(
      (c) => (p.quotes[c.alias] ?? tariff(c.alias)) > (p.budget * p.cap) / 100,
    )
  )
    binding.push("Creator cap");
  if (
    others.some(
      (c) =>
        audit(c).state === "review" &&
        reviewSpend + (p.quotes[c.alias] ?? tariff(c.alias)) >
          (p.budget * p.reviewCap) / 100,
    )
  )
    binding.push("Review cap");
  return { ...a, others, range, shared, reviewSpend, constraints, binding };
}
export type Plan = ReturnType<typeof calculate>;
export function diff(a: Plan, b: Plan) {
  const ids = (plan: Plan) => plan.offers.map((o) => o.alias);
  return {
    removed: ids(a).filter((x) => !ids(b).includes(x)),
    added: ids(b).filter((x) => !ids(a).includes(x)),
    resized: b.offers
      .filter((o) =>
        a.offers.some((x) => x.alias === o.alias && x.posts !== o.posts),
      )
      .map((o) => o.alias),
    views: b.views - a.views,
    spend: b.spend - a.spend,
  };
}
export function evidence(b: Runtime, d: Draft, a: Plan) {
  const p = d.terms;
  const facts: Record<
    string,
    {
      fact_id: string;
      label: string;
      value: unknown;
      unit: string;
      kind: string;
      source_ref: string;
      source_type: string;
      available_at: string;
      observed_at: string | null;
      as_of: string;
      transformation_id: string;
      model_version: string;
      limitations: string;
    }
  > = {};
  function put(
    key: string,
    value: unknown,
    unit: string,
    kind: string,
    source: string,
    method: string,
    at = b.asOf,
  ) {
    facts[key] = {
      fact_id: key,
      label: key.replaceAll("_", " "),
      value,
      unit,
      kind: b.development && kind === "observed" ? "simulated" : kind,
      source_ref: source,
      source_type: b.development ? "development" : kind,
      available_at: at,
      observed_at: kind === "observed" && !b.development ? at : null,
      as_of: b.asOf,
      transformation_id: method,
      model_version: d.model,
      limitations: b.development ? "Constructed software fixture" : limitation,
    };
  }
  put(
    "budget",
    p.budget,
    "INR",
    d.unsupported.some((s) => s.startsWith("Provisional"))
      ? "inferred"
      : "manager_provided",
    "brief",
    "rupees",
    d.created,
  );
  put("spend", a.spend, "INR", "simulated", "offers", "sum");
  put(
    "offers",
    a.offers,
    "post options",
    "inferred",
    "rules and catalog",
    "knapsack-v1",
  );
  put("utility", a.utility, "risk-adjusted views", "inferred", "offers", "sum");
  put(
    "scenario_support",
    b.shocks.support,
    "residuals",
    "inferred",
    "scenario_model.json",
    "calibration reservoir",
    b.shocks.available_at,
  );
  put(
    "catalog",
    b.creators.length,
    "creators",
    "inferred",
    "creator_snapshots.json",
    "as-of catalog",
  );
  put(
    "calibration",
    b.calibration,
    "log1p views",
    "inferred",
    "calibration.json",
    "CQR",
    b.calibration.available_at,
  );
  put(
    "scenarios",
    400,
    "draws",
    "simulated",
    "scenario_model.json",
    "common keyed draws",
  );
  put("unspent", a.unspent, "INR", "simulated", "budget,spend", "difference");
  put(
    "views",
    a.views,
    "views",
    "predicted",
    p.basis === "model" ? "models/model.json" : "creator_snapshots.json",
    "sum of offer means",
  );
  put(
    "range",
    a.range,
    "views",
    "simulated",
    "scenario_model.json",
    "aggregate before quantiles",
  );
  put(
    "shared",
    a.shared,
    "views",
    "simulated",
    "scenario_model.json",
    "shared shock",
  );
  put("review", a.reviewSpend, "INR", "simulated", "offers", "review sum");
  put(
    "rules",
    p,
    "constraints",
    "inferred",
    "brief and defaults",
    "allocation-v1",
    d.created,
  );
  put(
    "lambda",
    lambda[p.risk],
    "weight",
    "inferred",
    "rules",
    "risk preference",
  );
  put(
    "audience",
    d.audience,
    "request",
    "manager_provided",
    "brief",
    "unverified",
    d.created,
  );
  for (const c of b.creators) {
    const key = c.alias + ".";
    put(
      key + "recent",
      c.history,
      "views",
      "observed",
      "creator_snapshots.json",
      "mature history",
      c.latest,
    );
    put(
      key + "count",
      c.count,
      "posts",
      "observed",
      "creator_snapshots.json",
      "history count",
      c.latest,
    );
    if (c.history.length)
      put(
        key + "average",
        recent(c),
        "views",
        "observed",
        key + "recent",
        "last five arithmetic mean",
        c.latest,
      );
    put(
      key + "trend",
      c.trend,
      "direction",
      c.trend === null ? "unavailable" : "inferred",
      "creator_snapshots.json",
      "damped trend",
    );
    put(
      key + "mean",
      c.mean,
      "views",
      "predicted",
      "models/model.json",
      "count head",
    );
    put(
      key + "median",
      c.median,
      "views",
      "predicted",
      "models/model.json",
      "middle quantile",
    );
    put(
      key + "interval",
      [c.lower, c.upper],
      "views",
      "predicted",
      "calibration.json",
      "CQR",
      b.calibration.available_at,
    );
    put(
      key + "fee",
      p.quotes[c.alias] ?? tariff(c.alias),
      "INR",
      p.quotes[c.alias] ? "manager_provided" : "simulated",
      p.quotes[c.alias] ? "user quote" : "seed 2027",
      "single post",
      d.created,
    );
  }
  return facts;
}
export function assessments(b: Runtime, d: Draft, plan: Plan) {
  const p = d.terms;
  const impact = (delta: Partial<Policy>) =>
    diff(plan, calculate(b, { ...p, ...delta })).added;
  const c = b.creators.find((c) => c.alias === plan.offers[0]?.alias);
  const trend = c?.trend;
  const intelDelta = impact({
      basis: p.basis === "model" ? "recent" : "model",
    }),
    auditDelta = impact({ reviewCap: 100 }),
    trendDelta = impact({ trend: false });
  return [
    {
      name: "Trend Scout",
      ids: c ? [c.alias + ".trend"] : [],
      finding:
        trend == null
          ? "Too little calendar support"
          : trend > 0
            ? "Posting share rising"
            : trend < 0
              ? "Posting share easing"
              : "Flat topic share",
      action: trendDelta.length
        ? "Trend priority changes the shortlist. Without it, " +
          trendDelta.join(", ") +
          " enter."
        : "Next week in the sampled corpus only. No view uplift applied.",
      support: trend != null,
      preference: p.trend ? "rank topic momentum" : "off",
    },
    {
      name: "Influencer Intel",
      ids: ["views", "lambda"],
      finding:
        p.basis === "model"
          ? "Forecast vs recent average"
          : "Recent average comparison",
      action: intelDelta.length
        ? "Switching the scoring basis brings in " + intelDelta.join(", ") + "."
        : "Both scoring methods select the same creators.",
      support: !!c,
      preference: p.risk,
    },
    {
      name: "Campaign Auditor",
      ids: ["review", "rules"],
      finding: rs(plan.reviewSpend) + " under review",
      action: auditDelta.length
        ? "Without the review cap, " + auditDelta.join(", ") + " would enter."
        : "Review spend stays within " + p.reviewCap + "% of budget.",
      support: !!c,
      preference: "aggregate review limit",
    },
  ];
}
export function exportPlan(b: Runtime, d: Draft, plan: Plan) {
  const facts = evidence(b, d, plan);
  const { others, ...selection } = plan;
  return {
    plan_id:
      d.id +
      "-v" +
      d.version +
      "-" +
      hash(JSON.stringify([d.terms, d.model, b.asOf])),
    brief: {
      ...d,
      objective: "Cumulative Day 7 views",
      campaign_window:
        "Next observed post within " + b.manifest.event_window_days + " days",
      content_preferences: direction(d),
      assumptions: plan.constraints,
      outcome_horizon_days: 7,
    },
    model: d.model,
    optimizer: "knapsack-v1",
    calibration: b.calibration,
    data: b.manifest.dataset_sha256,
    as_of: b.asOf,
    mode: b.development ? "development" : "real",
    selection,
    alternatives: others.map((c) => c.alias),
    agents: assessments(b, d, plan),
    evidence_ids: Object.keys(facts),
    facts,
    limitations: [
      limitation,
      "Individual bounds target 80%. Campaign ranges are scenarios.",
      "Prices and availability simulated unless quoted.",
    ],
  };
}
