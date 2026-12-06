import ReactECharts from "echarts-for-react";
import { useEffect, useMemo, useState } from "react";
import { ExperimentNarrative, SciRow, SciSection } from "../components/SciSection";

type ExperimentSummary = {
  experiment_id: string;
  schema_version?: string;
  seed?: number;
  value?: number;
  nfev?: number;
  success?: boolean;
  termination_reason?: string;
  wall_time_s?: number;
  generation_count_callback?: number;
  population_snapshot_count?: number;
  candidate_observation_count?: number;
  callback_mode?: string;
  recorded_at?: string;
};

type Candidate = {
  candidate_id: string;
  x: number;
  y: number;
  objective: number;
  native_iteration?: number;
};

type Generation = {
  native_iteration: number | null;
  nfev: number | null;
  best_x: number | null;
  best_y: number | null;
  best_objective: number | null;
  median_objective: number | null;
  objective_quantiles: Record<string, number> | null;
  population_dispersion: number | null;
  objective_dispersion: number | null;
  convergence: number | null;
  population: Candidate[] | null;
  population_availability: string;
  missing_fields?: string[];
  observation_provenance?: string;
};

type EvolutionRecord = {
  experiment_id: string;
  schema_version?: string;
  legacy_record?: boolean;
  objective_formula: string;
  seed: number;
  generation_records: Generation[];
  terminal_population: Candidate[] | null;
  characteristics: {
    best_objective_history: number[];
    median_objective_history?: Array<number | null>;
    population_dispersion_history?: Array<number | null>;
    nfev_history?: Array<number | null>;
    definitions: Record<string, string>;
  };
  result: { x: number; y: number; value: number; nfev: number };
  termination: { success: boolean; reason: string; nfev: number; nit: number };
  wall_time_s: number;
  dependencies: Record<string, string>;
  source_revision: string | null;
  population_snapshot_count?: number;
  candidate_observation_count?: number;
  solver?: { callback_mode?: string; scipy_version?: string };
};

type Grid = { x: number[]; y: number[]; z: number[][] };

