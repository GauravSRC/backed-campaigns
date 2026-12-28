export type Snapshot = {
  alias: string;
  features: (number | null)[];
  history: number[];
  count: number;
  topic: string;
  trend: number | null;
  rank: number;
  rank_low?: number;
  latest: string;
  repeated: boolean;
};
export type Candidate = Snapshot & {
  mean: number;
  lower: number;
  median?: number;
  upper?: number;
};
export type Risk = "cautious" | "balanced" | "exploratory";
export const lambda = { cautious: 0.8, balanced: 0.4, exploratory: 0 };
export type Policy = {
  budget: number;
  risk: Risk;
  cap: number;
  reviewCap: number;
  locks: string[];
  excluded: string[];
  topics: string[];
  maxPosts: 1 | 2;
  quotes: Record<string, number>;
  trend: boolean;
  basis: "model" | "recent";
};
export function policy(budget = 1_000_000): Policy {
  return {
    budget,
    risk: "balanced",
    cap: 30,
    reviewCap: 25,
    locks: [],
    excluded: [],
    topics: [],
    maxPosts: 1,
    quotes: {},
    trend: true,
    basis: "model",
  };
}
export const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
export const recent = (c: Snapshot) =>
  sum(c.history.slice(-5)) / Math.min(c.history.length, 5);
export function hash(s: string) {
  let n = 2166136261;
  for (const ch of s) n = Math.imul(n ^ ch.charCodeAt(0), 16777619);
  return n >>> 0;
}
// Fixed, outcome-independent rate card. One unit is exactly ₹1,000.
export const tariff = (alias: string) =>
  (75 + (hash("2027/" + alias) % 141)) * 1000;
