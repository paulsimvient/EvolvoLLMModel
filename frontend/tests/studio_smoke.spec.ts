import { test, expect } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function activeSessionId(page: import("@playwright/test").Page): Promise<string> {
  // Geographic status pre includes session_id for the UI-bound session.
  const status = page.locator("aside.panel.left pre.mini").filter({ hasText: "session_id" }).first();
  await expect(status).toBeVisible({ timeout: 10000 });
  await expect
    .poll(async () => {
      const txt = await status.innerText();
      const m = /"session_id"\s*:\s*"([^"]+)"/.exec(txt);
      return m?.[1] ?? "";
    })
    .not.toBe("");
  const txt = await status.innerText();
  const m = /"session_id"\s*:\s*"([^"]+)"/.exec(txt);
  if (!m) throw new Error("session_id not found in left panel");
  return m[1];
}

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
  expect(errors).toEqual([]);
});

test("session step pause reset and competition", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  await expect(page.locator(".brand-title")).toHaveText("EvoStrategy Studio");
  const sessionId = await activeSessionId(page);

  // Pause the UI-bound session (header Pause may be disabled if already paused).
  await page.request.post(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/pause`);
  // Sync frontend playing flag so polling does not POST /tick.
  await page.getByRole("button", { name: "Pause", exact: true }).click({ force: true }).catch(() => undefined);
  await page.waitForTimeout(400);

  const beforeBody = await (
    await page.request.get(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/state`)
  ).json();
  expect(beforeBody.playing).toBe(false);
  const stepBefore = beforeBody.step_index as number;
  const expBefore = beforeBody.experiment_id as string;

  await page.getByRole("button", { name: "Step", exact: true }).click();
  await expect
    .poll(async () => {
      const body = await (
        await page.request.get(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/state`)
      ).json();
      return body.step_index;
    })
    .toBe(stepBefore + 1);

  const afterBody = await (
    await page.request.get(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/state`)
  ).json();
  expect(afterBody.session_id).toBe(sessionId);
  expect(afterBody.coupled_to_openevolve).toBe(false);
  expect(String(afterBody.environmental_data)).toContain("SYNTHETIC");
  expect(afterBody.evidence).toBe("immutable_particle_observations");

  const mid = afterBody.step_index as number;
  await page.request.post(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/pause`);
  await page.request.post(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/tick`);
  const paused = await (
    await page.request.get(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/state`)
  ).json();
  expect(paused.playing).toBe(false);
  expect(paused.step_index).toBe(mid);

  await page.getByRole("button", { name: /Apply & reset/i }).click();
  await expect
    .poll(async () => {
      const body = await (
        await page.request.get(`http://127.0.0.1:8765/api/geo/sessions/${sessionId}/state`)
      ).json();
      return body.step_index === 0 && body.experiment_id !== expBefore;
    })
    .toBe(true);

  await page.getByRole("button", { name: /Run Blue \/ Red comparison/i }).click();
  await expect(
    page.getByText(/underdetermined|scientifically_interpretable|ranking_note/i).first(),
  ).toBeVisible({ timeout: 15000 });

  const shot = path.resolve(
    __dirname,
    "../../artifacts/studio/increment_2b_screenshot.png",
  );
  await page.screenshot({ path: shot, fullPage: true });
});

test("math discover remains on HOLD", async ({ page }) => {
  const res = await page.request.post("http://127.0.0.1:8765/api/math/discover", {
    data: { iterations: 1, model: "qwen2.5-coder:7b" },
  });
  expect(res.status()).toBe(403);
  const body = await res.json();
  expect(body.detail?.hold).toBe(true);
});
