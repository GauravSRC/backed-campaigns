import { z } from "zod";
import { type Candidate, type Allocation, hash, sum } from "./allocate";

export type Tree =
  number | { f: number; t: number; m: boolean; l: Tree; r: Tree };
const number = z.number().finite();
const tree: z.ZodType<Tree> = z.lazy(() =>
  z.union([
    number,
    z.strictObject({
      f: z.int().nonnegative(),
      t: number,
      m: z.boolean(),
      l: tree,
      r: tree,
    }),
  ]),
);
const head = z.discriminatedUnion("model_kind", [
  z.strictObject({
    model_kind: z.literal("gbdt"),
    link: z.enum(["identity", "exp"]),
    trees: z.array(tree).nonempty(),
  }),
  z.strictObject({
    model_kind: z.literal("linear"),
    link: z.literal("expm1"),
    intercept: number,
    coefficients: z.array(number),
    impute: z.array(number),
  }),
]);
export const modelSchema = z.strictObject({
  version: z.literal(1),
  features: z.array(z.string()).nonempty(),
  mean: head,
  q10: head,
  q50: head,
  q90: head,
});
export type Model = z.infer<typeof modelSchema>;
const time = z.iso.datetime({ offset: true });
export const calibrationSchema = z.strictObject({
  version: z.literal(1),
  nominal: z.literal(0.8),
  correction: number.nonnegative(),
  support: z.int().min(4),
  available_at: time,
});
export const scenarioSchema = z.strictObject({
  version: z.literal(1),
  method: z.literal("log1p_residual"),
  residuals: z.array(number).nonempty(),
  groups: z.array(z.strictObject({ topic: z.string(), decision_at: time })),
  seed: z.int(),
  support: z.int().positive(),
  available_at: time,
  assumptions: z.string(),
});
export type Scenarios = z.infer<typeof scenarioSchema>;
export const alias = z.string().regex(/^C\d{3,8}$/);
export const topics = [
  "lifestyle",
  "education",
  "sports",
  "gaming",
  "entertainment",
  "music",
  "technology",
  "news",
  "travel",
  "animals",
  "automotive",
  "other",
] as const;
export const catalogSchema = z.strictObject({
  as_of: time,
  creators: z
    .array(
      z.strictObject({
        alias,
        features: z.array(number.nullable()),
        history: z.array(number.nonnegative()).max(10),
        count: z.int().nonnegative(),
        topic: z.enum(topics),
        trend: number.nullable(),
        rank: number,
        rank_low: number.optional(),
        latest: time,
        repeated: z.boolean(),
      }),
    )
    .min(1)
    .max(1500),
});
export function validateModel(model: Model) {
  const size = model.features.length;
  const check = (node: Tree): void => {
    if (typeof node === "number") return;
    if (node.f >= size) throw Error("Feature index out of range");
    check(node.l);
    check(node.r);
  };
  for (const component of [model.mean, model.q10, model.q50, model.q90]) {
    if (component.model_kind === "linear") {
      if (
        component.impute.length !== size ||
        component.coefficients.length !== size
      )
        throw Error("Invalid coefficient count");
    } else component.trees.forEach(check);
  }
  return model;
}
function evalHead(head: Model["mean"], x: (number | null)[]) {
  if (head.model_kind === "linear") {
    let s = head.intercept;
    for (let j = 0; j < x.length; j++)
      s += head.coefficients[j] * (x[j] ?? head.impute[j]);
    return Math.max(0, Math.expm1(s));
  }
  let raw = 0;
  for (let node of head.trees) {
    while (typeof node !== "number") {
      const v = x[node.f];
      node = (v === null ? node.m : v <= node.t) ? node.l : node.r;
    }
    raw += node;
  }
  return head.link === "exp" ? Math.exp(raw) : raw;
}
export function predict(
  model: Model,
  features: (number | null)[],
  correction: number,
) {
  if (features.length !== model.features.length)
    throw Error("Unexpected feature count");
  const mean = evalHead(model.mean, features);
  const [lo, mid, hi] = [model.q10, model.q50, model.q90]
    .map((h) => evalHead(h, features))
    .sort((a, b) => a - b);
  const invert = (z: number) => Math.max(0, Math.expm1(z));
  const result = {
    mean,
    median: invert(mid),
    lower: invert(lo - correction),
    upper: invert(hi + correction),
  };
  if (!Object.values(result).every((n) => Number.isFinite(n) && n >= 0))
    throw Error("Invalid prediction");
  return result;
}
export function score(
  input: z.infer<typeof catalogSchema>,
  model: Model,
  correction: number,
): Candidate[] {
  return input.creators.map((c) => ({
    ...c,
    ...predict(model, c.features, correction),
  }));
}
// Same keyed draw for a creator across comparisons and across that creator's posts.
export function distribution(a: Allocation, shocks: Scenarios, shared = false) {
  const totals = Array.from({ length: 400 }, (_, i) =>
    sum(
      a.offers.map((o) => {
        const j =
          hash([shocks.seed, i, shared ? "shared" : o.alias].join("/")) %
          shocks.residuals.length;
        return (
          o.posts *
          Math.max(
            0,
            Math.expm1(Math.log1p(o.mean / o.posts) + shocks.residuals[j]),
          )
        );
      }),
    ),
  ).sort((a, b) => a - b);
  return [totals[39], totals[359]];
}
