import ReactECharts from "echarts-for-react";
import { useEffect, useMemo, useState } from "react";

type ExpSummary = {
  experiment_id: string;
  seed?: number;
  value?: number;
  nfev?: number;
  wall_time_s?: number;
  termination_reason?: string;
  success?: boolean;
  population_snapshot_count?: number;
  candidate_observation_count?: number;
  schema_version?: string;
};

type Generation = {
  native_iteration?: number | null;
  nfev?: number | null;
  best_objective?: number | null;
  median_objective?: number | null;
  population_dispersion?: number | null;
  population?: Array<{ objective: number }> | null;
  population_availability?: string;
};

type Recorded = {
  experiment_id: string;
  schema_version?: string;
  seed?: number;
  objective_formula?: string;
  generation_records?: Generation[];
  result?: { value?: number; nfev?: number };
  termination?: { success?: boolean; reason?: string };
  wall_time_s?: number;
  population_snapshot_count?: number;
  candidate_observation_count?: number;
  legacy_record?: boolean;
  legacy_records_note?: string;
  characteristics?: { definitions?: Record<string, string> };
  solver?: { callback_mode?: string; scipy_version?: string };
};

/**
 * Scientific comparison workspace for recorded mathematical results.
 * Maritime / numerical / OpenEvolve clocks remain independent.
 */
