import { test, expect } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function activeSessionId(page: import("@playwright/test").Page): Promise<string> {
  const el = page.getByTestId("session-id");
  await expect(el).toBeVisible({ timeout: 10000 });
  await expect.poll(async () => (await el.innerText()).trim()).not.toBe("—");
  await expect.poll(async () => (await el.innerText()).trim().length).toBeGreaterThan(8);
  return (await el.innerText()).trim();
}

test("studio workbench loads map shell", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-world").click();
  await expect(page.locator(".brand-title")).toHaveText("EvoStrategy Studio");
  await expect(page.getByTestId("frontend-build")).toContainText(/frontend build/i);
  await expect(page.getByTestId("experiment-narrative")).toContainText(/Research question/i);
  await expect(page.getByTestId("map-legend")).toBeVisible();
  await expect(page.getByText(/SYNTHETIC Kuroshima Channel/i)).toBeVisible();
  await expect(page.locator(".map-canvas")).toBeVisible();
  const box = await page.locator(".map-shell").boundingBox();
  expect(box?.width ?? 0).toBeGreaterThan(100);
  expect(box?.height ?? 0).toBeGreaterThan(100);
  expect(errors).toEqual([]);
});

test("world scientific UI: layers, inspector, no primary JSON wall", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-world").click();
  await expect(page.getByTestId("world-inspector")).toBeVisible();
  await expect(page.getByTestId("world-inspector")).toContainText("Scientific inspector");
  // Primary inspector must not be a raw JSON pre wall.
  await expect(page.getByTestId("world-inspector").locator("pre.inspector-body")).toHaveCount(0);
  await expect(page.getByTestId("layer-particles")).toBeVisible();
  await expect(page.getByTestId("trails-mode")).toHaveValue("selected");
  await page.getByRole("checkbox", { name: "Synthetic current field" }).uncheck();
  await page.getByRole("checkbox", { name: /Show advanced diagnostics/i }).check();
  await expect(page.getByTestId("world-inspector").locator("summary")).toContainText(
    /Advanced diagnostics/i,
  );

  // Navigate protocols without losing build stamp.
  await page.getByTestId("nav-evolution").click();
  await expect(page.getByTestId("experiment-narrative")).toContainText(/numerical candidate population/i);
  await page.getByTestId("nav-lineage").click();
  await expect(page.getByText(/program artifacts/i).first()).toBeVisible();
  await page.getByTestId("nav-analysis").click();
  await expect(page.getByTestId("experiment-narrative")).toContainText(/comparable mathematical/i);
  await page.getByTestId("nav-world").click();

  const t0 = Date.now();
  await page.getByTestId("experiment-header").getByRole("button", { name: "Step", exact: true }).click();
  await expect.poll(async () => Date.now() - t0).toBeLessThan(5000);
  const shot = path.resolve(__dirname, "../../artifacts/studio/increment_7_world_screenshot.png");
  await page.screenshot({ path: shot, fullPage: true });
});

test("session step pause reset and competition", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-world").click();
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

  await page.getByTestId("experiment-header").getByRole("button", { name: "Apply & reset", exact: true }).click();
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
    page.getByText(/incomplete|interpretable|Rank-deficient|comparison/i).first(),
  ).toBeVisible({ timeout: 15000 });
});

test("math discover remains on HOLD", async ({ page }) => {
  const res = await page.request.post("http://127.0.0.1:8765/api/math/discover", {
    data: { iterations: 1, model: "qwen2.5-coder:7b" },
  });
  expect(res.status()).toBe(403);
  const body = await res.json();
  expect(body.detail?.hold).toBe(true);
});

test("unified discovery exposes native benchmark controls and preserves candidate selection", async ({ page }) => {
  const source="def sort_network(): return []";
  const candidate=(id:string,output:number[])=>({candidate_id:"native:"+id,native_id:id,source:source+" # "+id,
    source_sha256:"a".repeat(64),parent_id:id==="b"?"a":null,metrics:{combined_score:id==="a"?0.2:0.3},
    inspection:{metrics:{combined_score:id==="a"?0.2:0.3},comparators:[],
      observations:[{input:[1,0],expected:[0,1],output}],validation:{held_out_passed:0}}});
  const run={run_id:"sort-oe-fixture",benchmark_id:"sorting",condition:"evolutionary",status:"complete",model:"fixture",iterations:2,
    discovery:{candidates:[candidate("a",[1,0]),candidate("b",[0,1])],attempts:[],best_candidate_id:"native:b",
      warnings:[],evaluator_matches_manifest:true,validation_available:true,attempt_ledger_present:false,lineage_coverage:"fixture",
      dispositions:{execution_status:"complete",computational_correctness:"correct",evidence_completeness:"incomplete",
        evidence_verification_status:"incomplete",scientific_acceptance:"not_accepted",recorded_improvement:{vs_seed:false,vs_known_reference:false}}}};
  await page.route("**/api/representation/openevolve/runs?**",route=>{
    if(route.request().url().includes("benchmark=sorting")){
      return route.fulfill({json:{items:[run],cli_available:true,condition:"evolutionary"}});
    }
    return route.fallback();
  });
  await page.route("**/api/representation/openevolve/runs/sort-oe-fixture",route=>route.fulfill({json:run}));
  await page.route("**/api/discovery/selection/validate",async route=>{
    const body=route.request().postDataJSON() as Record<string,unknown>;
    return route.fulfill({json:{selection:body,available:true,reason:null}});
  });
  await page.route("**/api/discovery/comparison",route=>route.fulfill({json:{items:[],latest:null}}));
  await page.goto("http://127.0.0.1:8765/");
  await expect(page.getByTestId("nav-discovery")).toHaveAttribute("aria-current","page");
  await expect(page.getByTestId("discovery-condition")).toHaveValue("evolutionary");
  await expect(page.getByTestId("discovery-start")).toBeEnabled();
  await expect(page.getByTestId("discovery-candidate")).toHaveValue("native:b");
  await page.getByTestId("discovery-candidate").selectOption("native:a");
  await expect(page.getByTestId("discovery-observation-readout")).toContainText("1, 0");
  await page.getByTestId("perspective-engineering").click();
  await expect(page.getByTestId("discovery-candidate-id")).toHaveText("native:a");
  await expect(page.getByTestId("discovery-source")).toContainText("# a");
  await expect(page.getByTestId("discovery-lineage")).toBeVisible();
  await expect(page.getByTestId("discovery-lineage")).toContainText("Content identity");
  await page.getByTestId("perspective-evidence").click();
  await expect(page.getByTestId("discovery-candidate")).toHaveValue("native:a");
  await expect(page.getByTestId("discovery-validation")).toContainText("held out passed");
  await expect(page.getByTestId("discovery-run-id")).toHaveText("sort-oe-fixture");
  const hold=await page.request.post("http://127.0.0.1:8765/api/math/discover",{data:{iterations:1,model:"qwen2.5-coder:7b"}});
  expect(hold.status()).toBe(403);
});

