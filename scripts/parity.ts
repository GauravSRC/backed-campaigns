import { loadBundle, read } from "../lib/bundle";
import { distribution, predict, score } from "../lib/engine/inference";
import { policy, solve } from "../lib/engine/allocate";
import assert from "node:assert/strict";
const dir = process.argv[2] ?? "artifacts/development";
const b = loadBundle(dir);
const { atol, rtol, cases } = read(dir, "parity/python_reference.json");
assert(atol <= 1e-5 && rtol <= 1e-7 && cases.length >= 4);
let maxAbsolute = 0,
  maxRelative = 0;
for (const item of cases) {
  const result = predict(b.model, item.features, b.calibration.correction);
  for (const field of Object.keys(result) as (keyof typeof result)[]) {
    const diff = Math.abs(item[field] - result[field]);
    assert(
      diff <= atol + Math.abs(item[field]) * rtol,
      "Parity failure " + item.name + " " + field,
    );
    maxAbsolute = Math.max(maxAbsolute, diff);
    maxRelative = Math.max(
      maxRelative,
      diff / Math.max(1, Math.abs(item[field])),
    );
  }
}
const plan = solve(
  score(b.catalog, b.model, b.calibration.correction),
  policy(),
);
assert(
  plan.offers.length && distribution(plan, b.shocks).every(Number.isFinite),
);
console.log(
  JSON.stringify({
    passed: true,
    cases: cases.length,
    maxAbsolute,
    maxRelative,
  }),
);
