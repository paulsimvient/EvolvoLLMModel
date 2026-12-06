import { useEffect, useReducer } from "react";
import { FRONTEND_BUILD_ID, FRONTEND_BUILD_TIME } from "./buildMeta";
import { ComputationalEngineering } from "./lab/ComputationalEngineering";
import { ExperimentWorld } from "./lab/ExperimentWorld";
import { ExperimentalEvidence } from "./lab/ExperimentalEvidence";
import {navigate,INITIAL_LOCATION} from "./lab/protocolCatalog";
import {ExperimentExplorer,IntegratedSurface,WorkbenchContext} from "./lab/WorkbenchShell";
import {ValidationWorkspace} from "./workspaces/ValidationWorkspace";
import {AnalysisWorkspace} from "./workspaces/AnalysisWorkspace";
import { DiscoveryWorkbench } from "./lab/DiscoveryWorkbench";
import { RepresentationWorkbench } from "./lab/RepresentationWorkbench";
import { useRepresentationSession } from "./lab/useRepresentationSession";
import { SensingWorkspace } from "./workspaces/SensingWorkspace";
import { LineageWorkspace } from "./workspaces/LineageWorkspace";
import { HeaderBar } from "./panels/HeaderBar";
import { useWorkbench } from "./store/workbenchStore";

/** @deprecated Prefer PerspectiveId; retained for Playwright migration aliases. */
export type WorkspaceId = "collective" | "world" | "evolution" | "lineage" | "analysis";

export default function App() {
  const [location,dispatch]=useReducer(navigate,INITIAL_LOCATION);
  const {protocol,perspective,archive}=location;
  const representation = useRepresentationSession();
  const refreshHealth = useWorkbench((s) => s.refreshHealth);
  const refreshGeo = useWorkbench((s) => s.refreshGeo);
  const ensureSession = useWorkbench((s) => s.ensureSession);
  const pollMs = useWorkbench((s) => s.pollMs);
  const error = useWorkbench((s) => s.error);
  const play = useWorkbench((s) => s.play);

  useEffect(() => {
    void refreshHealth();
  }, [refreshHealth]);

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

  const geographic=protocol==="geographic";
  const anchor=protocol==="sensing"?(perspective==="world"?'[data-testid="instrument-lab"]':perspective==="engineering"?'[data-testid="sensing-computation"]':'[data-testid="sensing-evidence"]'):
    protocol==="lineage"?(perspective==="world"?'[data-testid="robot-lab"]':perspective==="engineering"?".ide-editor":'[data-testid="ide-evidence"]'):undefined;
  return (
    <div className="unified-shell" data-testid="lab-shell">
      <HeaderBar location={location} onNavigate={dispatch}/>
      <div className="build-stamp mono" data-testid="frontend-build">frontend build {FRONTEND_BUILD_ID} · {FRONTEND_BUILD_TIME} · unified workbench</div>
      <div className="unified-shell-body">
        <ExperimentExplorer location={location} onNavigate={dispatch}/>
        <main className={"experiment-content workbench"+(geographic?" geographic-content":" workbench-alt")+(protocol==="lineage"?" structural-shell":"")} data-testid="experiment-content">
          {error&&geographic&&<div className="error-banner">{error}</div>}
          {archive?<AnalysisWorkspace/>:
           protocol==="discovery"?<DiscoveryWorkbench perspective={perspective}/>:
           protocol==="representation"?<RepresentationWorkbench perspective={perspective} session={representation}/>:
           protocol==="sensing"?<IntegratedSurface key="sensing" anchor={anchor}><div className="unified-sensing-shell"><SensingWorkspace/></div></IntegratedSurface>:
           protocol==="lineage"?<IntegratedSurface key="lineage" anchor={anchor}><LineageWorkspace/></IntegratedSurface>:
           geographic?<ExperimentWorld protocol="geographic" experiment={null}/>:
           protocol==="collective"&&perspective==="evidence"?<section className="separate-validation"><p className="hint">Independent fixed-protocol validation archive. Not synchronized to a live trial.</p><ValidationWorkspace/></section>:
           perspective!=="evidence"?<ComputationalEngineering protocol={protocol} experiment={null} busy={false} onRun={()=>{}} inventory={[]} onLoad={()=>{}}/>:
           <ExperimentalEvidence protocol={protocol} experiment={null} graph={null}/>}
        </main>
      </div>
      <WorkbenchContext location={location}/>
    </div>
  );
}