test("E1: no obsolete discovery boot request; geo timeline is geographic-only", async ({ page }) => {
  const mathHistoricalHits: string[] = [];
  const discoverHits: string[] = [];
  page.on("request", (req) => {
    const url = req.url();
    if (url.includes("/api/math/historical")) mathHistoricalHits.push(url);
    if (url.includes("/api/math/discover")) discoverHits.push(url);
  });

  await page.goto("http://127.0.0.1:8765/");
  await expect(page.locator(".brand-title")).toHaveText("EvoStrategy Studio");
  await page.waitForTimeout(800);
  expect(mathHistoricalHits).toEqual([]);
  expect(discoverHits).toEqual([]);

  const health = await (await page.request.get("http://127.0.0.1:8765/api/health")).json();
  expect(health.execution_policy?.math_discovery_openevolve).toBe("HOLD");
  expect(health.execution_policy?.generated_mpe2_eval).toBe("HOLD");

  await page.getByTestId("nav-world").click();
  const timeline = page.getByTestId("geo-timeline");
  await expect(timeline).toBeVisible({ timeout: 15000 });
  await expect(timeline.getByTestId("geo-frame-track")).toBeVisible();
  await expect(timeline.getByTestId("geo-frame-seek")).toBeVisible();
  await expect(timeline.getByText("OpenEvolve / math")).toHaveCount(0);
  await expect(timeline.getByText(/no active math evaluation/i)).toHaveCount(0);

  await page.getByTestId("nav-lineage").click();
  await expect(page.getByText(/program artifacts/i).first()).toBeVisible();
  await page.getByTestId("nav-evolution").click();
  await expect(page.getByRole("heading", { name: "Evolution", exact: true })).toBeVisible();
});

test("evolution workspace inventory is read-only and run persists", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-evolution").click();
  await expect(page.getByRole("heading", { name: "Evolution", exact: true })).toBeVisible();
  await expect(page.getByText(/Inventory is read-only/i)).toBeVisible();

  const before = await (await page.request.get("http://127.0.0.1:8765/api/evolution/inventory")).json();
  expect(before.execution?.inventory_runs_solver).toBe(false);
  const beforeCount = (before.recorded_experiments || []).length;

  const runRes = await page.request.post("http://127.0.0.1:8765/api/evolution/run", {
    data: { seed: 99, maxiter: 4, popsize: 8, polish: false },
  });
  expect(runRes.ok()).toBeTruthy();
  const runBody = await runRes.json();
  expect(runBody.kind).toBe("numerical_solver_population");
  expect(runBody.not_openevolve_program_lineage).toBe(true);
  expect(runBody.solver?.callback_mode).toBe("intermediate_result");
  expect(runBody.population_snapshot_count).toBeGreaterThan(0);
  expect(runBody.terminal_population?.length).toBeGreaterThan(0);

  const after = await (await page.request.get("http://127.0.0.1:8765/api/evolution/inventory")).json();
  expect((after.recorded_experiments || []).length).toBeGreaterThanOrEqual(beforeCount + 1);

  await page.getByRole("button", { name: "Refresh inventory", exact: true }).click();
  await expect(page.getByText(runBody.experiment_id)).toBeVisible({ timeout: 10000 });
});

