import { statSync, readdirSync, existsSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { loadBundle } from "../lib/bundle";
import { score, distribution } from "../lib/engine/inference";
import { policy, solve } from "../lib/engine/allocate";
const size = (d: string): number =>
  !existsSync(d)
    ? 0
    : statSync(d).isDirectory()
      ? readdirSync(d).reduce((n, x) => n + size(join(d, x)), 0)
      : statSync(d).size;
const dir = process.argv[2] ?? "artifacts/development";
const start = performance.now(),
  b = loadBundle(dir),
  loaded = performance.now();
const pool = score(b.catalog, b.model, b.calibration.correction),
  inference = performance.now();
function plan() {
  return distribution(solve(pool, policy()), b.shocks);
}
plan();
const cold = performance.now();
for (let i = 0; i < 50; i++) plan();
const result = {
  cold_ms: cold - start,
  load_ms: loaded - start,
  optimizer_cold_ms: cold - inference,
  warm_ms: (performance.now() - cold) / 50,
  inference_ms: inference - loaded,
  bundle_bytes: size(dir),
  build_bytes: size(".next/server") + size(".next/static"),
};
console.log(JSON.stringify(result));
if (process.argv[3])
  writeFileSync(process.argv[3], JSON.stringify(result, null, 2));
