import { chromium } from "playwright";
import { prepare, initial, values, approve, challenge } from "./journey";
import { writeFileSync, mkdirSync, unlinkSync } from "node:fs";
import { join } from "node:path";
import assert from "node:assert/strict";
async function main() {
  const [url, dir] = process.argv.slice(2);
  mkdirSync(dir, { recursive: true });
  const browser = await chromium.launch();
  try {
    const size = { width: 1440, height: 810 };
    const ctx = await browser.newContext({
      viewport: size,
      recordVideo: { dir, size },
    });
    const health = await (
      await ctx.request.get(new URL("/api/health", url).href)
    ).json();
    const start = performance.now(),
      page = await ctx.newPage(),
      video = page.video()!;
    const at = async (t: number) =>
      page.waitForTimeout(Math.max(0, t * 1000 - performance.now() + start));
    const scroll = async (y: number) =>
      page.evaluate((top) => window.scrollTo({ top, behavior: "smooth" }), y);
    await prepare(page, url, !health.provider_configured);
    const timing = await initial(page, true);
    const first = await values(page);
    await at(8);
    await page.screenshot({ path: join(dir, "plan.png") });
    await at(12);
    await scroll(210);
    await at(15);
    await page.locator(".profile").first().click();
    await at(26);
    await page
      .locator(".drawer")
      .evaluate((el) => el.scrollTo({ top: 180, behavior: "smooth" }));
    await at(35);
    await page.keyboard.press("Escape");
    await scroll(360);
    await at(44);
    await page.getByText("See calculation details").click();
    await at(53);
    await page.keyboard.press("Escape");
    await at(55);
    const comparison = await challenge(page);
    await at(71);
    await page
      .locator(".drawer")
      .evaluate((el) => el.scrollTo({ top: 320, behavior: "smooth" }));
    await at(79);
    await page.keyboard.press("Escape");
    await scroll(0);
    await at(81);
    await page
      .getByLabel("Revise plan")
      .pressSequentially("Cut the budget to ₹6 lakh.", { delay: 75 });
    await page.getByLabel("Send revision").click();
    await page
      .waitForFunction(
        (n) =>
          Number(
            document.querySelector<HTMLElement>('[data-testid="workspace"]')
              ?.dataset.version,
          ) > n,
        first.version,
        { timeout: 18500 },
      )
      .catch(async () => page.getByText("Cut to ₹6 lakh").click());
    const revised = await values(page);
    assert(revised.spend <= 600000);
    await at(93);
    await scroll(280);
    await at(98);
    await page.getByRole("link", { name: "Evidence" }).click();
    await page.getByTestId("evidence").waitFor();
    await at(105);
    await page
      .locator("#replay")
      .evaluate((el) =>
        el.scrollIntoView({ behavior: "smooth", block: "start" }),
      )
      .catch(async () => scroll(440));
    await at(113);
    await page.goto(url);
    await page.getByText("Resume last plan").click();
    await page.evaluate(() => window.scrollTo(0, 0));
    await at(114);
    await approve(page);
    await at(120.3);
    await ctx.close();
    await video.saveAs(join(dir, "demo.webm"));
    unlinkSync(await video.path());
    writeFileSync(
      join(dir, "demo.json"),
      JSON.stringify(
        {
          ...comparison,
          spend: first.spend,
          views: first.views,
          revised_spend: revised.spend,
          revised_views: revised.views,
          model_version: health.model_version,
          mode: health.mode,
          language: timing.live ? "live" : "saved",
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
