import { expect, test } from "@playwright/test";

test("runs a synthetic investigation through the approval gate", async ({
  page
}) => {
  await page.goto("/login");

  await page.getByRole("button", { name: /fill demo credentials/i }).click();
  await page.getByRole("button", { name: /enter workspace/i }).click();

  await expect(
    page.getByRole("heading", { name: /the evidence room/i })
  ).toBeVisible();
  await expect(page.getByText(/synthetic data/i).first()).toBeVisible();
  await expect(page.getByText("tax_engine_v2").first()).toBeVisible();

  await page.getByRole("link", { name: /new investigation/i }).first().click();
  await expect(page.getByRole("heading", { name: /open a case/i })).toBeVisible();
  await expect(page.getByText(/synthetic demo mode is active/i)).toBeVisible();

  await page.getByRole("button", { name: /use example report/i }).click();
  await page.getByRole("button", { name: /run investigation/i }).click();

  await expect(
    page.getByRole("heading", { name: /premium checkout fails in india/i })
  ).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(/global minimum proven/i)).toBeVisible();
  await expect(page.getByText(/of 64 configs/i)).toBeVisible();

  await page.getByRole("link", { name: /read findings/i }).click();
  await expect(
    page.getByRole("heading", { name: /reproduce the failure/i })
  ).toBeVisible();
  await expect(page.getByText(/verified root cause/i)).toBeVisible();
  await expect(page.getByText(/recommended remediation/i)).toBeVisible();
  await expect(page.getByText("tax_engine_v2").first()).toBeVisible();

  await page.getByRole("link", { name: /review approval gate/i }).click();
  await expect(
    page.getByRole("heading", { name: /a human decides/i })
  ).toBeVisible();
  await expect(page.getByText(/approval-gated write/i)).toBeVisible();

  await page
    .getByText(/I reviewed the evidence and authorize this proposal/i)
    .click();
  await page.getByRole("button", { name: /approve proposal/i }).click();

  await expect(page.getByText(/proposal approved/i)).toBeVisible();
  await expect(page.getByText(/synthetic evidence cannot be applied/i)).toBeVisible();
});
