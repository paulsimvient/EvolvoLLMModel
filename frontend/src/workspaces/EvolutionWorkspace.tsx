import ReactECharts from "echarts-for-react";
import { useEffect, useMemo, useState } from "react";

type ExperimentSummary = {
  experiment_id: string;
  value?: number;
  nfev?: number;
  success?: boolean;
  generation_count_callback?: number;
  recorded_at?: string;
};

type EvolutionRecord = {
  experiment_id: string;
  objective_formula: string;
  seed: number;
  generation_records: Array<{
    generation: number;
    best_x: number;
    best_y: number;
    best_objective: number;
    convergence: number;
    population: null;
  }>;
  terminal_population: Array<{
    candidate_id: string;
    x: number;
    y: number;
    objective: number;
    generation: number;
  }> | null;
  characteristics: {
    best_objective_history: number[];
    median_objective_terminal: number | null;
    objective_quantiles_terminal: Record<string, number> | null;
    population_dispersion_terminal: number | null;
    objective_dispersion_terminal: number | null;
    computational_effort_nfev: number;
    definitions: Record<string, string>;
  };
  result: { x: number; y: number; value: number; nfev: number };
  termination: { success: boolean; reason: string; nfev: number; nit: number };
  wall_time_s: number;
  dependencies: Record<string, string>;
  source_revision: string | null;
};

type Grid = { x: number[]; y: number[]; z: number[][] };

export function EvolutionWorkspace() {
  const [items, setItems] = useState<ExperimentSummary[]>([]);
  const [record, setRecord] = useState<EvolutionRecord | null>(null);
  const [grid, setGrid] = useState<Grid | null>(null);
  const [genIndex, setGenIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [selected, setSelected] = useState<Record<string, unknown> | null>(null);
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
    }, 400);
    return () => window.clearInterval(id);
  }, [playing, record]);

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
        body: JSON.stringify({ seed: 42, maxiter: 25, popsize: 12 }),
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

  const gen = record?.generation_records?.[genIndex];
  const pop = record?.terminal_population || [];

  const contourOption = useMemo(() => {
    if (!grid) return {};
    const scatter = pop.map((c) => [c.x, c.y, c.objective]);
    const best = gen ? [[gen.best_x, gen.best_y]] : [];
    return {
      backgroundColor: "transparent",
      title: {
        text: "Objective surface + terminal population (recorded)",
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
          data: grid.x.flatMap((x, ix) =>
            grid.y.map((y, iy) => [x, y, grid.z[iy][ix]]),
          ),
          emphasis: { itemStyle: { shadowBlur: 0 } },
        },
        {
          type: "scatter",
          data: scatter,
          symbolSize: 8,
          itemStyle: { color: "#559DFF" },
          name: "terminal population",
        },
        {
          type: "scatter",
          data: best,
          symbolSize: 14,
          itemStyle: { color: "#E9C77A" },
          name: "callback best @ generation",
        },
      ],
    };
  }, [grid, pop, gen]);

  const histOption = useMemo(() => {
    const hist = record?.characteristics?.best_objective_history || [];
    return {
      backgroundColor: "transparent",
      title: {
        text: "Best objective vs generation (callback evidence)",
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      xAxis: { type: "category", data: hist.map((_, i) => i) },
      yAxis: { type: "value", name: "f" },
      series: [{ type: "line", data: hist, itemStyle: { color: "#69BDB0" } }],
    };
  }, [record]);

  const distOption = useMemo(() => {
    const vals = pop.map((c) => c.objective).sort((a, b) => a - b);
    return {
      backgroundColor: "transparent",
      title: {
        text: "Terminal objective distribution (recorded)",
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      xAxis: { type: "category", data: vals.map((_, i) => i), show: false },
      yAxis: { type: "value", name: "f" },
      series: [{ type: "bar", data: vals, itemStyle: { color: "#559DFF" }, barWidth: 4 }],
    };
  }, [pop]);

  return (
    <div className="evolution-workspace">
      <aside className="panel left">
        <h2>Evolution</h2>
        <p className="hint">
          Numerical SciPy differential evolution on the documented objective. Not OpenEvolve
          lineage. Not autonomous agents. Inventory is read-only.
        </p>
        <div className="btn-row">
          <button type="button" onClick={() => void run()} disabled={running}>
            {running ? "Running…" : "Run SciPy experiment"}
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
              <button
                type="button"
                className="secondary"
                onClick={() => void load(it.experiment_id)}
              >
                {it.experiment_id}
              </button>
              <span className="mono hint">
                f={it.value?.toFixed?.(4) ?? "—"} · nfev={it.nfev ?? "—"}
              </span>
            </li>
          ))}
          {items.length === 0 && (
            <li className="hint">No recorded experiments — run explicitly to create one.</li>
          )}
        </ul>
        {record && (
          <>
            <h3>Generation timeline</h3>
            <div className="btn-row">
              <button type="button" className="secondary" onClick={() => setPlaying(true)}>
                Play
              </button>
              <button type="button" className="secondary" onClick={() => setPlaying(false)}>
                Pause
              </button>
              <button
                type="button"
                className="secondary"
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
              min={0}
              max={Math.max(0, (record.generation_records?.length || 1) - 1)}
              value={genIndex}
              onChange={(e) => {
                setPlaying(false);
                setGenIndex(Number(e.target.value));
              }}
            />
            <pre className="mini">
              {JSON.stringify(
                {
                  experiment_id: record.experiment_id,
                  generation: genIndex,
                  callback_best: gen,
                  termination: record.termination,
                  wall_time_s: record.wall_time_s,
                  nfev: record.result.nfev,
                  note: "Per-generation full populations are not invented — SciPy callback provides best only.",
                },
                null,
                2,
              )}
            </pre>
          </>
        )}
      </aside>

      <section className="evo-main">
        <div className="evo-chart">
          <ReactECharts option={contourOption} style={{ height: "100%", width: "100%" }} />
        </div>
        <div className="evo-charts-row">
          <div className="evo-chart-sm">
            <ReactECharts option={histOption} style={{ height: "100%", width: "100%" }} />
          </div>
          <div className="evo-chart-sm">
            <ReactECharts option={distOption} style={{ height: "100%", width: "100%" }} />
          </div>
        </div>
        <div className="evo-candidates">
          <h3>Terminal population candidates</h3>
          <div className="btn-row">
            {pop.slice(0, 24).map((c) => (
              <button
                key={c.candidate_id}
                type="button"
                className="secondary"
                onClick={() => setSelected(c as unknown as Record<string, unknown>)}
              >
                {c.candidate_id} · f={c.objective.toFixed(3)}
              </button>
            ))}
          </div>
        </div>
      </section>

      <aside className="panel right">
        <h2>Candidate inspector</h2>
        <pre className="inspector-body">
          {JSON.stringify(
            selected ||
              (record
                ? {
                    experiment: record.experiment_id,
                    objective: record.objective_formula,
                    characteristics: record.characteristics,
                    dependencies: record.dependencies,
                    source_revision: record.source_revision,
                    message: "Select a terminal candidate, or inspect experiment characteristics.",
                  }
                : { message: "Load or run an experiment." }),
            null,
            2,
          )}
        </pre>
      </aside>
    </div>
  );
}
