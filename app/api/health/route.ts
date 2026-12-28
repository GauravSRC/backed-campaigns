import { runtime as load } from "../../../lib/bundle";
export const dynamic = "force-dynamic";
export function GET() {
  const b = load();
  return Response.json({
    version: "1.0.0",
    model_version: b.manifest.model_version,
    model: b.manifest.model_version,
    data: b.manifest.dataset_sha256,
    ready: !b.development,
    mode: b.development ? "development" : "real",
    as_of: b.asOf,
    provider_configured: !!process.env.GEMINI_API_KEY,
  });
}
