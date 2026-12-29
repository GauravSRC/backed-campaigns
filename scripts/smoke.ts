import { chromium } from "playwright";
import { check } from "./journey";
import assert from "node:assert/strict";
import type { Page } from "playwright";

// A public CDN asset may time out on a cold load. Retrying is safe only
// before interaction. Never rerun assertions, edits or a language request.
async function publicCheck(page: Page, url: string, local: boolean) {
  try {
    return await check(page, url, local);
  } catch (error) {
    if (!(
      error instanceof Error &&
      error.name === "TimeoutError" &&
      (error.message.includes("data-interactive") ||
        (error.message.includes("page.goto") &&
          !error.message.includes("/evidence")))
    ))
      throw error;
    await page.unrouteAll();
    return check(page, url, local);
  }
}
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
    const timing = await publicCheck(desktop, url, !live);
    if (health.mode === "real") {
      assert.equal(health.ready, true);
      assert.equal(await desktop.locator(".ev-verdict").count(), 1);
      const evidence = await desktop.getByTestId("evidence").innerText();
      assert(evidence.includes(health.model_version));
      if (process.env.BACKED_SCREEN_DIR) {
        await desktop.evaluate(() => document.fonts.ready);
        await desktop.screenshot({
          path: process.env.BACKED_SCREEN_DIR + "/evidence.png",
        });
      }
    }
    const mobile = await browser.newPage({
      viewport: { width: 375, height: 812 },
      reducedMotion: "reduce",
      hasTouch: true,
      isMobile: true,
    });
    await publicCheck(mobile, url, true);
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
