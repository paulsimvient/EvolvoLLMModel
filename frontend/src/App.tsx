import { useEffect } from "react";
import { MapWorkbench } from "./map/MapWorkbench";
import { HeaderBar } from "./panels/HeaderBar";
import { Inspector } from "./panels/Inspector";
import { LeftConfig } from "./panels/LeftConfig";
import { Timeline } from "./panels/Timeline";
import { useWorkbench } from "./store/workbenchStore";

export default function App() {
  const refreshHealth = useWorkbench((s) => s.refreshHealth);
  const refreshGeo = useWorkbench((s) => s.refreshGeo);
  const ensureSession = useWorkbench((s) => s.ensureSession);
  const loadMathHistory = useWorkbench((s) => s.loadMathHistory);
  const pollMs = useWorkbench((s) => s.pollMs);
  const error = useWorkbench((s) => s.error);
  const play = useWorkbench((s) => s.play);

  useEffect(() => {
    void refreshHealth();
    void ensureSession()
      .then(() => refreshGeo())
      .then(() => play());
    void loadMathHistory();
  }, [refreshHealth, ensureSession, refreshGeo, loadMathHistory, play]);

  useEffect(() => {
    const id = window.setInterval(() => {
      void refreshGeo();
    }, pollMs);
    return () => window.clearInterval(id);
  }, [refreshGeo, pollMs]);

  return (
    <div className="workbench">
      <HeaderBar />
      {error && <div className="error-banner">{error}</div>}
      <div className="main-grid">
        <LeftConfig />
        <MapWorkbench />
        <Inspector />
      </div>
      <Timeline />
    </div>
  );
}