test("evolution generation playback syncs population and candidate inspector", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-evolution").click();

  const runA = await page.request.post("http://127.0.0.1:8765/api/evolution/run", {
    data: { seed: 42, maxiter: 6, popsize: 10, polish: false },
  });
  const bodyA = await runA.json();
  expect(bodyA.population_snapshot_count).toBe(bodyA.generation_count_callback);

  const runB = await page.request.post("http://127.0.0.1:8765/api/evolution/run", {
    data: { seed: 7, maxiter: 5, popsize: 8, polish: false },
  });
  const bodyB = await runB.json();

  await page.getByRole("button", { name: "Refresh inventory", exact: true }).click();
  await page.locator(`[data-testid="evo-load"]`, { hasText: bodyA.experiment_id }).click();
  await expect(page.getByTestId("evo-gen-inspector")).toContainText(bodyA.experiment_id);

  const beforeNit = await page.getByTestId("evo-gen-inspector").innerText();
  await page.getByTestId("evo-step").click();
  await expect
    .poll(async () => page.getByTestId("evo-gen-inspector").innerText())
    .not.toEqual(beforeNit);

  await expect(page.getByTestId("evo-candidate").first()).toBeVisible();
  await page.getByTestId("evo-candidate").first().click();
  await expect(page.getByTestId("evo-inspector")).toContainText("Selected candidate");
  await expect(page.getByTestId("evo-inspector")).toContainText("Not invented");

  // Switch recorded experiment — panels must follow the newly loaded record.
  await page.locator(`[data-testid="evo-load"]`, { hasText: bodyB.experiment_id }).click();
  await expect(page.getByTestId("evo-gen-inspector")).toContainText(bodyB.experiment_id);

  const shot = path.resolve(
    __dirname,
    "../../artifacts/studio/increment_7_evolution_screenshot.png",
  );
  await page.screenshot({ path: shot, fullPage: true });
});

test("analysis workspace compares recorded experiments", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  const runRes = await page.request.post("http://127.0.0.1:8765/api/evolution/run", {
    data: { seed: 3, maxiter: 3, popsize: 8, polish: false },
  });
  const runBody = await runRes.json();
  await page.getByTestId("nav-analysis").click();
  await expect(page.getByTestId("analysis-surface-nav")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Numerical experiment comparison", exact: true })).toBeVisible();
  await expect(page.getByText(runBody.experiment_id)).toBeVisible({ timeout: 10000 });

  const shot = path.resolve(
    __dirname,
    "../../artifacts/studio/increment_13_analysis_screenshot.png",
  );
  await page.screenshot({ path: shot, fullPage: true });
});

test("program lineage workspace loads artifacts without execution", async ({ page }) => {
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-lineage").click();
  await expect(page.getByRole("heading", { name: "Program lineage", exact: true })).toBeVisible();
  await expect(page.locator(".lineage-workspace .panel.left").getByText(/never executed/i)).toBeVisible();

  const inv = await (await page.request.get("http://127.0.0.1:8765/api/lineage/inventory?run=openevolve_full_rewrite_run")).json();
  expect(inv.source_execution).toMatch(/HOLD/i);
  expect(inv.unique_program_count).toBeGreaterThan(0);
  expect(String(inv.source_execution)).not.toMatch(/executed programs/i);

  const pid = inv.programs[0].program_id as string;
  await page.getByRole("button", { name: new RegExp(pid.slice(0, 8)) }).first().click();
  await expect(page.getByTestId("lineage-inspector").getByText("Source (untrusted text)",{exact:true})).toBeVisible({ timeout: 10000 });
  await expect(page.getByTestId("lineage-inspector")).toContainText("Source executed");
  const detail=await (await page.request.get("http://127.0.0.1:8765/api/lineage/programs/"+pid+"?run=openevolve_full_rewrite_run")).json();
  expect(detail.source_executed).toBe(false);

  const hold = await page.request.post("http://127.0.0.1:8765/api/math/discover", {
    data: { iterations: 1 },
  });
  expect(hold.status()).toBe(403);

  const shot = path.resolve(
    __dirname,
    "../../artifacts/studio/increment_7_lineage_screenshot.png",
  );
  await page.screenshot({ path: shot, fullPage: true });
});

test("collective game decisions and read-only replay",async({page})=>{
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-collective").click();
  await expect(page.getByTestId("collective-round")).toHaveText("0 / 12");
  await page.getByTestId("collective-discuss").click();
  await expect(page.getByTestId("collective-round")).toHaveText("1 / 12");
  await page.getByTestId("collective-reveal").click();
  await expect(page.getByTestId("collective-round")).toHaveText("2 / 12");
  await page.getByTestId("collective-agent").nth(1).click();
  await expect(page.getByTestId("collective-inspector")).toContainText("A02");
  await page.getByRole("button",{name:/0 initial/}).click();
  await expect(page.getByTestId("collective-round")).toHaveText("0 / 12");
  await expect(page.getByTestId("collective-discuss")).toBeDisabled();
  await page.getByRole("button",{name:"Latest round"}).click();
  await expect(page.getByTestId("collective-round")).toHaveText("2 / 12");
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_8_collective_screenshot.png"),fullPage:true});
});

