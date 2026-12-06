import { FRONTEND_BUILD_ID } from "../buildMeta";
import type { PerspectiveId, ProtocolId } from "../lab/types";
import { useWorkbench } from "../store/workbenchStore";

const PERSPECTIVES: { id: PerspectiveId; label: string; testId: string }[] = [
  { id: "world", label: "Experiment World", testId: "perspective-world" },
  { id: "engineering", label: "Computational Engineering", testId: "perspective-engineering" },
  { id: "evidence", label: "Experimental Evidence", testId: "perspective-evidence" },
];

const PROTOCOLS: { id: ProtocolId; label: string; question: string; testId: string }[] = [
  {
    id: "representation",
    label: "Representation",
    question: "How does changing computational structure change error under matched parameter counts?",
    testId: "nav-representation",
  },
  {
    id: "lineage",
    label: "Program lineage",
    question: "What recorded structural and evaluation changes occurred across program artifacts?",
    testId: "nav-lineage",
  },
  {
    id: "geographic",
    label: "World",
    question: "How does a documented synthetic current transport passive particles?",
    testId: "nav-world",
  },
  {
    id: "evolution",
    label: "Evolution",
    question: "How does the observed numerical candidate population change during search?",
    testId: "nav-evolution",
  },
  {
    id: "collective",
    label: "Agents",
    question: "How does shared evidence change collective estimates?",
    testId: "nav-collective",
  },
  {
    id: "sensing",
    label: "Sensing",
    question: "How does correlated measurement noise change the accuracy of an arithmetic mean?",
    testId: "nav-sensing",
  },
];

function defaultPerspective(protocol: ProtocolId): PerspectiveId {
  if (protocol === "geographic" || protocol === "representation") return "world";
  return "engineering";
}

export function HeaderBar({
  perspective,
  onPerspective,
  protocol,
  onProtocol,
}: {
  perspective: PerspectiveId;
  onPerspective: (p: PerspectiveId) => void;
  protocol: ProtocolId;
  onProtocol: (p: ProtocolId) => void;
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
  const active = PROTOCOLS.find((p) => p.id === protocol);

  const selectProtocol = (id: ProtocolId) => {
    onProtocol(id);
    onPerspective(defaultPerspective(id));
  };

  // Legacy analysis entry → evidence perspective on SciPy / campaign surfaces.
  const openAnalysis = () => {
    onProtocol("evolution");
    onPerspective("evidence");
  };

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
            className={perspective === p.id ? "tab active" : "tab"}
            disabled={(protocol==="geographic"&&p.id!=="world")||((protocol==="collective"||protocol==="evolution")&&p.id==="world")}
            title={(protocol==="geographic"&&p.id!=="world")?"Geographic observation and evidence inspector is in World":((protocol==="collective"||protocol==="evolution")&&p.id==="world")?"Use the existing experiment workbench":undefined}
            onClick={() => onPerspective(p.id)}
            data-testid={p.testId}
          >
            {p.label}
          </button>
        ))}
      </nav>
      <div className="experiment-header" data-testid="experiment-header">
        <div className="experiment-question">
          <span className="narrative-label">Active research question</span>
          <strong>{active?.question}</strong>
        </div>
        <label className="protocol-picker">
          <span className="narrative-label">Protocol</span>
          <select
            data-testid="protocol-select"
            value={protocol}
            onChange={(e) => selectProtocol(e.target.value as ProtocolId)}
          >
            {PROTOCOLS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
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
      <nav className="workspace-nav protocol-nav" aria-label="Protocols" data-testid="protocol-nav">
        {PROTOCOLS.map((p) => (
          <button
            key={p.id}
            type="button"
            className={protocol === p.id ? "tab active" : "tab"}
            onClick={() => selectProtocol(p.id)}
            data-testid={p.testId}
          >
            {p.label}
          </button>
        ))}
        <button
          type="button"
          className={protocol === "evolution" && perspective === "evidence" ? "tab active" : "tab"}
          onClick={openAnalysis}
          data-testid="nav-analysis"
        >
          Analysis
        </button>
      </nav>
    </header>
  );
}
