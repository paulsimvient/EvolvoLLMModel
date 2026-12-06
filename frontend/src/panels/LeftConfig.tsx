import { SciRow, SciSection } from "../components/SciSection";
import { useWorkbench } from "../store/workbenchStore";

const LAYER_LABELS: Record<string, string> = {
  particles: "Passive tracers",
  trails: "Trajectories",
  field: "Synthetic current field",
  boundary: "Experimental domain boundary",
  landmask: "Schematic land (presentation only)",
  observations: "Measurement locations",
  predictionsBlue: "Blue predictions",
  predictionsRed: "Red predictions",
  residuals: "Prediction residuals",
};

function fmt(n: unknown, d = 4): string {
  return typeof n === "number" && Number.isFinite(n) ? n.toFixed(d) : "—";
}

export function LeftConfig() {
  const seed = useWorkbench((s) => s.seed);
  const population = useWorkbench((s) => s.population);
  const maxSteps = useWorkbench((s) => s.maxSteps);
  const layers = useWorkbench((s) => s.layers);
  const geo = useWorkbench((s) => s.geo);
  const sessionId = useWorkbench((s) => s.sessionId);
  const competition = useWorkbench((s) => s.competition);
  const trailsMode = useWorkbench((s) => s.trailsMode);
  const showDiagnostics = useWorkbench((s) => s.showDiagnostics);
  const setSeed = useWorkbench((s) => s.setSeed);
  const setPopulation = useWorkbench((s) => s.setPopulation);
  const setMaxSteps = useWorkbench((s) => s.setMaxSteps);
  const setLayer = useWorkbench((s) => s.setLayer);
  const setTrailsMode = useWorkbench((s) => s.setTrailsMode);
  const setShowDiagnostics = useWorkbench((s) => s.setShowDiagnostics);
  const resetGeo = useWorkbench((s) => s.resetGeo);
  const runCompetition = useWorkbench((s) => s.runCompetition);

  return (
    <aside className="panel left" data-testid="world-config">
      <h2>World experiment</h2>
      <p className="hint">
        Passive tracers in a documented synthetic estuary current. Not combat. Not controlled by
        evolved programs.
      </p>

      <label className="field">
        Scenario
        <select value="kuroshima" disabled>
          <option value="kuroshima">Fictional Kuroshima Channel laboratory</option>
        </select>
      </label>

      <label className="field">
        Random seed
        <input type="number" value={seed} onChange={(e) => setSeed(Number(e.target.value))} />
      </label>
      <label className="field">
        Tracer population
        <input
          type="number"
          min={1}
          max={500}
          value={population}
          onChange={(e) => setPopulation(Number(e.target.value))}
        />
      </label>
      <label className="field">
        Duration (steps)
        <input
          type="number"
          min={10}
          max={5000}
          value={maxSteps}
          onChange={(e) => setMaxSteps(Number(e.target.value))}
        />
      </label>
      <button type="button" onClick={() => void resetGeo()}>
        Apply &amp; reset experiment
      </button>

      <h3>Map layers</h3>
      {(Object.keys(layers) as (keyof typeof layers)[]).map((k) => (
        <label key={k} className="check" data-testid={`layer-${k}`}>
          <input
            type="checkbox"
            checked={layers[k]}
            onChange={(e) => setLayer(k, e.target.checked)}
          />
          {LAYER_LABELS[k] ?? k}
        </label>
      ))}
      <label className="field">
        Trajectory display
        <select
          value={trailsMode}
          onChange={(e) => setTrailsMode(e.target.value as "selected" | "all")}
          data-testid="trails-mode"
        >
          <option value="selected">Selected tracer only</option>
          <option value="all">All tracers (dense)</option>
        </select>
      </label>

      <h3>Environmental prediction comparison</h3>
      <p className="hint">
        Blue persistence vs Red harmonic models forecast synthetic currents. Rank-deficient fits
        stay marked incomplete — not ordinary winners.
      </p>
      <button type="button" onClick={() => void runCompetition()}>
        Run Blue / Red comparison
      </button>
      {competition ? (
        <SciSection title="Latest comparison">
          <SciRow label="Status" value={String(competition.comparison_status ?? "recorded")} />
          <SciRow
            label="Note"
            value={String(competition.comparison_note ?? competition.ranking_note ?? "—")}
          />
          {(competition.teams || []).map((t) => (
            <SciRow
              key={t.team}
              label={`${t.team} · ${t.model_id}`}
              value={`MAE ${fmt(t.mae)} · interpretable=${t.scientifically_interpretable ? "yes" : "no"}`}
              mono
            />
          ))}
        </SciSection>
      ) : (
        <p className="hint">No comparison yet — enable prediction layers after running.</p>
      )}

      <SciSection title="Live experiment status">
        <SciRow
          label="Session"
          value={<span data-testid="session-id">{sessionId ?? "—"}</span>}
          mono
        />
        <SciRow label="Mode" value={String(geo?.mode ?? "—")} />
        <SciRow label="Playing" value={geo?.playing ? "Yes" : "No"} />
        <SciRow label="Model" value={String(geo?.model_id ?? "—")} mono />
        <SciRow label="Environmental data" value={String(geo?.environmental_data ?? "SYNTHETIC")} />
        <SciRow label="Coupled to OpenEvolve" value="No" />
      </SciSection>

      <label className="check">
        <input
          type="checkbox"
          checked={showDiagnostics}
          onChange={(e) => setShowDiagnostics(e.target.checked)}
          data-testid="diagnostics-toggle"
        />
        Show advanced diagnostics (JSON)
      </label>
      <p className="hint">
        Mathematical Evolution, Program lineage, and Analysis live in their own workspaces with
        independent clocks.
      </p>
    </aside>
  );
}
