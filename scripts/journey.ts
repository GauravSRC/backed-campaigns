import type { Page } from "playwright";
import assert from "node:assert/strict";
export const goal =
  "We are launching a sunscreen for college students with ₹10 lakh.";
export async function prepare(page: Page, url: string, local: boolean) {
  if (local)
    await page.route("**/api/brief", (route) => {
      const data = route.request().postDataJSON();
      return route.continue({
        postData: JSON.stringify({ ...data, local: true }),
      });
    });
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.getByLabel("Campaign brief").waitFor();
  await page.waitForSelector("body[data-interactive=true]");
  await page.evaluate(() => document.fonts.ready);
}
export async function initial(page: Page, typed = false) {
  const input = page.getByLabel("Campaign brief");
  if (typed) await input.pressSequentially(goal, { delay: 39 });
  else await input.fill(goal);
  const now = performance.now();
  await page.getByRole("button", { name: "Build plan" }).click();
  const space = page.getByTestId("workspace");
  const local = page.getByText("Try local rules");
  await space.or(local).first().waitFor();
  if (await local.isVisible()) await local.click();
  await space.waitFor();
  const latency_ms = performance.now() - now;
  // Unsupported scope must be widened explicitly before any other interaction.
  if (!(await page.getByTestId("why").count())) {
    await page.getByRole("button", { name: "Edit plan" }).click();
    await page.getByLabel("Historical topic").selectOption("");
    await page.getByText("Recalculate plan").click();
  }
  await page.getByTestId("why").waitFor();
  return {
    live: (await space.getAttribute("data-source")) === "Live Gemini",
    latency_ms,
  };
}
export async function values(page: Page) {
  const x = await page
    .getByTestId("workspace")
    .evaluate((n) => ({ ...n.dataset }));
  assert(Number(x.views) >= 0 && Number(x.spend) > 0);
  return {
    views: Number(x.views),
    spend: Number(x.spend),
    version: Number(x.version),
  };
}
export async function challenge(page: Page) {
  await page.getByText("Why not this creator?").click();
  const alias = await page.getByLabel("Alternative creator").inputValue();
  const displacement = await page.getByTestId("displacement").innerText();
  await page.getByText("What would change the choice?").waitFor();
  return { alias, displacement };
}
export async function approve(page: Page) {
  await page.getByRole("button", { name: "Approve plan" }).click();
  await page.getByText("Confirm approval").click();
  const dialog = page.getByRole("dialog");
  const [file] = await Promise.all([
    page.waitForEvent("download"),
    dialog.getByText("Export JSON").click(),
  ]);
  const stream = await file.createReadStream();
  let contents = "";
  for await (const chunk of stream) contents += chunk.toString();
  const result = JSON.parse(contents);
  assert(
    result.brief.approved &&
      result.selection.spend <= result.brief.terms.budget,
  );
  assert(
    result.agents.every((a: { ids: string[] }) =>
      a.ids.every((id) => result.facts[id]),
    ),
  );
  assert.equal(result.selection.spend, result.facts.spend.value);
  return result;
}
export async function check(page: Page, url: string, local: boolean) {
  page.setDefaultTimeout(20000);
  await prepare(page, url, local);
  const timing = await initial(page);
  const first = await values(page);
  await page.locator(".profile").first().click();
  await page.getByText("Creator evidence").waitFor();
  await page.keyboard.press("Escape");
  await challenge(page);
  await page.keyboard.press("Escape");
  await page.getByText("Cut to ₹6 lakh").click();
  const next = await values(page);
  assert(next.spend <= 600000 && next.version > first.version);
  const out = await approve(page);
  assert.equal(out.brief.terms.budget, 600000);
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  );
  await page.goto(new URL("/evidence", url).href, {
    waitUntil: "domcontentloaded",
    timeout: 60000,
  });
  await page.getByTestId("evidence").waitFor();
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  );
  return timing;
}
