import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import {
  calibrationSchema,
  catalogSchema,
  modelSchema,
  scenarioSchema,
  validateModel,
  score,
} from "./engine/inference";
import { z } from "zod";

export const read = (dir: string, name: string) =>
  JSON.parse(readFileSync(join(dir, name), "utf8"));
export function loadBundle(path: string) {
  const manifest = z
    .object({
      version: z.literal(1),
      origin: z.enum(["development", "SMTPD"]),
      model_version: z.string(),
      event_window_days: z.int().positive().optional(),
      checksums: z.record(z.string(), z.string()).optional(),
      dataset_sha256: z.string(),
      code_sha: z.string(),
      stages: z.record(z.string(), z.string()),
    })
    .parse(read(path, "manifest.json"));
  const model = validateModel(
    modelSchema.parse(read(path, "models/model.json")),
  );
  const catalog = catalogSchema.parse(read(path, "creator_snapshots.json"));
  const calibration = calibrationSchema.parse(read(path, "calibration.json"));
  const shocks = scenarioSchema.parse(read(path, "scenario_model.json"));
  const asOf = Date.parse(catalog.as_of);
  if (
    [
      calibration.available_at,
      shocks.available_at,
      ...catalog.creators.map((c) => c.latest),
    ].some((s) => Date.parse(s) > asOf) ||
    shocks.residuals.length !== shocks.groups.length ||
    shocks.support < shocks.residuals.length ||
    new Set(catalog.creators.map((c) => c.alias)).size !==
      catalog.creators.length
  )
    throw Error("Catalog provenance failed");
  const development = manifest.origin === "development";
  if (
    !development &&
    [
      "preparation",
      "training",
      "calibration",
      "temporal_test",
      "creator_average",
      "llm_baseline",
      "interval_check",
      "portfolio_replay",
      "export",
    ].some((k) => manifest.stages[k] !== "complete")
  )
    throw Error("Incomplete production bundle");
  return { manifest, model, catalog, calibration, shocks, development };
}
export function runtimeDir() {
  const prod = join(process.cwd(), "artifacts", "production");
  const useProd =
    process.env.BACKED_DEMO_MODE === "real" ||
    (process.env.BACKED_DEMO_MODE !== "development" &&
      existsSync(join(prod, "manifest.json")));
  return useProd ? prod : join(process.cwd(), "artifacts", "development");
}
export function openRuntime() {
  const path = runtimeDir();
  const b = loadBundle(path);
  if (b.development !== path.endsWith("development"))
    throw Error("Bundle mode mismatch");
  const results = b.development ? null : read(path, "metrics.json").full;
  return {
    comparison: results
      ? {
          model: results.model.mae as number,
          recent: results.average.mae as number,
          count: results.model.n as number,
        }
      : null,
    creators: score(b.catalog, b.model, b.calibration.correction),
    shocks: b.shocks,
    asOf: b.catalog.as_of,
    manifest: b.manifest,
    calibration: b.calibration,
    development: b.development,
  };
}
export type Runtime = ReturnType<typeof openRuntime>;
let current: Runtime | undefined;
export function runtime() {
  return (current ??= openRuntime());
}
