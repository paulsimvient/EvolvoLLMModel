import { FRONTEND_BUILD_ID } from "../buildMeta";
import type { WorkspaceId } from "../App";
import { useWorkbench } from "../store/workbenchStore";

const WORKSPACES: { id: WorkspaceId; label: string; question: string }[] = [
  {id:"collective", label:"Agents", question:"How does shared evidence change collective estimates?"},
  {
    id: "world",
    label: "World",
    question: "How does a documented synthetic current transport passive particles?",
  },
  {
    id: "evolution",
    label: "Evolution",
    question: "How does the observed numerical candidate population change during search?",
  },
  {
    id: "lineage",
    label: "Program lineage",
    question: "What recorded structural and evaluation changes occurred across program artifacts?",
  },
  {
    id: "analysis",
    label: "Analysis",
    question: "What conclusions are supported by recorded, comparable mathematical experiments?",
  },
];

export function HeaderBar({
  workspace,
  onWorkspace,
}: {
  workspace: WorkspaceId;
  onWorkspace: (w: WorkspaceId) => void;
}) {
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
  const depsOk = pkgs.numpy?.ok && pkgs.pyproj?.ok;
  const active = WORKSPACES.find((w) => w.id === workspace);

  return (
    <header className="header">
      <div className="header-brand">
        <div className="brand-title">EvoStrategy Studio</div>
        <div className="brand-sub">
          Scientific simulation workbench · frontend {FRONTEND_BUILD_ID}
        </div>
      </div>
      <nav className="workspace-nav" aria-label="Workspaces" data-testid="workspace-nav">
        {WORKSPACES.map((w) => (
          <button
            key={w.id}
            type="button"
            className={workspace === w.id ? "tab active" : "tab"}
            onClick={() => onWorkspace(w.id)}
            data-testid={`nav-${w.id}`}
          >
            {w.label}
          </button>
        ))}
      </nav>
      <div className="experiment-header" data-testid="experiment-header">
        <div className="experiment-question">
          <span className="narrative-label">Active research question</span>
          <strong>{active?.question}</strong>
        </div>
        <div className="header-meta">
          {workspace === "world" && (
            <>
              <span className="chip mono">{geo?.experiment_id || "no experiment"}</span>
              <span className={`chip ${mode === "live" ? "live" : "playback"}`}>
                {mode === "live" ? "LIVE" : "RECORDED"}
              </span>
              <span className="chip mono">
                t={( ((geo?.sim_time_s ?? 0) / 3600).toFixed(2) )} h · step {geo?.step_index ?? 0}/
                {geo?.max_steps ?? "—"}
              </span>
            </>
          )}
          {workspace !== "world" && (
            <span className="chip">Independent experimental clock</span>
          )}
          <span className="chip warn">Limitations apply</span>
          <span className={`chip ${depsOk ? "ok" : "warn"}`}>
            deps {depsOk ? "ready" : "check"}
          </span>
        </div>
      </div>
      {workspace === "world" && (
        <div className="header-controls">
          <button type="button" onClick={() => void play()} disabled={playing}>
            Run
          </button>
          <button
            type="button"
            className="secondary"
            onClick={() => void pause()}
            disabled={!playing}
          >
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
        </div>
      )}
    </header>
  );
}
