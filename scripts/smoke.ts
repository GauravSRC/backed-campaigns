import { chromium } from "playwright";
import { check } from "./journey";
import assert from "node:assert/strict";
async function main() {
  const url = process.argv[2],
    live = process.argv.includes("--live");
  const browser = await chromium.launch();
  try {
    const desktop = await browser.newPage({
      viewport: { width: 1440, height: 900 },
    });
    const health = await (
      await desktop.request.get(new URL("/api/health", url).href)
    ).json();
    if (process.env.BACKED_EXPECTED_MODEL)
      assert.equal(health.model_version, process.env.BACKED_EXPECTED_MODEL);
    if (process.env.BACKED_DEMO_MODE === "real")
      assert.equal(health.mode, "real");
    const timing = await check(desktop, url, !live);
    const mobile = await browser.newPage({
      viewport: { width: 375, height: 812 },
      reducedMotion: "reduce",
      hasTouch: true,
      isMobile: true,
    });
    await check(mobile, url, true);
    console.log(
      JSON.stringify({
        ...timing,
        model: health.model_version,
        mode: health.mode,
        mobile: true,
      }),
    );
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
