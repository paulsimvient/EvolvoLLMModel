import { FRONTEND_BUILD_ID } from "../buildMeta";
import {definition,PERSPECTIVES,type WorkbenchLocation,type NavigationAction} from "../lab/protocolCatalog";
import { useWorkbench } from "../store/workbenchStore";

export function HeaderBar({location,onNavigate}:{location:WorkbenchLocation;onNavigate:(action:NavigationAction)=>void}) {
  const {protocol,perspective,archive}=location;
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
  const active=definition(protocol);
  return (
    <header className="header">
      <div className="header-brand">
        <div className="brand-title">EvoStrategy Studio</div>
        <div className="brand-sub">
          Computational learning laboratory · frontend {FRONTEND_BUILD_ID}
        </div>
      </div>
      <nav className="workspace-nav" aria-label="Perspectives" data-testid="perspective-nav">
        {PERSPECTIVES.map((p) => (
          <button
            key={p.id}
            type="button"
            className={!archive&&perspective===p.id?"tab active":"tab"} aria-pressed={!archive&&perspective===p.id}
            disabled={active.perspectives[p.id]==="unavailable"}
            title={active.perspectives[p.id]==="unavailable"?"Inspector is embedded in the environmental World":active.perspectives[p.id]==="separate_archive"?"Independent recorded archive; not the live selection":undefined}
            onClick={()=>onNavigate({type:"perspective",id:p.id})}
            data-testid={p.testId}
          >
            {p.label}
          </button>
        ))}
      </nav>
      <div className="experiment-header" data-testid="experiment-header">
        <div className="experiment-question">
          <span className="narrative-label">Active research question</span>
          <strong>{archive?"Compare independently recorded experimental evidence.":active.question}</strong>
        </div>
        <div className="header-meta">
          {protocol === "geographic" && perspective === "world" && (
            <>
              <span className="chip mono">{geo?.experiment_id || "no experiment"}</span>
              <span className={`chip ${mode}`}>{mode}</span>
              <span className={`chip ${depsOk ? "ok" : "warn"}`}>
                deps {depsOk ? "ok" : "check"}
              </span>
              <button type="button" className="secondary" onClick={() => void play()} disabled={playing}>
                Play
              </button>
              <button type="button" className="secondary" onClick={() => void pause()}>
                Pause
              </button>
              <button type="button" className="secondary" onClick={() => void step()}>
                Step
              </button>
              <button type="button" className="secondary" onClick={() => void resetGeo()}>
                Apply & reset
              </button>
              <label className="chip">
                speed
                <select
                  value={playbackSpeed}
                  onChange={(e) => setPlaybackSpeed(Number(e.target.value))}
                >
                  {[0.5, 1, 2, 4].map((s) => (
                    <option key={s} value={s}>
                      {s}×
                    </option>
                  ))}
                </select>
              </label>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
