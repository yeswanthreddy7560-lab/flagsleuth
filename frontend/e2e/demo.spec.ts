import { expect, test } from "@playwright/test";

const pause = (page: import("@playwright/test").Page, ms: number) =>
  page.waitForTimeout(ms);

test("FlagSleuth submission walkthrough", async ({ page }) => {
  test.slow();

  await page.goto("/login");
  await pause(page, 1200);

  await page.getByRole("button", { name: /fill demo credentials/i }).click();
  await pause(page, 1200);
  await page.getByRole("button", { name: /enter workspace/i }).click();

  await expect(
    page.getByRole("heading", { name: /the evidence room/i })
  ).toBeVisible();
  await expect(page.getByText(/synthetic data/i).first()).toBeVisible();
  await pause(page, 2500);

  await page.getByRole("link", { name: /new investigation/i }).first().click();
  await expect(page.getByRole("heading", { name: /open a case/i })).toBeVisible();
  await pause(page, 1200);
  await page.getByRole("button", { name: /use example report/i }).click();
  await pause(page, 1200);
  await page.getByRole("button", { name: /run investigation/i }).click();

  await expect(
    page.getByRole("heading", { name: /premium checkout fails in india/i })
  ).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(/global minimum proven/i)).toBeVisible();
  await pause(page, 2500);
  await page.mouse.wheel(0, 700);
  await pause(page, 2000);

  await page.getByRole("link", { name: /read findings/i }).click();
  await expect(
    page.getByRole("heading", { name: /reproduce the failure/i })
  ).toBeVisible();
  await pause(page, 2000);
  await page.mouse.wheel(0, 800);
  await pause(page, 2000);

  await page.getByRole("link", { name: /review approval gate/i }).click();
  await expect(
    page.getByRole("heading", { name: /a human decides/i })
  ).toBeVisible();
  await pause(page, 1800);
  await page.mouse.wheel(0, 600);
  await pause(page, 1800);

  await page
    .getByText(/I reviewed the evidence and authorize this proposal/i)
    .click();
  await pause(page, 800);
  await page.getByRole("button", { name: /approve proposal/i }).click();
  await expect(page.getByText(/proposal approved/i)).toBeVisible();
  await expect(page.getByText(/synthetic evidence cannot be applied/i)).toBeVisible();
  await pause(page, 3000);

  await page.getByRole("link", { name: /workspace/i }).first().click();
  await expect(
    page.getByRole("heading", { name: /the evidence room/i })
  ).toBeVisible();
  await pause(page, 1500);
});