test("scientific campaign seal execute inspect and export",async({page})=>{
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-analysis").click();
  await page.getByTestId("analysis-campaigns").click();
  await page.getByLabel("Predefined seeds",{exact:true}).fill("42,43");
  await page.getByLabel("Iterations",{exact:true}).fill("3");
  await page.getByLabel("Population multiplier",{exact:true}).fill("5");
  await page.getByTestId("campaign-create").click();
  await expect(page.getByTestId("campaign-state")).toHaveText("planned");
  await page.getByTestId("campaign-execute").click();
  await expect(page.getByTestId("campaign-state")).toHaveText("finished",{timeout:30000});
  await expect(page.getByTestId("campaign-execute")).toBeDisabled();
  await expect(page.getByRole("cell",{name:"completed",exact:true})).toHaveCount(2);
  await expect(page.getByTestId("campaign-accounting")).toContainText("Scalar checks this inspection");
  await page.getByRole("button",{name:"Refresh evidence",exact:true}).click();
  await expect(page.getByRole("cell",{name:"completed",exact:true})).toHaveCount(2);
  const download=page.waitForEvent("download");
  await page.getByTestId("campaign-export").click();
  expect((await download).suggestedFilename()).toMatch(/^campaign-.*\.json$/);
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_9_campaign_screenshot.png"),fullPage:true});
});


test("collective diversity models explain actual recorded updates",async({page})=>{
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-collective").click();
  await expect(page.getByTestId("collective-round")).toHaveText("0 / 12");
  await page.getByTestId("collective-condition").selectOption("diverse_rules");
  await page.getByRole("button",{name:"New experiment",exact:true}).click();
  await expect(page.getByTestId("collective-active-condition")).toContainText("Diverse fixed rules");
  await page.getByTestId("collective-reveal").click();
  await expect(page.getByTestId("collective-round")).toHaveText("1 / 12");
  await page.getByTestId("collective-discuss").click();
  await expect(page.getByTestId("collective-round")).toHaveText("2 / 12");
  await page.getByTestId("collective-agent").nth(2).click();
  await expect(page.getByTestId("collective-inspector")).toContainText("evidence_memory");
  await expect(page.getByTestId("collective-update")).toContainText("mean_of_received_public_clues");
  const assessment=page.getByTestId("collective-representation-evidence");
  await expect(assessment.getByTestId("research-record-identity")).toContainText('"diverse_rules",42,["reveal","discuss"],2,"A03"');
  await expect(assessment.getByTestId("agent-model-continuity")).toContainText("evidence_memory → evidence_memory");
  await expect(assessment).toContainText("Structural learning");
  await expect(assessment).toContainText("Not established");
  const recorded=await (await page.request.post("http://127.0.0.1:8765/api/collective/study",{data:{seed:42,actions:["reveal","discuss"],condition:"diverse_rules"}})).json();
  const start=recorded.frames[0].agents[2],end=recorded.frames[2].agents[2];
  await expect(assessment.getByTestId("agent-state-change")).toContainText("Initial "+start.belief.toFixed(2)+" → round 2 "+end.belief.toFixed(2));
  await page.getByTestId("collective-replay").fill("0");
  await expect(assessment.getByTestId("research-record-identity")).toContainText('"diverse_rules",42,[],0,"A03"');
  await expect(assessment.getByTestId("agent-state-change")).toContainText("round 0 "+start.belief.toFixed(2));
  await page.getByRole("button",{name:"Latest round",exact:true}).click();
  await page.getByTestId("collective-compare").click();
  await expect(page.getByTestId("collective-comparison")).toContainText("Homogeneous control");
  await expect(page.getByTestId("collective-comparison")).toContainText("Diverse rules + observation quality");
  await expect(page.getByTestId("collective-round")).toHaveText("2 / 12");
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_10_diversity_screenshot.png"),fullPage:true});
});


test("recorded collective validation evidence is read only",async({page})=>{
  const list=await (await page.request.get("http://127.0.0.1:8765/api/collective/validation/reports")).json();
  expect(list.items.length).toBeGreaterThan(0);
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-analysis").click();
  await page.getByTestId("analysis-validation").click();
  await expect(page.getByTestId("validation-totals")).toContainText("192 / 192");
  await expect(page.getByTestId("validation-layers")).toContainText("Verification layers");
  await expect(page.getByTestId("validation-check")).toContainText("no simulation rerun");
  await page.getByTestId("validation-counterexample").first().click();
  await expect(page.getByTestId("validation-frame")).toContainText("Round 0");
  await page.getByTestId("validation-round").fill("12");
  await expect(page.getByTestId("validation-frame")).toContainText("Round 12");
  const dl=page.waitForEvent("download");
  await page.getByTestId("validation-download").click();
  expect((await dl).suggestedFilename()).toMatch(/^validation-.*\.json$/);
  const after=await (await page.request.get("http://127.0.0.1:8765/api/collective/validation/reports")).json();
  expect(after.items).toEqual(list.items);
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_13_validation_screenshot.png"),fullPage:true});
});

