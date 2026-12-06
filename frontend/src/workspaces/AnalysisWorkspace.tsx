import ReactECharts from "echarts-for-react";
import { CampaignWorkspace } from "./CampaignWorkspace";
import { ValidationWorkspace } from "./ValidationWorkspace";
import { SensingWorkspace } from "./SensingWorkspace";
import { useEffect, useMemo, useState } from "react";
import { ExperimentNarrative, SciRow, SciSection } from "../components/SciSection";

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
  verification?: Record<string, unknown>;
  load_time_numerical_check?: { status?: string; note?: string; recorded_verification_status?: string };
  evidence_schema?: string;
  content_sha256?: string;
  solver?: { callback_mode?: string; scipy_version?: string };
};

/**
 * Scientific comparison workspace for recorded mathematical results.
 * Maritime / numerical / OpenEvolve clocks remain independent.
 */
export function AnalysisWorkspace() {
  type AnalysisSurface = "comparison" | "campaigns" | "validation" | "sensing";
  const [surface, setSurface] = useState<AnalysisSurface>("comparison");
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
    <div className="workspace-stack">
      <ExperimentNarrative
        question="What conclusions are supported by recorded, comparable mathematical experiments?"
        computing="Independent objective recomputation and integrity checks on sealed numerical artifacts when present (Increment 6)."
        observe="Experiment selection, objective distributions, computational effort, verification status, and structural program properties."
        supports="Only conclusions backed by recorded evidence for the selected experiments — no composite cross-track scores."
        unknown="Interrupted campaigns are not auto-resumed; maritime–math causal links (none); unavailable features stay explicit."
      />
      <nav className="analysis-surface-nav" aria-label="Analysis surfaces" data-testid="analysis-surface-nav">
        <button type="button" className={surface==="comparison"?"active":"secondary"} data-testid="analysis-comparison-tab" onClick={()=>setSurface("comparison")}>Numerical comparison</button>
        <button type="button" className={surface==="campaigns"?"active":"secondary"} data-testid="analysis-campaigns" onClick={()=>setSurface("campaigns")}>Scientific campaigns</button>
        <button type="button" className={surface==="validation"?"active":"secondary"} data-testid="analysis-validation" onClick={()=>setSurface("validation")}>Collective validation evidence</button>
        <button type="button" className={surface==="sensing"?"active":"secondary"} data-testid="analysis-sensing" onClick={()=>setSurface("sensing")}>Instrument benchmark</button>
      </nav>
      {surface==="sensing" && <div className="campaign-host"><SensingWorkspace /></div>}
      {surface==="campaigns" && <div className="campaign-host" data-testid="analysis-campaigns-panel"><CampaignWorkspace /></div>}
      {surface==="validation" && <div className="campaign-host" data-testid="analysis-validation-panel"><ValidationWorkspace /></div>}
      {surface==="comparison" && (
    <div className="analysis-workspace-grid">
      <aside className="panel left">
        <h2>Numerical experiment comparison</h2>
        <p className="hint">
          Scientific comparison of recorded mathematical results. World, Evolution, and Program
          lineage clocks stay independent — no fabricated control links.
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
        <SciSection title="Independent clocks">
          <SciRow label="World" value="Client-paced maritime simulation" />
          <SciRow label="Evolution" value="SciPy generation / nfev clock" />
          <SciRow label="Program lineage" value="OpenEvolve iteration_found axis" />
          <SciRow label="Entity control by programs" value="None" />
        </SciSection>
        {primary ? (
          <SciSection title="Selected numerical evidence">
            <SciRow label="Experiment" value={primary.experiment_id} mono />
            <SciRow label="Schema" value={String(primary.schema_version ?? "—")} mono />
            <SciRow label="Evidence schema" value={String(primary.evidence_schema ?? "unavailable")} mono />
            <SciRow label="Content hash" value={String(primary.content_sha256 ?? "unavailable")} mono />
            <SciRow
              label="Recorded verification"
              value={
                primary.verification
                  ? String(
                      (primary.verification as { status?: string }).status ??
                        "recorded verification object present",
                    )
                  : "unavailable — feature explicit when missing"
              }
            />
            <SciRow
              label="Load-time numerical check"
              value={
                primary.load_time_numerical_check
                  ? `${primary.load_time_numerical_check.status ?? "—"} (independent of content hash)`
                  : "unavailable"
              }
            />
            <SciRow label="Snapshots" value={String(primary.population_snapshot_count ?? "—")} />
            <SciRow label="Termination" value={String(primary.termination?.reason ?? "—")} />
            <SciRow label="Limitations" value={String(primary.legacy_records_note ?? "See model assumptions")} />
          </SciSection>
        ) : (
          <p className="hint">Load one or more recorded experiments to inspect evidence.</p>
        )}
        <SciSection title="Program archive summary">
          <SciRow label="Execution" value={String(lineage?.source_execution ?? "HOLD")} />
          <SciRow label="Unique programs" value={String(lineage?.unique_program_count ?? "—")} />
          <SciRow
            label="Note"
            value="Successful recorded evaluation ≠ objective improvement; do not rank across benchmarks."
          />
        </SciSection>
      </aside>
    </div>
      )}
    </div>
  );
}
