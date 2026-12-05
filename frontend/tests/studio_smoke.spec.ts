import { test, expect } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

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

test("blue red competition and session layers", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  await expect(page.getByRole("button", { name: /Run Blue \/ Red comparison/i })).toBeVisible();
  await page.getByRole("button", { name: /Run Blue \/ Red comparison/i }).click();
  await page.waitForTimeout(1500);
  await expect(page.getByText(/blue_persistence_v1|red_harmonic_residual_v1|ranking/i).first()).toBeVisible({
    timeout: 15000,
  });
  const shot = path.resolve(
    __dirname,
    "../../artifacts/studio/increment_2_screenshot.png",
  );
  await page.screenshot({ path: shot, fullPage: true });
});
