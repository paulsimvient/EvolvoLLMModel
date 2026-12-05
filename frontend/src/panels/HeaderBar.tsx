import { useWorkbench } from "../store/workbenchStore";

export function HeaderBar() {
  const geo = useWorkbench((s) => s.geo);
  const health = useWorkbench((s) => s.health);
  const playbackSpeed = useWorkbench((s) => s.playbackSpeed);
  const setPlaybackSpeed = useWorkbench((s) => s.setPlaybackSpeed);
  const play = useWorkbench((s) => s.play);
  const pause = useWorkbench((s) => s.pause);
  const step = useWorkbench((s) => s.step);
  const resetGeo = useWorkbench((s) => s.resetGeo);

  const mode = geo?.mode ?? "live";
  const playing = !!geo?.playing;
  const pkgs = health?.packages || {};
  const depsOk =
    pkgs.openevolve?.ok && pkgs.pyproj?.ok && pkgs.numpy?.ok && health?.ollama?.ok;

  return (
    <header className="header">
      <div className="header-brand">
        <div className="brand-title">EvoStrategy Studio</div>
        <div className="brand-sub">v0.6 · High-Fidelity Evolutionary Simulation Research Workbench</div>
      </div>
      <div className="header-meta">
        <span className="chip">{geo?.workspace || "EvoStrategy Studio"}</span>
        <span className="chip mono">{geo?.experiment_id || "—"}</span>
        <span className={`chip ${mode === "live" ? "live" : "playback"}`}>
          {mode === "live" ? "LIVE computation" : "RECORDED playback"}
        </span>
        <span className="chip mono">
          t = {((geo?.sim_time_s ?? 0) / 3600).toFixed(2)} h · step {geo?.step_index ?? 0}/
          {geo?.max_steps ?? "—"}
        </span>
      </div>
      <div className="header-controls">
        <button type="button" onClick={() => void play()} disabled={playing}>
          Run
        </button>
        <button type="button" className="secondary" onClick={() => void pause()} disabled={!playing}>
          Pause
        </button>
        <button type="button" className="secondary" onClick={() => void step()}>
          Step
        </button>
        <button type="button" className="secondary" onClick={() => void resetGeo()}>
          Reset
        </button>
        <label className="speed">
          Speed
          <input
            type="range"
            min={0.25}
            max={4}
            step={0.25}
            value={playbackSpeed}
            onChange={(e) => setPlaybackSpeed(Number(e.target.value))}
          />
          <span className="mono">{playbackSpeed.toFixed(2)}×</span>
        </label>
        <span className={`chip ${depsOk ? "ok" : "warn"}`}>
          deps {depsOk ? "ready" : "check"}
        </span>
      </div>
    </header>
  );
}
