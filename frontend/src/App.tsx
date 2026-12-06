import { useEffect, useState } from "react";
import { FRONTEND_BUILD_ID, FRONTEND_BUILD_TIME } from "./buildMeta";
import { ComputationalEngineering } from "./lab/ComputationalEngineering";
import { ExperimentWorld } from "./lab/ExperimentWorld";
import { ExperimentalEvidence } from "./lab/ExperimentalEvidence";
import type { PerspectiveId, ProtocolId } from "./lab/types";
import { RepresentationWorkbench } from "./lab/RepresentationWorkbench";
import { useRepresentationSession } from "./lab/useRepresentationSession";
import { SensingWorkspace } from "./workspaces/SensingWorkspace";
import { LineageWorkspace } from "./workspaces/LineageWorkspace";
import { HeaderBar } from "./panels/HeaderBar";
import { useWorkbench } from "./store/workbenchStore";

/** @deprecated Prefer PerspectiveId; retained for Playwright migration aliases. */
export type WorkspaceId = "collective" | "world" | "evolution" | "lineage" | "analysis";

export default function App() {
  const [perspective, setPerspective] = useState<PerspectiveId>("world");
  const [protocol, setProtocol] = useState<ProtocolId>("representation");
  const representation = useRepresentationSession();
  const refreshHealth = useWorkbench((s) => s.refreshHealth);
  const refreshGeo = useWorkbench((s) => s.refreshGeo);
  const ensureSession = useWorkbench((s) => s.ensureSession);
  const loadMathHistory = useWorkbench((s) => s.loadMathHistory);
  const pollMs = useWorkbench((s) => s.pollMs);
  const error = useWorkbench((s) => s.error);
  const play = useWorkbench((s) => s.play);

  useEffect(() => {
    void refreshHealth();
    void loadMathHistory();
  }, [refreshHealth, loadMathHistory]);

  useEffect(() => {
    if (protocol !== "geographic" || perspective !== "world") return;
    void ensureSession()
      .then(() => refreshGeo())
      .then(() => play());
  }, [protocol, perspective, ensureSession, refreshGeo, play]);

  useEffect(() => {
    if (protocol !== "geographic" || perspective !== "world") return;
    const id = window.setInterval(() => {
      void refreshGeo();
    }, pollMs);
    return () => window.clearInterval(id);
  }, [protocol, perspective, refreshGeo, pollMs]);

  const shellClass =
    protocol === "geographic" && perspective === "world"
      ? "workbench"
      : "workbench workbench-alt" + (protocol === "lineage" ? " structural-shell" : "");

  return (
    <div className={shellClass} data-testid="lab-shell">
      <HeaderBar
        perspective={perspective}
        onPerspective={setPerspective}
        protocol={protocol}
        onProtocol={setProtocol}
      />
      <div className="build-stamp mono" data-testid="frontend-build">
        frontend build {FRONTEND_BUILD_ID} · {FRONTEND_BUILD_TIME} · integrated evidence workbench
      </div>
      {error && protocol === "geographic" && perspective === "world" && <div className="error-banner">{error}</div>}
      {protocol==="representation"?<RepresentationWorkbench perspective={perspective} session={representation}/>:
       protocol==="sensing"?<div className="unified-sensing-shell"><SensingWorkspace/></div>:
       protocol==="lineage"?<LineageWorkspace/>:
       perspective==="world"?<ExperimentWorld protocol={protocol} experiment={null}/>:
       perspective==="engineering"?<ComputationalEngineering protocol={protocol} experiment={null} busy={false} onRun={()=>{}} inventory={[]} onLoad={()=>{}}/>:
       <ExperimentalEvidence protocol={protocol} experiment={null} graph={null}/>}

    </div>
  );
}