test("increment 14 unified lab representation and perspective switching", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-representation").click();
  await expect(page.getByTestId("lab-shell")).toBeVisible();
  await expect(page.getByTestId("perspective-nav")).toBeVisible();
  await expect(page.getByTestId("lab-world-representation")).toBeVisible({ timeout: 15000 });
  await expect(page.getByTestId("rep-run")).toBeEnabled();
  await page.getByTestId("rep-run").click();
  await expect(page.getByTestId("rep-context-id")).toContainText("rep-");
  await page.getByTestId("rep-observation-training-0").click();
  await page.getByTestId("rep-model").selectOption("A");
  await expect(page.getByTestId("rep-selected-observation")).toContainText("-2.00000");
  const identity=await page.getByTestId("rep-context-id").textContent();
  await page.getByTestId("perspective-engineering").click();
  await expect(page.getByTestId("lab-world-representation")).toBeVisible();
  await expect(page.getByTestId("rep-context-id")).toHaveText(identity!);
  await expect(page.getByTestId("rep-model")).toHaveValue("A");
  await expect(page.getByTestId("lab-engineering-representation")).toBeVisible();
  await expect(page.getByTestId("rep-fits")).toBeVisible();
  await page.getByTestId("perspective-evidence").click();
  await expect(page.getByTestId("lab-evidence-representation")).toBeVisible();
  await expect(page.getByTestId("lab-world-representation")).toBeVisible();
  await expect(page.getByTestId("rep-context-id")).toHaveText(identity!);
  await expect(page.getByTestId("rep-selected-observation")).toContainText("training / 0");
  await expect(page.getByTestId("rep-verification-layers")).toContainText("Verification layers");
  await expect(page.getByTestId("rep-evidence-graph")).toContainText("Evidence graph");
  await page.screenshot({
    path: path.resolve(__dirname, "../../artifacts/studio/increment_14_representation_evidence_screenshot.png"),
    fullPage: true,
  });
  await page.getByTestId("perspective-world").click();
  await page.screenshot({
    path: path.resolve(__dirname, "../../artifacts/studio/increment_14_representation_world_screenshot.png"),
    fullPage: true,
  });
  await page.getByTestId("perspective-engineering").click();
  await page.screenshot({
    path: path.resolve(__dirname, "../../artifacts/studio/increment_14_representation_engineering_screenshot.png"),
    fullPage: true,
  });
});

test("increment 13 workspace screenshots and analysis surface switching", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("http://127.0.0.1:8765/");
  const shot = (name: string) =>
    page.screenshot({
      path: path.resolve(__dirname, `../../artifacts/studio/increment_13_${name}_screenshot.png`),
      fullPage: true,
    });

  await page.getByTestId("nav-collective").click();
  await expect(page.getByTestId("collective-workspace")).toBeVisible();
  await shot("agents");

  await page.getByTestId("nav-world").click();
  await expect(page.getByTestId("map-legend")).toBeVisible();
  await shot("world");

  await page.getByTestId("nav-evolution").click();
  await expect(page.getByRole("heading", { name: "Evolution", exact: true })).toBeVisible();
  await shot("evolution");

  await page.getByTestId("nav-lineage").click();
  await expect(page.getByRole("heading", { name: "Program lineage", exact: true })).toBeVisible();
  await shot("lineage");

  await page.getByTestId("nav-analysis").click();
  await expect(page.getByTestId("analysis-surface-nav")).toBeVisible();
  await page.getByTestId("analysis-campaigns").click();
  await expect(page.getByTestId("campaign-workspace")).toBeVisible();
  await shot("campaigns");
  await page.getByTestId("analysis-validation").click();
  await expect(page.getByTestId("validation-workspace")).toBeVisible();
  await page.getByTestId("analysis-comparison-tab").click();
  await expect(page.getByRole("heading", { name: "Numerical experiment comparison", exact: true })).toBeVisible();

  await page.setViewportSize({ width: 1100, height: 800 });
  await page.getByTestId("nav-world").click();
  await shot("world_narrow");
});


test("stationary instrument benchmark records and exports actual samples",async({page})=>{
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-sensing").click();
  await expect(page.getByTestId("sensing-empty")).toBeVisible();
  await page.getByTestId("sensing-run").click();
  await expect(page.getByTestId("sensing-totals")).toContainText("8192");
  await expect(page.getByTestId("sensing-totals")).toContainText("verified");
  await expect(page.getByTestId("sensing-channel")).toHaveCount(8);
  await page.getByTestId("sensing-sample").fill("15");
  await expect(page.getByTestId("sensing-frame")).toContainText("Sample 15");
  const d=page.waitForEvent("download");
  await page.getByTestId("sensing-export").click();
  expect((await d).suggestedFilename()).toMatch(/^sensing-.*\.json$/);
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/sensing_benchmark_screenshot.png"),fullPage:true});
});


test("historical mathematical source comparison preserves failed evaluation evidence",async({page})=>{
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-lineage").click();
  await page.getByLabel("Run filter").selectOption("openevolve_full_rewrite_run");
  await page.getByRole("button",{name:"Apply filters"}).click();
  await page.locator(".evo-list button").filter({hasText:"1202ee0b"}).click();
  await expect(page.getByTestId("structural-classification")).toHaveText("Other syntactic structure changes");
  await expect(page.getByTestId("structural-performance")).toContainText("not_comparable");
  const assessment=page.getByTestId("lineage-representation-evidence");
  await expect(assessment.getByTestId("research-record-identity")).toContainText("1202ee0b");
  await expect(assessment).toContainText("Other syntactic structure changes");
  await expect(assessment).toContainText("failed; not_comparable");
  await expect(assessment).toContainText("No agent or collective trial is bound");
  await expect(assessment).toContainText("Not established");
  await expect(page.getByTestId("structural-diff-row").first()).toBeVisible();
  await page.getByText("Static syntax trees (bounded outline)",{exact:true}).click();
  await expect(page.locator(".structural-trees")).toBeVisible();
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14_structural_diff_screenshot.png"),fullPage:true});
});


