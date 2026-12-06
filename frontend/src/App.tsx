import { useEffect, useState } from "react";
import { MapWorkbench } from "./map/MapWorkbench";
import { HeaderBar } from "./panels/HeaderBar";
import { Inspector } from "./panels/Inspector";
import { LeftConfig } from "./panels/LeftConfig";
import { Timeline } from "./panels/Timeline";
import { useWorkbench } from "./store/workbenchStore";
import { EvolutionWorkspace } from "./workspaces/EvolutionWorkspace";
import { LineageWorkspace } from "./workspaces/LineageWorkspace";
import { AnalysisWorkspace } from "./workspaces/AnalysisWorkspace";

export type WorkspaceId = "world" | "evolution" | "lineage" | "analysis";

export default function App() {
  const [workspace, setWorkspace] = useState<WorkspaceId>("world");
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
    <div className={workspace === "world" ? "workbench" : "workbench workbench-alt"}>
      <HeaderBar workspace={workspace} onWorkspace={setWorkspace} />
      {error && workspace === "world" && <div className="error-banner">{error}</div>}
      {workspace === "world" && (
        <>
          <div className="main-grid">
            <LeftConfig />
            <MapWorkbench />
            <Inspector />
          </div>
          <Timeline />
        </>
      )}
      {workspace === "evolution" && <EvolutionWorkspace />}
      {workspace === "lineage" && <LineageWorkspace />}
      {workspace === "analysis" && <AnalysisWorkspace />}
    </div>
  );
}
