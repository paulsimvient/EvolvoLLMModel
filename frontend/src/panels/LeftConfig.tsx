import { useWorkbench } from "../store/workbenchStore";

export function LeftConfig() {
  const seed = useWorkbench((s) => s.seed);
  const population = useWorkbench((s) => s.population);
  const maxSteps = useWorkbench((s) => s.maxSteps);
  const layers = useWorkbench((s) => s.layers);
  const geo = useWorkbench((s) => s.geo);
  const mathHistory = useWorkbench((s) => s.mathHistory);
  const mathJob = useWorkbench((s) => s.mathJob);
  const setSeed = useWorkbench((s) => s.setSeed);
  const setPopulation = useWorkbench((s) => s.setPopulation);
  const setMaxSteps = useWorkbench((s) => s.setMaxSteps);
  const setLayer = useWorkbench((s) => s.setLayer);
  const resetGeo = useWorkbench((s) => s.resetGeo);
  const loadMathHistory = useWorkbench((s) => s.loadMathHistory);
  const startMath = useWorkbench((s) => s.startMath);
  const runScipy = useWorkbench((s) => s.runScipy);
  const runOpenSpiel = useWorkbench((s) => s.runOpenSpiel);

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
          {k}
        </label>
      ))}

      <h3>Geographic status</h3>
      <pre className="mini">
        {JSON.stringify(
          {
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
      <pre className="mini">
        {JSON.stringify(
          {
            archives: mathHistory.map((m) => ({ id: m.id, metrics: m.metrics })),
            job: mathJob,
          },
          null,
          2,
        )}
      </pre>
    </aside>
  );
}
