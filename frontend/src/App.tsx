import { useEffect, useState } from "react";
import { FRONTEND_BUILD_ID, FRONTEND_BUILD_TIME } from "./buildMeta";
import { ExperimentNarrative } from "./components/SciSection";
import { MapWorkbench } from "./map/MapWorkbench";
import { HeaderBar } from "./panels/HeaderBar";
import { Inspector } from "./panels/Inspector";
import { LeftConfig } from "./panels/LeftConfig";
import { Timeline } from "./panels/Timeline";
import { useWorkbench } from "./store/workbenchStore";
import { EvolutionWorkspace } from "./workspaces/EvolutionWorkspace";
import { LineageWorkspace } from "./workspaces/LineageWorkspace";
import { AnalysisWorkspace } from "./workspaces/AnalysisWorkspace";
import { CollectiveWorkspace } from "./workspaces/CollectiveWorkspace";

export type WorkspaceId = "collective" | "world" | "evolution" | "lineage" | "analysis";

export default function App() {
  const [workspace, setWorkspace] = useState<WorkspaceId>("lineage");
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
    if (workspace !== "world") return;
    void ensureSession()
      .then(() => refreshGeo())
      .then(() => play());
  }, [workspace, ensureSession, refreshGeo, play]);

  useEffect(() => {
    if (workspace !== "world") return;
    const id = window.setInterval(() => {
      void refreshGeo();
    }, pollMs);
    return () => window.clearInterval(id);
  }, [workspace, refreshGeo, pollMs]);

  return (
    <div className={workspace === "world" ? "workbench" : "workbench workbench-alt"+(workspace==="lineage"?" structural-shell":"")}>
      <HeaderBar workspace={workspace} onWorkspace={setWorkspace} />
      <div className="build-stamp mono" data-testid="frontend-build">
        frontend build {FRONTEND_BUILD_ID} · {FRONTEND_BUILD_TIME}
      </div>
      {error && workspace === "world" && <div className="error-banner">{error}</div>}
      {workspace === "world" && (
        <>
          <ExperimentNarrative
            question="How does a documented synthetic environmental current transport passive particles?"
            computing="Euler–Maruyama advection–diffusion of immutable particle observations in a synthetic tidal + residual field."
            observe="Live tracer positions, selected trajectories, synthetic current field, and optional Blue/Red prediction layers."
            supports="Recorded positions, observed field samples, and documented model assumptions for this fictional laboratory."
            unknown="Real-world estuary transport; effects of presentation-only islands; any link to evolved program control (none)."
          />
          <div className="main-grid">
            <LeftConfig />
            <MapWorkbench />
            <Inspector />
          </div>
          <Timeline />
        </>
      )}
      <div style={{display:workspace === "collective"?"contents":"none"}}><CollectiveWorkspace /></div>
      {workspace === "evolution" && <EvolutionWorkspace />}
      {workspace === "lineage" && <LineageWorkspace />}
      {workspace === "analysis" && <AnalysisWorkspace />}
    </div>
  );
}