export function EvolutionWorkspace() {
  const [items, setItems] = useState<ExperimentSummary[]>([]);
  const [record, setRecord] = useState<EvolutionRecord | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<Record<string, unknown> | null>(null);
  const [grid, setGrid] = useState<Grid | null>(null);
  const [genIndex, setGenIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [selected, setSelected] = useState<Candidate | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  const refreshList = async () => {
    const r = await fetch("/api/evolution/inventory");
    const body = await r.json();
    setItems(body.recorded_experiments || []);
  };

  useEffect(() => {
    void refreshList();
    void fetch("/api/evolution/objective-grid?n=61")
      .then((r) => r.json())
      .then((g: Grid) => setGrid(g))
      .catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    if (!playing || !record) return;
    const id = window.setInterval(() => {
      setGenIndex((i) => {
        const max = Math.max(0, (record.generation_records?.length || 1) - 1);
        if (i >= max) {
          setPlaying(false);
          return i;
        }
        return i + 1;
      });
    }, 450);
    return () => window.clearInterval(id);
  }, [playing, record]);

  // Clear candidate when generation changes — avoid stale selection from another gen.
  useEffect(() => {
    setSelected(null);
  }, [genIndex, record?.experiment_id]);

  const load = async (id: string) => {
    setError(null);
    const r = await fetch(`/api/evolution/experiments/${id}`);
    if (!r.ok) {
      setError("experiment not found");
      return;
    }
    const body = (await r.json()) as EvolutionRecord;
    setRecord(body);
    setGenIndex(0);
    setSelected(null);
    setPlaying(false);
  };

  const run = async () => {
    setRunning(true);
    setError(null);
    try {
      const r = await fetch("/api/evolution/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ seed: 42, maxiter: 10, popsize: 12, polish: false }),
      });
      const body = await r.json();
      if (!r.ok) throw new Error(JSON.stringify(body));
      await refreshList();
      setRecord(body as EvolutionRecord);
      setGenIndex(0);
    } catch (e) {
      setError(String(e));
    } finally {
      setRunning(false);
    }
  };

  const toggleCompare = (id: string) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev,
    );
  };

  const runCompare = async () => {
    if (compareIds.length < 2) {
      setError("Select at least two recorded experiments to compare");
      return;
    }
    const r = await fetch("/api/evolution/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ experiment_ids: compareIds }),
    });
    setComparison(await r.json());
  };

  const exportJson = () => {
    if (!record) return;
    const blob = new Blob([JSON.stringify(record, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${record.experiment_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const gen: Generation | undefined = record?.generation_records?.[genIndex];
  // Authoritative population for the selected generation only — never substitute terminal.
  const pop: Candidate[] = gen?.population ?? [];
  const populationMissing = !gen?.population;

  const contourOption = useMemo(() => {
    if (!grid) return {};
    const scatter = pop.map((c) => [c.x, c.y, c.objective]);
    const best =
      gen?.best_x != null && gen?.best_y != null ? [[gen.best_x, gen.best_y]] : [];
    return {
      backgroundColor: "transparent",
      title: {
        text: populationMissing
          ? `Objective surface — generation population unavailable (${gen?.population_availability || "empty"})`
          : `Objective surface + population @ native iteration ${gen?.native_iteration ?? "—"}`,
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      tooltip: {},
      xAxis: { type: "value", min: -5, max: 5, name: "x" },
      yAxis: { type: "value", min: -5, max: 5, name: "y" },
      visualMap: {
        min: Math.min(...grid.z.flat()),
        max: Math.max(...grid.z.flat()),
        calculable: true,
        orient: "horizontal",
        left: "center",
        bottom: 0,
        textStyle: { color: "#8b9aab" },
      },
      series: [
        {
          type: "heatmap",
          data: grid.x.flatMap((x, ix) => grid.y.map((y, iy) => [x, y, grid.z[iy][ix]])),
        },
        {
          type: "scatter",
          data: scatter,
          symbolSize: 9,
          itemStyle: { color: "#559DFF" },
          name: "selected generation population",
        },
        {
          type: "scatter",
          data: best,
          symbolSize: 14,
          itemStyle: { color: "#E9C77A" },
          name: "best @ selected generation",
        },
      ],
    };
  }, [grid, pop, gen, populationMissing]);

  const histOption = useMemo(() => {
    const best = record?.characteristics?.best_objective_history || [];
    const med = (record?.characteristics?.median_objective_history || []).map((v) =>
      v == null ? null : v,
    );
    const disp = (record?.characteristics?.population_dispersion_history || []).map((v) =>
      v == null ? null : v,
    );
    const nfev = (record?.characteristics?.nfev_history || []).map((v) => (v == null ? null : v));
    const xs = (record?.generation_records || []).map((g) => g.native_iteration ?? "");
    return {
      backgroundColor: "transparent",
      legend: { textStyle: { color: "#8b9aab" }, top: 0 },
      title: {
        text: "Histories vs native iteration (quality ≠ cost ≠ convergence)",
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: xs, name: "nit" },
      yAxis: [
        { type: "value", name: "f / dispersion" },
        { type: "value", name: "nfev", splitLine: { show: false } },
      ],
      series: [
        { type: "line", data: best, name: "best f", itemStyle: { color: "#69BDB0" } },
        { type: "line", data: med, name: "median f", itemStyle: { color: "#559DFF" } },
        { type: "line", data: disp, name: "pop dispersion", itemStyle: { color: "#E9C77A" } },
        {
          type: "line",
          data: nfev,
          name: "nfev",
          yAxisIndex: 1,
          itemStyle: { color: "#c58cff" },
        },
      ],
    };
  }, [record]);

  const distOption = useMemo(() => {
    const vals = pop.map((c) => c.objective).sort((a, b) => a - b);
    return {
      backgroundColor: "transparent",
      title: {
        text: populationMissing
          ? "Objective distribution — no population for this generation"
          : `Objective distribution @ nit ${gen?.native_iteration ?? "—"}`,
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      xAxis: { type: "category", data: vals.map((_, i) => i), show: false },
      yAxis: { type: "value", name: "f" },
      series: [{ type: "bar", data: vals, itemStyle: { color: "#559DFF" }, barWidth: 4 }],
    };
  }, [pop, populationMissing, gen]);

  return (
    <div className="workspace-stack">
      <ExperimentNarrative
        question="How does the observed numerical candidate population change during the mathematical search?"
        computing="SciPy differential_evolution on the documented scalar objective; populations copied from intermediate_result callbacks."
        observe="Objective landscape, selected-generation candidates, best/median histories, dispersion, and evaluation counts."
        supports="Recorded population snapshots, recomputable objectives, and termination status for this numerical laboratory only."
        unknown="Persistent candidate ancestry; causal links to World tracers; whether convergence equals solution quality (they differ)."
      />
    <div className="evolution-workspace">
      <aside className="panel left">
        <h2>Evolution</h2>
        <p className="hint">
          Numerical SciPy populations only. Inventory is read-only. Convergence ≠ solution quality ≠
          computational cost.
        </p>
        <div className="btn-row">
          <button type="button" onClick={() => void run()} disabled={running}>
            {running ? "Running…" : "Run reference (seed 42)"}
          </button>
          <button type="button" className="secondary" onClick={() => void refreshList()}>
            Refresh inventory
          </button>
          <button type="button" className="secondary" onClick={exportJson} disabled={!record}>
            Export
          </button>
        </div>
        {error && <div className="error-banner">{error}</div>}
        <h3>Recorded experiments</h3>
        <ul className="evo-list">
          {items.map((it) => (
            <li key={it.experiment_id}>
              <div className="btn-row">
                <button
                  type="button"
                  className="secondary"
                  data-testid="evo-load"
                  onClick={() => void load(it.experiment_id)}
                >
                  {it.experiment_id}
                </button>
                <label className="check">
                  <input
                    type="checkbox"
                    checked={compareIds.includes(it.experiment_id)}
                    onChange={() => toggleCompare(it.experiment_id)}
                  />
                  compare
                </label>
              </div>
              <span className="mono hint">
                seed={it.seed ?? "—"} · f={it.value?.toFixed?.(4) ?? "—"} · nfev={it.nfev ?? "—"} ·
                pops={it.population_snapshot_count ?? "—"}
              </span>
            </li>
          ))}
          {items.length === 0 && (
            <li className="hint">No recorded experiments — run explicitly to create one.</li>
          )}
        </ul>
        <div className="btn-row">
          <button
            type="button"
            className="secondary"
            data-testid="evo-compare"
            onClick={() => void runCompare()}
            disabled={compareIds.length < 2}
          >
            Compare selected
          </button>
        </div>
        {record && (
          <>
            <h3>Generation playback</h3>
            <div className="btn-row">
              <button
                type="button"
                className="secondary"
                data-testid="evo-play"
                onClick={() => setPlaying(true)}
              >
                Play
              </button>
              <button type="button" className="secondary" onClick={() => setPlaying(false)}>
                Pause
              </button>
              <button
                type="button"
                className="secondary"
                data-testid="evo-step"
                onClick={() =>
                  setGenIndex((i) =>
                    Math.min(i + 1, Math.max(0, (record.generation_records?.length || 1) - 1)),
                  )
                }
              >
                Step
              </button>
            </div>
            <input
              type="range"
              data-testid="evo-gen-slider"
              min={0}
              max={Math.max(0, (record.generation_records?.length || 1) - 1)}
              value={genIndex}
              onChange={(e) => {
                setPlaying(false);
                setGenIndex(Number(e.target.value));
              }}
            />
            <pre className="mini" data-testid="evo-gen-inspector">
              {JSON.stringify(
                {
                  experiment_id: record.experiment_id,
                  schema_version: record.schema_version,
                  callback_mode: record.solver?.callback_mode,
                  selected_index: genIndex,
                  native_iteration: gen?.native_iteration,
                  nfev: gen?.nfev,
                  best_objective: gen?.best_objective,
                  median_objective: gen?.median_objective,
                  population_dispersion: gen?.population_dispersion,
                  objective_dispersion: gen?.objective_dispersion,
                  convergence: gen?.convergence,
                  population_size: pop.length,
                  population_availability: gen?.population_availability,
                  missing_fields: gen?.missing_fields,
                  termination: record.termination,
                  wall_time_s: record.wall_time_s,
                  note: "All panels use this selected generation only — terminal population is not substituted for earlier gens.",
                },
                null,
                2,
              )}
            </pre>
          </>
        )}
        {comparison && (
          <pre className="mini" data-testid="evo-comparison">
            {JSON.stringify(comparison, null, 2)}
          </pre>
        )}
      </aside>

      <section className="evo-main">
        <div className="evo-chart" data-testid="evo-contour">
          <ReactECharts option={contourOption} style={{ height: "100%", width: "100%" }} notMerge />
        </div>
        <div className="evo-charts-row">
          <div className="evo-chart-sm">
            <ReactECharts option={histOption} style={{ height: "100%", width: "100%" }} notMerge />
          </div>
          <div className="evo-chart-sm" data-testid="evo-dist">
            <ReactECharts option={distOption} style={{ height: "100%", width: "100%" }} notMerge />
          </div>
        </div>
        <div className="evo-candidates">
          <h3>
            Candidates @ native iteration {gen?.native_iteration ?? "—"}
            {populationMissing ? " (empty — not fabricated)" : ` (${pop.length})`}
          </h3>
          <div className="btn-row">
            {pop.slice(0, 32).map((c) => (
              <button
                key={c.candidate_id}
                type="button"
                className="secondary"
                data-testid="evo-candidate"
                onClick={() => setSelected(c)}
              >
                {c.candidate_id} · f={c.objective.toFixed(3)}
              </button>
            ))}
          </div>
        </div>
      </section>

      <aside className="panel right">
        <h2>Inspector</h2>
        <div data-testid="evo-inspector">
          {selected ? (
            <SciSection title="Selected candidate">
              <SciRow label="ID" value={selected.candidate_id} mono />
              <SciRow label="Generation (nit)" value={String(gen?.native_iteration ?? "—")} mono />
              <SciRow label="Coordinates" value={`x=${selected.x.toFixed(4)}, y=${selected.y.toFixed(4)}`} mono />
              <SciRow label="Objective f" value={selected.objective.toFixed(6)} mono />
              <SciRow label="Ancestry" value="Not invented — SciPy DE provides no persistent parents" />
            </SciSection>
          ) : record ? (
            <>
              <SciSection title="Selected generation">
                <SciRow label="Experiment" value={record.experiment_id} mono />
                <SciRow label="Native iteration" value={String(gen?.native_iteration ?? "—")} mono />
                <SciRow label="Evaluations (nfev)" value={String(gen?.nfev ?? "—")} mono />
                <SciRow label="Best f" value={gen?.best_objective?.toFixed?.(6) ?? "—"} mono />
                <SciRow label="Median f" value={gen?.median_objective?.toFixed?.(6) ?? "—"} mono />
                <SciRow label="Population dispersion" value={gen?.population_dispersion?.toFixed?.(4) ?? "unavailable"} mono />
                <SciRow label="Convergence metric" value={gen?.convergence?.toFixed?.(6) ?? "—"} mono />
                <SciRow label="Population" value={populationMissing ? "Honest empty — not fabricated" : `${pop.length} candidates`} />
              </SciSection>
              <SciSection title="Termination">
                <SciRow label="Success" value={record.termination.success ? "Yes" : "No"} />
                <SciRow label="Reason" value={record.termination.reason} />
                <SciRow label="Total nfev" value={String(record.result.nfev)} mono />
                <SciRow label="Wall time" value={`${record.wall_time_s} s`} mono />
              </SciSection>
            </>
          ) : (
            <p className="hint">Load or run a recorded numerical experiment.</p>
          )}
        </div>
      </aside>
    </div>
    </div>
  );
}