test("historical mathematical attempts include missing candidate records",async({page})=>{
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-lineage").click();
  await page.getByTestId("lineage-attempts-tab").click();
  await expect(page.getByTestId("historical-status")).toHaveText("Log reconciliation: reconciled");
  await expect(page.getByTestId("historical-totals")).toContainText("5,902");
  await expect(page.getByTestId("historical-attempt")).toHaveCount(3);
  await page.getByRole("button",{name:"Inspect recorded source",exact:true}).first().click();
  await expect(page.getByTestId("structural-comparison")).toBeVisible();
  await page.getByTestId("lineage-attempts-tab").click();
  await page.getByTestId("historical-run").selectOption("openevolve_diff_run");
  await expect(page.getByTestId("historical-totals")).toContainText("6,411");
  await expect(page.getByTestId("historical-attempt").first()).toContainText("No candidate generated");
  await expect(page.getByRole("button",{name:"Inspect recorded source",exact:true})).toHaveCount(0);
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14b_attempts_screenshot.png"),fullPage:true});
});


test("structural IDE opens actual archived code on startup",async({page})=>{
  await page.setViewportSize({width:1440,height:900});
  await page.goto("http://127.0.0.1:8765/");
  await page.getByTestId("nav-lineage").click();
  await expect(page.getByTestId("structural-ide")).toBeVisible();
  await expect(page.getByTestId("ide-ancestry-node")).toHaveCount(4);
  await expect(page.getByTestId("structural-comparison")).toBeVisible();
  await expect(page.getByTestId("structural-performance")).toContainText("not_comparable");
  await expect(page.getByTestId("ide-evidence")).toContainText("failed");
  await page.getByTestId("lineage-ast-tab").click();
  await expect(page.getByTestId("ide-ast").locator(".structural-trees")).toBeVisible();
  await page.getByTestId("lineage-source-tab").click();
  await page.getByLabel("Changes only").check();
  await expect(page.getByTestId("structural-diff-row").first()).toBeVisible();
  await page.getByTestId("ide-evidence-provenance").click();
  await expect(page.getByTestId("ide-evidence")).toContainText("Source SHA-256");
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14_ide_desktop_screenshot.png"),fullPage:true});
  await page.setViewportSize({width:980,height:800});
  await expect(page.getByTestId("lineage-inspector")).toBeVisible();
  await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14_ide_narrow_screenshot.png"),fullPage:true});
});


test("scientific evidence binds snapshot and verifies only a recorded scalar point",async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-lineage").click();
 await expect(page.getByTestId("structural-comparison")).toBeVisible();
 const snap=await (await page.request.get("http://127.0.0.1:8765/api/lineage/snapshot?run=openevolve_full_rewrite_run")).json();
 expect(snap.graph.snapshot_id).toBe(snap.inventory.snapshot_id);
 await expect(page.getByTestId("archive-snapshot")).toContainText(snap.inventory.snapshot_id.slice(0,12));
 const root=snap.inventory.programs.find((p:{parent_id:string|null})=>p.parent_id===null);
 const stale=await page.request.get("http://127.0.0.1:8765/api/lineage/programs/"+root.program_id+"?run=openevolve_full_rewrite_run&snapshot_scope=openevolve_full_rewrite_run&snapshot_id="+"0".repeat(64));
 expect(stale.status()).toBe(409);
 await page.locator(".evo-list button").filter({hasText:root.program_id.slice(0,8)}).click();
 await expect(page.getByTestId("scalar-evidence")).toContainText("consistent_with_reported_rounding");
 await expect(page.getByTestId("scalar-evidence")).toContainText("-1.4571648974");
 await page.getByTestId("ide-evidence-provenance").click();
 await expect(page.getByTestId("evaluator-provenance")).toContainText("qwen2.5-coder:7b");
 for(const width of [980,600]){
  await page.setViewportSize({width,height:800});
  await expect(page.getByTestId("lineage-inspector")).toBeVisible();
 }
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14c_evidence_screenshot.png"),fullPage:true});
});


test("structural IDE navigates real source differences and restores focus layout",async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-lineage").click();
 await expect(page.getByTestId("structural-comparison")).toBeVisible();
 const all=page.getByTestId("structural-diff-row");
 const count=await all.count();
 expect(count).toBeGreaterThan(1);
 await expect(page.getByTestId("diff-summary")).toContainText("change blocks");
 await page.getByRole("button",{name:"Next change or match",exact:true}).click();
 await expect(page.getByTestId("diff-position")).toContainText("1 /");
 await expect(page.locator('[data-row-index][data-active="true"]')).toHaveCount(1);
 await page.getByLabel("Changes only").check();
 expect(await all.count()).toBeLessThan(count);
 await page.getByLabel("Changes only").uncheck();
 const source=await all.locator("code").allTextContents();
 const term=source.join(" ").match(/[A-Za-z_][A-Za-z_0-9]{4,}/)?.[0];
 expect(term).toBeTruthy();
 await page.getByLabel("Find in visible source").fill(term!);
 await page.getByRole("button",{name:"Next change or match",exact:true}).click();
 await expect(page.getByTestId("diff-position")).toContainText("matches");
 await expect(page.locator('[data-row-index][data-active="true"] mark').first()).toBeVisible();
 await page.getByLabel("Find in visible source").fill("___no_such_archived_text___");
 await expect(page.getByRole("button",{name:"Next change or match",exact:true})).toBeDisabled();
 await page.getByLabel("Find in visible source").clear();
 const before=await page.locator(".ide-editor").boundingBox();
 await page.getByTestId("ide-focus").click();
 await expect(page.getByTestId("lineage-inspector")).toBeHidden();
 const after=await page.locator(".ide-editor").boundingBox();
 expect(after!.width).toBeGreaterThan(before!.width);
 await expect(page.getByTestId("ide-evidence")).toBeVisible();
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14d_code_focus_screenshot.png"),fullPage:true});
 await page.getByTestId("ide-focus").click();
 await expect(page.getByTestId("lineage-inspector")).toBeVisible();
 await page.getByLabel("Find program",{exact:true}).fill("1202ee0b");
 await expect(page.getByTestId("explorer-matches")).toContainText("1 of 4");
 await expect(page.locator(".evo-list button")).toHaveCount(1);
 await expect(page.getByTestId("ide-ancestry-node")).toHaveCount(4);
 await page.locator(".evo-list button").click();
 await expect(page.getByTestId("ide-selection")).toContainText("1202ee0b");
 await expect(page.getByTestId("structural-performance")).toContainText("not_comparable");
 await page.getByLabel("Find program",{exact:true}).clear();
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/increment_14d_code_inspection_screenshot.png"),fullPage:true});
});


