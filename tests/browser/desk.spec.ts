import { test, expect } from "@playwright/test";
import {
  check,
  initial,
  prepare,
  values,
  approve,
} from "../../scripts/journey";
for (const width of [1440, 375])
  test(
    "brief to export and evidence at " + width,
    async ({ page, baseURL }) => {
      await page.setViewportSize({ width, height: 812 });
      await page.emulateMedia({ reducedMotion: "reduce" });
      await check(page, baseURL!, true);
      await page.getByRole("button", { name: "Toggle dark mode" }).click();
      await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    },
  );
test("version-specific approval, keyboard, persistence and error recovery", async ({
  page,
  baseURL,
}) => {
  await prepare(page, baseURL!, true);
  await initial(page);
  await approve(page);
  await page.keyboard.press("Escape");
  const old = await values(page);
  const input = page.getByLabel("Revise plan");
  await input.fill("Cut the budget to ₹6 lakh.");
  await input.press("Enter");
  await expect(page.getByTestId("workspace")).toHaveAttribute(
    "data-version",
    String(old.version + 1),
  );
  await expect(page.getByText("Approve plan")).toBeEnabled();
  const next = await values(page);
  expect(next.spend).toBeLessThanOrEqual(600000);
  await page.route("**/api/brief", (route) =>
    route.fulfill({ status: 429, json: { error: "quota" } }),
  );
  await input.fill("Make it cautious");
  await input.press("Enter");
  await expect(
    page.getByRole("alert").filter({ hasText: "Couldn’t confirm" }),
  ).toBeVisible();
  expect(await values(page)).toEqual(next);
  await page.reload();
  await page.getByText("Resume last plan").click();
  expect(await values(page)).toEqual(next);
});
test("unsupported topic and infeasibility remain editable", async ({
  page,
  baseURL,
}) => {
  await prepare(page, baseURL!, true);
  await page
    .getByLabel("Campaign brief")
    .fill("Promote rare stamps with ₹10 lakh");
  await page.getByText("Build plan").click();
  await expect(page.getByText("Plan needs an adjustment")).toBeVisible();
  await page.getByText("Review constraints").click();
  await page.getByLabel("Historical topic").selectOption("");
  await page.getByLabel("Budget in rupees").fill("500");
  await page.getByText("Recalculate plan").click();
  await expect(page.getByText("Approve plan")).toBeDisabled();
});
