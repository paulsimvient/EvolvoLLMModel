import { useWorkbench } from "../store/workbenchStore";

const LAYER_LABELS: Record<string, string> = {
  particles: "particles",
  trails: "tracer trajectories",
  field: "authoritative field",
  boundary: "boundary",
  landmask: "landmask",
  observations: "measurement locations",
  predictionsBlue: "Blue predictions",
  predictionsRed: "Red predictions",
  residuals: "prediction residuals",
};

export function LeftConfig() {
  const seed = useWorkbench((s) => s.seed);
  const population = useWorkbench((s) => s.population);
  const maxSteps = useWorkbench((s) => s.maxSteps);
  const layers = useWorkbench((s) => s.layers);
  const geo = useWorkbench((s) => s.geo);
  const sessionId = useWorkbench((s) => s.sessionId);
  const competition = useWorkbench((s) => s.competition);
  const mathHistory = useWorkbench((s) => s.mathHistory);
  const mathJob = useWorkbench((s) => s.mathJob);
  const evolutionInventory = useWorkbench((s) => s.evolutionInventory);
  const lineageInventory = useWorkbench((s) => s.lineageInventory);
  const setSeed = useWorkbench((s) => s.setSeed);
  const setPopulation = useWorkbench((s) => s.setPopulation);
  const setMaxSteps = useWorkbench((s) => s.setMaxSteps);
  const setLayer = useWorkbench((s) => s.setLayer);
  const resetGeo = useWorkbench((s) => s.resetGeo);
  const runCompetition = useWorkbench((s) => s.runCompetition);
  const loadMathHistory = useWorkbench((s) => s.loadMathHistory);
  const startMath = useWorkbench((s) => s.startMath);
  const runScipy = useWorkbench((s) => s.runScipy);
  const runOpenSpiel = useWorkbench((s) => s.runOpenSpiel);
  const loadEvolutionInventory = useWorkbench((s) => s.loadEvolutionInventory);
  const loadLineageInventory = useWorkbench((s) => s.loadLineageInventory);

  return (
    <aside className="panel left">
      <h2>Environment</h2>
      <p className="hint">
        Passive tracer dispersion in the fictional Kuroshima Channel. Synthetic flow only.
        Independent from OpenEvolve. Not combat simulation.
      </p>

      <label className="field">
        Simulation
        <select value="kuroshima" disabled>
          <option value="kuroshima">Fictional Kuroshima Channel lab</option>
        </select>
      </label>

      <label className="field">
        Seed
        <input
          type="number"
          value={seed}
          onChange={(e) => setSeed(Number(e.target.value))}
        />
      </label>
      <label className="field">
        Population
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
        Apply &amp; reset
      </button>

      <h3>Map layers</h3>
      {(Object.keys(layers) as (keyof typeof layers)[]).map((k) => (
        <label key={k} className="check">
          <input
            type="checkbox"
            checked={layers[k]}
            onChange={(e) => setLayer(k, e.target.checked)}
          />
          {LAYER_LABELS[k] ?? k}
        </label>
      ))}

      <h3>Scientific competition</h3>
      <p className="hint">
        Blue persistence vs Red harmonic — scored by MAE / RMSE / bias / time against synthetic
        reference. Not combat.
      </p>
      <button type="button" onClick={() => void runCompetition()}>
        Run Blue / Red comparison
      </button>
      <pre className="mini">
        {JSON.stringify(
          competition
            ? {
                comparison_status: competition.comparison_status,
                comparison_note: competition.comparison_note,
                ranking: competition.ranking,
                competition_id: competition.competition_id,
                observation_frame_index: competition.observation_frame_index,
                ranking_note: competition.ranking_note,
                teams: competition.teams.map((t) => ({
                  team: t.team,
                  model_id: t.model_id,
                  mae: t.mae,
                  rmse: t.rmse,
                  bias_u: t.bias_u,
                  bias_v: t.bias_v,
                  wall_time_s: t.wall_time_s,
                  complete: t.complete,
                  scientifically_interpretable: t.scientifically_interpretable,
                  fit: t.fit,
                })),
                t_obs_s: competition.t_obs_s,
                t_forecast_s: competition.t_forecast_s,
                units: "m/s",
              }
            : { status: "no competition run yet — values not invented" },
          null,
          2,
        )}
      </pre>

      <h3>Geographic status</h3>
      <pre className="mini">
        {JSON.stringify(
          {
            session_id: sessionId,
            model: geo?.model_id,
            mode: geo?.mode,
            playing: geo?.playing,
            frames: geo?.frame_count,
            env: geo?.environmental_data,
            coupled_to_openevolve: geo?.coupled_to_openevolve,
          },
          null,
          2,
        )}
      </pre>

      <h3>Mathematical experiments</h3>
      <p className="hint">Separate clock — OpenEvolve / SciPy / OpenSpiel. Not linked to particles.</p>
      <div className="btn-row">
        <button type="button" className="secondary" onClick={() => void loadMathHistory()}>
          Load archives
        </button>
        <button type="button" className="secondary" onClick={() => void startMath()}>
          Run OpenEvolve
        </button>
        <button type="button" className="secondary" onClick={() => void runScipy()}>
          SciPy
        </button>
        <button type="button" className="secondary" onClick={() => void runOpenSpiel()}>
          OpenSpiel
        </button>
      </div>
      <div className="btn-row">
        <button type="button" className="secondary" onClick={() => void loadEvolutionInventory()}>
          Inc3 evolution inventory
        </button>
        <button type="button" className="secondary" onClick={() => void loadLineageInventory()}>
          Inc4 lineage inventory
        </button>
      </div>
      <pre className="mini">
        {JSON.stringify(
          {
            archives: mathHistory.map((m) => ({ id: m.id, metrics: m.metrics })),
            job: mathJob,
            evolution_inventory: evolutionInventory,
            lineage_inventory: lineageInventory,
          },
          null,
          2,
        )}
      </pre>
    </aside>
  );
}