test("robot laboratory projects 3D geometry and replays snapshot-bound historical records",async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-lineage").click();
 await expect(page.getByTestId("robot-lab")).toBeVisible();
 await expect(page.getByTestId("robot-history-record")).toHaveCount(4);
 await expect(page.getByTestId("robot-readout")).toContainText("failed");
 const polygon=page.getByTestId("robot-mesh").locator("polygon").first();
 const before=await polygon.getAttribute("points");
 expect(await page.getByTestId("robot-mesh").locator("polygon").count()).toBeGreaterThan(100);
 await page.getByLabel("Camera orbit",{exact:true}).fill("35");
 await expect.poll(()=>polygon.getAttribute("points")).not.toBe(before);
 await page.getByRole("button",{name:"Reset camera",exact:true}).click();
 await expect.poll(()=>polygon.getAttribute("points")).toBe(before);
 await page.getByTestId("robot-history-record").filter({hasText:"88387854"}).click();
 await expect(page.getByTestId("robot-readout")).toContainText("successful");
 await expect(page.getByTestId("robot-readout")).toContainText("consistent_with_reported_rounding");
 await expect(page.getByText("Marker: independently checked rounded historical point.",{exact:false})).toBeVisible();
 await expect(page.getByTestId("lineage-inspector")).toContainText("88387854");
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/robot_lab_baseline_screenshot.png"),fullPage:false});
 await page.getByRole("button",{name:"Next recorded program",exact:true}).click();
 await expect(page.getByTestId("robot-readout")).toContainText("failed");
 await expect(page.getByTestId("robot-readout")).toContainText("No successful score");
 await expect(page.getByTestId("structural-performance")).toContainText("not_comparable");
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/robot_lab_failed_record_screenshot.png"),fullPage:false});
 await page.getByRole("button",{name:"Inspect program ↓",exact:true}).click();
 await expect(page.getByTestId("structural-comparison")).toBeVisible();
 await page.setViewportSize({width:600,height:850});
 await expect(page.getByTestId("robot-scene")).toBeVisible();
 await expect(page.getByTestId("lineage-inspector")).toBeVisible();
 await page.getByRole("button",{name:"Collapse lab",exact:true}).click();
 await expect(page.getByTestId("robot-scene")).toHaveCount(0);
 await page.getByRole("button",{name:"Show 3D lab",exact:true}).click();
 await expect(page.getByTestId("robot-scene")).toBeVisible();
 const hold=await page.request.post("http://127.0.0.1:8765/api/math/discover",{data:{iterations:1}});
 expect(hold.status()).toBe(403);
});


test("stationary instrument World and evidence retain one report across perspectives",async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-sensing").click();
 await page.getByTestId("sensing-run").click();
 await expect(page.getByTestId("instrument-lab")).toBeVisible();
 await page.getByTestId("sensing-sample").fill("7");
 await page.getByTestId("instrument-S03").click();
 await expect(page.getByTestId("instrument-selected")).toContainText("S03");
 const selected=await page.getByTestId("instrument-selected").textContent();
 await page.getByTestId("perspective-world").click();
 await expect(page.getByTestId("instrument-selected")).toHaveText(selected!);
 await page.getByTestId("perspective-evidence").click();
 await expect(page.getByTestId("instrument-selected")).toHaveText(selected!);
 await expect(page.getByTestId("sensing-sample")).toHaveValue("7");
 await expect(page.getByTestId("instrument-S03")).toHaveAttribute("aria-pressed","true");
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/unified_instrument_lab_screenshot.png"),fullPage:false});
});

