import type { NextConfig } from "next";
const config: NextConfig = {
  devIndicators: false,
  poweredByHeader: false,
  outputFileTracingIncludes: {
    "/*": ["./artifacts/*/*.json", "./artifacts/*/models/model.json"],
  },
  outputFileTracingExcludes: {
    "/*": [
      "./private/**/*",
      "./.tools/**/*",
      "./.venv/**/*",
      "./ml/**/*",
      "./artifacts/*/evaluation/**/*",
      "./tests/**/*",
    ],
  },
  experimental: { cpus: 2 },
};
export default config;