export function AnalysisWorkspace() {
  const [items, setItems] = useState<ExpSummary[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [records, setRecords] = useState<Recorded[]>([]);
  const [comparison, setComparison] = useState<Record<string, unknown> | null>(null);
  const [lineage, setLineage] = useState<Record<string, unknown> | null>(null);
  const [genIndex, setGenIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void fetch("/api/evolution/inventory")
      .then((r) => r.json())
      .then((b) => setItems(b.recorded_experiments || []));
    void fetch("/api/lineage/inventory")
      .then((r) => r.json())
      .then(setLineage);
  }, []);

  const toggle = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev,
    );
  };

  const loadSelected = async () => {
    setError(null);
    try {
      const loaded: Recorded[] = [];
      for (const id of selectedIds) {
        const r = await fetch(`/api/evolution/experiments/${id}`);
        if (!r.ok) throw new Error(`missing ${id}`);
        loaded.push(await r.json());
      }
      setRecords(loaded);
      setGenIndex(0);
      if (selectedIds.length >= 2) {
        const c = await fetch("/api/evolution/compare", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ experiment_ids: selectedIds }),
        });
        setComparison(await c.json());
      } else {
        setComparison(null);
      }
    } catch (e) {
      setError(String(e));
    }
  };

  const primary = records[0];
  const gen = primary?.generation_records?.[genIndex];
  const popVals = (gen?.population || []).map((c) => c.objective).sort((a, b) => a - b);

  const distOption = useMemo(
    () => ({
      backgroundColor: "transparent",
      title: {
        text: gen?.population
          ? `Selected experiment objective distribution @ nit ${gen.native_iteration}`
          : "No population for selected generation (honest empty)",
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      xAxis: { type: "category", data: popVals.map((_, i) => i), show: false },
      yAxis: { type: "value", name: "f" },
      series: [{ type: "bar", data: popVals, itemStyle: { color: "#559DFF" }, barWidth: 4 }],
    }),
    [popVals, gen],
  );

  const effortOption = useMemo(() => {
    const xs = records.map((r) => r.experiment_id?.slice(-8) || "?");
    return {
      backgroundColor: "transparent",
      title: {
        text: "Computational effort (nfev) vs solution quality (f) — not a composite",
        textStyle: { color: "#8b9aab", fontSize: 12 },
      },
      tooltip: {},
      legend: { textStyle: { color: "#8b9aab" } },
      xAxis: { type: "category", data: xs },
      yAxis: [
        { type: "value", name: "nfev" },
        { type: "value", name: "f", splitLine: { show: false } },
      ],
      series: [
        {
          type: "bar",
          name: "nfev",
          data: records.map((r) => r.result?.nfev ?? null),
          itemStyle: { color: "#c58cff" },
        },
        {
          type: "line",
          name: "best f",
          yAxisIndex: 1,
          data: records.map((r) => r.result?.value ?? null),
          itemStyle: { color: "#69BDB0" },
        },
      ],
    };
  }, [records]);

  const structuralPrograms = useMemo(() => {
    const programs = (lineage?.programs as Array<Record<string, unknown>>) || [];
    return programs.slice(0, 12).map((p) => ({
      program_id: p.program_id,
      run: p.run,
      evaluation_status: p.evaluation_status,
      code_length: p.code_length,
      parse_status: (p.structural_preview as Record<string, unknown> | undefined)?.parse_status,
      ast_node_count: (p.structural_preview as Record<string, unknown> | undefined)?.ast_node_count,
    }));
  }, [lineage]);

  return (
    <div className="analysis-workspace-grid">
      <aside className="panel left">
        <h2>Analysis</h2>
        <p className="hint">
          Scientific comparison of recorded mathematical results. World (maritime), Evolution
          (SciPy), and Program lineage (OpenEvolve) clocks stay independent — no fabricated control
          links.
        </p>
        {error && <div className="error-banner">{error}</div>}
        <h3>Recorded numerical experiments</h3>
        <ul className="evo-list">
          {items.map((it) => (
            <li key={it.experiment_id}>
              <label className="check">
                <input
                  type="checkbox"
                  checked={selectedIds.includes(it.experiment_id)}
                  onChange={() => toggle(it.experiment_id)}
                />
                <span className="mono">{it.experiment_id}</span>
              </label>
              <span className="hint mono">
                seed={it.seed} · f={it.value?.toFixed?.(4)} · nfev={it.nfev}
              </span>
            </li>
          ))}
        </ul>
        <button type="button" data-testid="analysis-load" onClick={() => void loadSelected()}>
          Load selection
        </button>
        {primary && (
          <>
            <h3>Generation measurements</h3>
            <input
              type="range"
              min={0}
              max={Math.max(0, (primary.generation_records?.length || 1) - 1)}
              value={genIndex}
              onChange={(e) => setGenIndex(Number(e.target.value))}
            />
            <pre className="mini">
              {JSON.stringify(
                {
                  experiment_id: primary.experiment_id,
                  native_iteration: gen?.native_iteration,
                  nfev: gen?.nfev,
                  best_objective: gen?.best_objective,
                  median_objective: gen?.median_objective,
                  population_dispersion: gen?.population_dispersion,
                  population_availability: gen?.population_availability,
                },
                null,
                2,
              )}
            </pre>
          </>
        )}
      </aside>

      <section className="lineage-main">
        <div className="evo-charts-row">
          <div className="evo-chart-sm">
            <ReactECharts option={distOption} style={{ height: "100%", width: "100%" }} notMerge />
          </div>
          <div className="evo-chart-sm">
            <ReactECharts option={effortOption} style={{ height: "100%", width: "100%" }} notMerge />
          </div>
        </div>
        <h3>Experiment comparison (no composite score)</h3>
        <pre className="inspector-body" data-testid="analysis-comparison">
          {JSON.stringify(
            comparison || { message: "Select ≥2 experiments and load." },
            null,
            2,
          )}
        </pre>
        <h3>Archived program structural properties (inert text)</h3>
        <pre className="mini">{JSON.stringify(structuralPrograms, null, 2)}</pre>
      </section>

      <aside className="panel right">
        <h2>Evidence & limitations</h2>
        <pre className="inspector-body">
          {JSON.stringify(
            {
              clocks: {
                maritime: "independent client-paced simulation",
                numerical_evolution: "independent SciPy generation / nfev clock",
                program_lineage: "independent OpenEvolve iteration_found axis",
              },
              no_entity_control: true,
              selected_experiment: primary
                ? {
                    experiment_id: primary.experiment_id,
                    schema_version: primary.schema_version,
                    legacy_record: primary.legacy_record || false,
                    callback_mode: primary.solver?.callback_mode,
                    scipy_version: primary.solver?.scipy_version,
                    definitions: primary.characteristics?.definitions,
                    limitations: primary.legacy_records_note,
                    population_snapshot_count: primary.population_snapshot_count,
                    candidate_observation_count: primary.candidate_observation_count,
                    termination: primary.termination,
                  }
                : null,
              lineage_provenance: {
                source_execution: lineage?.source_execution,
                unique_program_count: lineage?.unique_program_count,
                observation_count: lineage?.observation_count,
                note: "Successful recorded evaluation ≠ objective improvement; runs stay separated by benchmark identity.",
              },
            },
            null,
            2,
          )}
        </pre>
      </aside>
    </div>
  );
}