test("U3 persistent experiment explorer and explicit protocol capabilities",async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-representation").click();
 await expect(page.getByTestId("experiment-explorer")).toBeVisible();
 await expect(page.getByTestId("nav-representation")).toHaveAttribute("aria-current","page");
 await expect(page.getByTestId("workbench-context")).toContainText("Training / held-out observation index");
 await page.getByTestId("perspective-evidence").click();
 await expect(page.getByTestId("lab-world-representation")).toBeVisible();
 await page.getByTestId("nav-sensing").click();
 await expect(page.getByTestId("workbench-context")).toContainText("Recorded sample index");
 await expect(page.getByTestId("sensing-workspace")).toBeVisible();
 await page.getByTestId("nav-world").click();
 await expect(page.getByTestId("map-legend")).toBeVisible();
 await expect(page.getByTestId("perspective-engineering")).toBeDisabled();
 await expect(page.getByTestId("perspective-evidence")).toBeDisabled();
 await expect(page.getByTestId("workbench-context")).toContainText("Simulation step / time");
 await page.getByTestId("nav-collective").click();
 await page.getByTestId("perspective-world").click();
 await expect(page.getByTestId("collective-workspace")).toBeVisible();
 await expect(page.getByTestId("context-capability")).toHaveText("embedded");
 await page.getByTestId("perspective-evidence").click();
 await expect(page.getByTestId("validation-workspace")).toBeVisible();
 await expect(page.getByTestId("context-capability")).toHaveText("separate archive");
 await page.getByTestId("nav-analysis").click();
 await expect(page.getByTestId("nav-analysis")).toHaveAttribute("aria-current","page");
 await expect(page.getByTestId("analysis-surface-nav")).toBeVisible();
 await page.getByTestId("nav-representation").click();
 await expect(page.getByTestId("lab-world-representation")).toBeVisible();
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/u3_workbench_desktop_screenshot.png"),fullPage:false});
 await page.setViewportSize({width:600,height:850});
 await expect(page.getByTestId("experiment-explorer")).toBeVisible();
 await expect(page.getByTestId("lab-world-representation")).toBeVisible();
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/u3_workbench_narrow_screenshot.png"),fullPage:false});
});

test("U4 observation identity and index navigation share the selected sealed record",async({page})=>{
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-representation").click();
 await expect(page.getByTestId("rep-run")).toBeEnabled();
 await page.getByTestId("rep-run").click();
 await page.getByTestId("rep-observation-training-0").click();
 const readout=page.getByTestId("shared-observation-readout");
 const before=JSON.parse((await readout.getAttribute("data-observation-key"))!);
 expect(before[0]).toBe("representation");expect(before[2]).toMatch(/^[a-f0-9]{64}$/);
 await page.getByRole("button",{name:"Next observation",exact:true}).click();
 await expect(page.getByTestId("rep-selected-observation")).toContainText("training / 1");
 const next=JSON.parse((await readout.getAttribute("data-observation-key"))!);
 expect(next.slice(0,4)).toEqual(before.slice(0,4));expect(next[4]).toBe(1);
 await page.getByTestId("perspective-evidence").click();
 await expect(readout).toHaveAttribute("data-observation-key",JSON.stringify(next));
 await page.getByTestId("nav-sensing").click();
 await page.getByTestId("sensing-run").click();
 await expect(page.getByTestId("instrument-lab")).toBeVisible();
 await page.getByTestId("instrument-S03").click();
 await page.getByRole("button",{name:"Next sample",exact:true}).click();
 const sample=JSON.parse((await page.getByTestId("shared-observation-readout").getAttribute("data-observation-key"))!);
 expect(sample[0]).toBe("sensing");expect(sample[2]).toMatch(/^[a-f0-9]{64}$/);
 expect(sample[5]).toBe(1);expect(sample[6]).toBe("S03");
 await page.getByTestId("perspective-evidence").click();
 await expect(page.getByTestId("shared-observation-readout")).toHaveAttribute("data-observation-key",JSON.stringify(sample));
});

test("U5 shared camera renders actual representation residuals and preserves selection",async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto("http://127.0.0.1:8765/");
 await page.getByTestId("nav-representation").click();
 await expect(page.getByTestId("rep-run")).toBeEnabled();
 await page.getByTestId("rep-run").click();
 await page.getByTestId("rep-residual-view").click();
 await expect(page.getByTestId("residual-world")).toBeVisible();
 await page.getByTestId("rep-model").selectOption("A");
 const p=page.getByTestId("residual-point-training-0");
 await p.focus();await page.keyboard.press("Enter");
 await expect(page.getByTestId("rep-selected-observation")).toContainText("-2.00000");
 await expect(p).toHaveAttribute("aria-pressed","true");
 const before=await p.locator("circle").getAttribute("cx");
 await page.getByLabel("Camera orbit",{exact:true}).fill("35");
 await expect.poll(()=>p.locator("circle").getAttribute("cx")).not.toBe(before);
 await page.getByRole("button",{name:"Reset camera",exact:true}).click();
 await expect.poll(()=>p.locator("circle").getAttribute("cx")).toBe(before);
 await page.getByTestId("perspective-evidence").click();
 await expect(p).toHaveAttribute("aria-pressed","true");
 await page.getByTestId("rep-model").selectOption("B");
 await expect(page.getByTestId("rep-selected-observation")).toContainText("0.00000");
 await page.screenshot({path:path.resolve(__dirname,"../../artifacts/studio/u5_residual_world_screenshot.png"),fullPage:false});
 await page.getByTestId("nav-sensing").click();
 await page.getByTestId("sensing-run").click();
 const polygon=page.getByTestId("instrument-mesh-S03").locator("polygon").first();
 await expect(polygon).toBeVisible();
 const original=await polygon.getAttribute("points");
 await page.getByLabel("Camera orbit",{exact:true}).fill("40");
 await expect.poll(()=>polygon.getAttribute("points")).not.toBe(original);
 await page.getByRole("button",{name:"Reset camera",exact:true}).click();
 await expect.poll(()=>polygon.getAttribute("points")).toBe(original);
});