export function audit(c: Candidate) {
  const reasons: string[] = [];
  if (!c.history.length || !Number.isFinite(c.mean) || c.mean < 0)
    return {
      state: "excluded" as const,
      reasons: ["Missing prior evidence or forecast"],
    };
  if (c.count < 3) reasons.push("Fewer than three mature posts");
  if (c.repeated) reasons.push("Repeated content in the sample");
  if (Math.max(...c.history) > 5 * Math.max(1, Math.min(...c.history)))
    reasons.push("Views varied more than fivefold");
  if (c.features.filter((x) => x === null).length > c.features.length / 2)
    reasons.push("Limited feature support");
  return {
    state: reasons.length ? ("review" as const) : ("clear" as const),
    reasons,
  };
}
export type Offer = {
  alias: string;
  posts: number;
  price: number;
  mean: number;
  lower: number;
  utility: number;
  review: boolean;
};
export type Allocation = {
  offers: Offer[];
  spend: number;
  views: number;
  utility: number;
  unspent: number;
  reason?: string;
  rounded: boolean;
};
export function inventory(catalog: Candidate[], p: Policy) {
  return catalog
    .filter(
      (c) =>
        (!p.topics.length || p.topics.includes(c.topic)) &&
        !p.excluded.includes(c.alias) &&
        audit(c).state !== "excluded",
    )
    .sort(
      (a, b) =>
        Number(p.locks.includes(b.alias)) - Number(p.locks.includes(a.alias)) ||
        (p.trend ? (b.trend ?? 0) - (a.trend ?? 0) : 0) ||
        b.count - a.count ||
        a.alias.localeCompare(b.alias),
    )
    .slice(0, 60);
}
export function makeOffer(c: Candidate, posts: number, p: Policy): Offer {
  const mean = (p.basis === "recent" ? recent(c) : c.mean) * posts,
    lower = c.lower * posts;
  return {
    alias: c.alias,
    posts,
    price: (p.quotes[c.alias] ?? tariff(c.alias)) * posts,
    mean,
    lower,
    utility: mean - lambda[p.risk] * Math.max(0, mean - lower),
    review: audit(c).state === "review",
  };
}
type Group = { alias: string; options: Offer[]; locked: boolean };
function layer(groups: Group[], capacity: number, unit: number) {
  let best = new Float64Array(capacity + 1).fill(-Infinity);
  best[0] = 0;
  const trace: Int8Array[] = [];
  for (const { options, locked } of groups) {
    const next = locked
      ? new Float64Array(capacity + 1).fill(-Infinity)
      : best.slice();
    const take = new Int8Array(capacity + 1);
    options.forEach((o, i) => {
      const cost = Math.ceil(o.price / unit);
      for (let j = cost; j <= capacity; j++) {
        const v = best[j - cost] + o.utility;
        if (v > next[j]) {
          next[j] = v;
          take[j] = i + 1;
        }
      }
    });
    trace.push(take);
    best = next;
  }
  function collect(j: number) {
    const out: Offer[] = [];
    for (let i = groups.length - 1; i >= 0; i--) {
      const k = trace[i][j];
      if (k) {
        const o = groups[i].options[k - 1];
        out.push(o);
        j -= Math.ceil(o.price / unit);
      }
    }
    return out;
  }
  return { best, collect };
}
function gcd(a: number, b: number): number {
  return b ? gcd(b, a % b) : a;
}
export function solve(catalog: Candidate[], p: Policy): Allocation {
  const fail = (reason: string): Allocation => ({
    offers: [],
    spend: 0,
    utility: 0,
    unspent: p.budget,
    views: 0,
    reason,
    rounded: false,
  });
  if (!Number.isSafeInteger(p.budget) || p.budget <= 0 || p.budget > 10_000_000)
    return fail("Use a budget between ₹1 and ₹1 crore.");
  const pool = inventory(catalog, p).sort((a, b) =>
    a.alias.localeCompare(b.alias),
  );
  for (const id of p.locks)
    if (!pool.some((c) => c.alias === id))
      return fail(
        id + " is locked but excluded or outside the supported scope.",
      );
  const clear: Group[] = [],
    review: Group[] = [];
  let unit = 1000;
  for (const c of pool) {
    const locked = p.locks.includes(c.alias);
    const options = [1, 2]
      .slice(0, p.maxPosts)
      .map((n) => makeOffer(c, n, p))
      .filter((o) => o.price * 100 <= p.cap * p.budget);
    if (!options.length) {
      if (locked)
        return fail(c.alias + " exceeds the per-creator spending cap.");
      continue;
    }
    unit = gcd(unit, options[0].price);
    (options[0].review ? review : clear).push({
      alias: c.alias,
      options,
      locked,
    });
  }
  const rounded = p.budget / unit > 20000;
  if (rounded) unit = 1000;
  const B = Math.floor(p.budget / unit),
    R = Math.floor((p.budget * p.reviewCap) / (100 * unit));
  const left = layer(clear, B, unit),
    right = layer(review, R, unit);
  const prefix = new Int32Array(B + 1);
  for (let j = 1; j <= B; j++)
    prefix[j] = left.best[j] > left.best[prefix[j - 1]] ? j : prefix[j - 1];
  let r = 0,
    l = 0,
    value = -Infinity;
  for (let i = 0; i <= R; i++) {
    const j = prefix[B - i],
      v = left.best[j] + right.best[i];
    if (v > value || (v === value && i + j < r + l)) {
      r = i;
      l = j;
      value = v;
    }
  }
  if (!isFinite(value))
    return fail(
      "Locks exceed the budget or the combined review cap. Unlock a creator or adjust a limit.",
    );
  const offers = [...left.collect(l), ...right.collect(r)].sort(
    (a, b) => b.mean - a.mean || a.alias.localeCompare(b.alias),
  );
  if (!offers.length)
    return fail(
      pool.length
        ? "No positive allocation fits the budget and exposure caps."
        : "No eligible history in this scope. Choose another supported topic.",
    );
  const spend = sum(offers.map((o) => o.price));
  return {
    offers,
    spend,
    views: sum(offers.map((o) => o.mean)),
    utility: value,
    unspent: p.budget - spend,
    rounded,
  };
}

export function priceSweep(catalog: Candidate[], p: Policy, alias: string) {
  const step = 10000,
    prices: number[] = [];
  const top = Math.min(400000, Math.floor((p.budget * p.cap) / 100));
  for (let price = step; price <= top; price += step) {
    if (
      solve(catalog, {
        ...p,
        quotes: { ...p.quotes, [alias]: price },
      }).offers.some((o) => o.alias === alias)
    )
      prices.push(price);
  }
  return {
    step,
    top,
    prices,
    nonmonotone: prices.some((v, i) => v !== (i + 1) * step),
  };
}
