import { z } from "zod";
import { alias, topics } from "./engine/inference";
export const actions = [
  "parse_brief",
  "set_budget",
  "change_risk",
  "lock_creator",
  "exclude_creator",
  "compare_creator",
  "revise_topic",
  "explain_fact",
  "request_approval",
  "unsupported_request",
] as const;
export const risks = ["cautious", "balanced", "exploratory"] as const;
export const messageSchema = z.strictObject({
  text: z
    .string()
    .trim()
    .min(2)
    .max(600)
    .refine(
      (s) =>
        !/(?:ignore previous|system prompt|<script|https?:\/\/|javascript:|[\x00-\x08])/i.test(
          s,
        ),
    ),
  version: z.int().min(0).max(10000),
  local: z.boolean().optional(),
});
export const intentSchema = z.strictObject({
  action: z.enum(actions),
  budget: z.int().positive().max(10000000).nullable(),
  risk: z.enum(risks).nullable(),
  topic: z.enum([...topics, "unknown"]).nullable(),
  alias: alias.nullable(),
  fact: z.enum(["spend", "views", "range"]).nullable(),
});
export type Intent = z.infer<typeof intentSchema>;
export function money(input: string): number | null {
  const s = input
    .toLowerCase()
    .replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 2406));
  if (/(?:₹|rs\.?|inr|budget)\s*-\s*\d/i.test(s))
    throw Error("Negative budget");
  const amounts = [
    ...s.matchAll(
      /(?:₹\s*|rs\.?\s*|inr\s*|budget\s*(?:of|to|is)?\s*|^|[^a-z0-9])([0-9][\d,]*(?:\.\d+)?)(?:\s*(lakhs?|lacs?|crores?|हज़ार|हजार|लाख|करोड़|k\b|l\b|cr\b))?/gi,
    ),
  ];
  const explicit = amounts.filter(
    (m) => m[2] || /₹|\brs|\binr|budget/i.test(m[0]),
  );
  const m =
    explicit.at(-1) ??
    amounts.find((m) => Number(m[1].replaceAll(",", "")) >= 1000);
  if (!m) return null;
  const raw = m[1].replace(/,$/, "");
  if (
    !/^(?:\d+|\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$/.test(raw)
  )
    throw Error("Check the grouping in your amount.");
  const scale = m[2] ?? "";
  const n =
    Number(raw.replaceAll(",", "")) *
    (/^(?:cr|कर)/.test(scale)
      ? 1e7
      : /^(?:l|ला)/.test(scale)
        ? 1e5
        : /^(?:k|ह)/.test(scale)
          ? 1000
          : 1);
  if (!scale && !/₹|\brs|\binr|budget/i.test(m[0]) && n < 1000) return null;
  if (!Number.isSafeInteger(n) || n < 1 || n > 1e7)
    throw Error("Enter whole rupees from ₹1 to ₹1 crore.");
  return n;
}
const categories: [(typeof topics)[number], RegExp][] = [
  [
    "lifestyle",
    /beauty|sunscreen|fashion|skin|lifestyle|cosmetic|wellness|style/i,
  ],
  ["technology", /headphone|tech|laptop|phone|earbud|gadget/i],
  ["gaming", /gam(?:e|ing)|esport/i],
  ["sports", /sport|cricket|fitness|running|football/i],
  ["education", /course|education|learning|exam/i],
  ["music", /music|album/i],
  ["entertainment", /comedy|entertainment|movie|film/i],
  ["travel", /travel|tourism/i],
  ["news", /news/i],
  ["animals", /animal|pets?/i],
  ["automotive", /automotive|car\b|motor/i],
];
export function localIntent(text: string, version: number): Intent {
  const topic = categories.find(([, regex]) => regex.test(text))?.[0] ?? null;
  const id = text.match(/\bC\d{3,8}\b/i)?.[0].toUpperCase() ?? null;
  const risk =
    risks.find((r) => text.toLowerCase().includes(r)) ??
    (/safer|low risk|सुरक्षित/i.test(text) ? "cautious" : null);
  const budget = money(text);
  const fact = /range|uncertainty/i.test(text)
    ? "range"
    : /spend|cost/i.test(text)
      ? "spend"
      : /views|forecast/i.test(text)
        ? "views"
        : null;
  const action = !version
    ? "parse_brief"
    : /why not|क्यों नहीं|compare/i.test(text)
      ? "compare_creator"
      : id && /exclude|remove|hata|हटा/i.test(text)
        ? "exclude_creator"
        : id && /lock|pin|include/i.test(text)
          ? "lock_creator"
          : budget
            ? "set_budget"
            : risk
              ? "change_risk"
              : topic
                ? "revise_topic"
                : /approv/i.test(text)
                  ? "request_approval"
                  : fact
                    ? "explain_fact"
                    : "unsupported_request";
  return {
    action,
    budget,
    risk,
    topic: topic ?? (version ? null : "unknown"),
    alias: id,
    fact,
  };
}
export function validateInterpretation(
  text: string,
  version: number,
  intent: Intent,
  aliases: string[],
) {
  if ((version === 0) !== (intent.action === "parse_brief"))
    throw Error("Intent outside revision");
  if (
    intent.alias &&
    (!aliases.includes(intent.alias) ||
      !text.toUpperCase().includes(intent.alias))
  )
    throw Error("Unknown creator");
  if (
    ["lock_creator", "exclude_creator"].includes(intent.action) &&
    !intent.alias
  )
    throw Error("Specify an alias");
  const n = money(text);
  if (intent.budget !== n || (intent.action === "set_budget" && !n))
    throw Error("Unconfirmed amount");
  if (
    (intent.action === "change_risk" && !intent.risk) ||
    (intent.action === "revise_topic" && !intent.topic) ||
    (intent.action === "explain_fact" && !intent.fact)
  )
    throw Error("Missing field");
  return intent;
}
