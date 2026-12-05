import { test, expect } from "@playwright/test";

test("studio workbench loads map shell", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("http://127.0.0.1:8765/");
  await expect(page.locator(".brand-title")).toHaveText("EvoStrategy Studio");
  await expect(page.getByText(/SYNTHETIC Kuroshima Channel/i)).toBeVisible();
  await expect(page.locator(".map-canvas")).toBeVisible();
  const box = await page.locator(".map-shell").boundingBox();
  expect(box?.width ?? 0).toBeGreaterThan(100);
  expect(box?.height ?? 0).toBeGreaterThan(100);
  await page.getByRole("button", { name: "Step", exact: true }).click();
  await page.waitForTimeout(500);
  const status = await page.request.get("http://127.0.0.1:8765/api/geo/state");
  const body = await status.json();
  expect(body.step_index).toBeGreaterThanOrEqual(0);
  expect(body.coupled_to_openevolve).toBe(false);
  expect(String(body.environmental_data)).toContain("SYNTHETIC");
  expect(errors).toEqual([]);
});
