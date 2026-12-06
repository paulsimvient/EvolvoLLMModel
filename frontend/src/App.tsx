import { useCallback, useEffect, useState } from "react";
import { FRONTEND_BUILD_ID, FRONTEND_BUILD_TIME } from "./buildMeta";
import { ComputationalEngineering } from "./lab/ComputationalEngineering";
import { ExperimentWorld } from "./lab/ExperimentWorld";
import { ExperimentalEvidence } from "./lab/ExperimentalEvidence";
import type { EvidenceGraph, PerspectiveId, ProtocolId, RepExperiment } from "./lab/types";
import { HeaderBar } from "./panels/HeaderBar";
import { useWorkbench } from "./store/workbenchStore";

/** @deprecated Prefer PerspectiveId; retained for Playwright migration aliases. */
export type WorkspaceId = "collective" | "world" | "evolution" | "lineage" | "analysis";

export default function App() {
  const [perspective, setPerspective] = useState<PerspectiveId>("world");
  const [protocol, setProtocol] = useState<ProtocolId>("representation");
  const [experiment, setExperiment] = useState<RepExperiment | null>(null);
  const [graph, setGraph] = useState<EvidenceGraph | null>(null);
  const [inventory, setInventory] = useState<{ experiment_id: string }[]>([]);
  const [busy, setBusy] = useState(false);
  const [labError, setLabError] = useState<string | null>(null);

  const refreshHealth = useWorkbench((s) => s.refreshHealth);
  const refreshGeo = useWorkbench((s) => s.refreshGeo);
  const ensureSession = useWorkbench((s) => s.ensureSession);
  const loadMathHistory = useWorkbench((s) => s.loadMathHistory);
  const pollMs = useWorkbench((s) => s.pollMs);
  const error = useWorkbench((s) => s.error);
  const play = useWorkbench((s) => s.play);

  const refreshInventory = useCallback(async () => {
    const r = await fetch("/api/representation/experiments");
    if (!r.ok) return;
    const body = await r.json();
    setInventory(body.items || []);
  }, []);

  const loadExperiment = useCallback(async (id: string) => {
    if (!id) return;
    setLabError(null);
    const [er, gr] = await Promise.all([
      fetch(`/api/representation/experiments/${encodeURIComponent(id)}`),
      fetch(`/api/representation/experiments/${encodeURIComponent(id)}/graph`),
    ]);
    if (!er.ok) {
      setLabError(await er.text());
      return;
    }
    setExperiment(await er.json());
    setGraph(gr.ok ? await gr.json() : null);
  }, []);

  const runRepresentation = useCallback(async () => {
    setBusy(true);
    setLabError(null);
    try {
      const r = await fetch("/api/representation/run", { method: "POST" });
      if (!r.ok) throw new Error(await r.text());
      const body = (await r.json()) as RepExperiment;
      setExperiment(body);
      await refreshInventory();
      const g = await fetch(`/api/representation/experiments/${encodeURIComponent(body.experiment_id)}/graph`);
      setGraph(g.ok ? await g.json() : null);
    } catch (e) {
      setLabError(String(e));
    } finally {
      setBusy(false);
    }
  }, [refreshInventory]);

  useEffect(() => {
    void refreshHealth();
    void loadMathHistory();
    void refreshInventory();
  }, [refreshHealth, loadMathHistory, refreshInventory]);

  // Auto-run once so the default landing shows a complete experiment without docs.
  useEffect(() => {
    if (protocol !== "representation") return;
    if (experiment) return;
    void runRepresentation();
    // intentionally once on mount for representation default
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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
        frontend build {FRONTEND_BUILD_ID} · {FRONTEND_BUILD_TIME} · ADR-015
      </div>
      {(error || labError) && protocol === "geographic" && perspective === "world" && (
        <div className="error-banner">{error || labError}</div>
      )}
      {labError && protocol === "representation" && <div className="error-banner" role="alert">{labError}</div>}

      {perspective === "world" && <ExperimentWorld protocol={protocol} experiment={experiment} />}
      {perspective === "engineering" && (
        <ComputationalEngineering
          protocol={protocol}
          experiment={experiment}
          busy={busy}
          onRun={() => void runRepresentation()}
          inventory={inventory}
          onLoad={(id) => void loadExperiment(id)}
        />
      )}
      {perspective === "evidence" && (
        <ExperimentalEvidence protocol={protocol} experiment={experiment} graph={graph} />
      )}
    </div>
  );
}
