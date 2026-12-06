import { AnalysisWorkspace } from "../workspaces/AnalysisWorkspace";
import { SensingWorkspace } from "../workspaces/SensingWorkspace";
import type { EvidenceGraph, ProtocolId, RepExperiment } from "./types";

export function ExperimentalEvidence({
  protocol,
  experiment,
  graph,
}: {
  protocol: ProtocolId;
  experiment: RepExperiment | null;
  graph: EvidenceGraph | null;
}) {
  if (protocol === "collective" || protocol === "evolution") {
    return <AnalysisWorkspace />;
  }
  if (protocol === "lineage") {
    return (
      <p className="hint" data-testid="lab-evidence-lineage">
        Lineage evidence is recorded evaluation status and structural parse metadata only.
        Successful historical evaluation ≠ Studio scientific validation. HOLD remains closed.
      </p>
    );
  }
  if (protocol === "geographic") {
    return (
      <p className="hint" data-testid="lab-evidence-geographic">
        Geographic evidence is immutable particle observations and synthetic-field assumptions.
        Numerical verification ≠ real-world physical validation.
      </p>
    );
  }
  if (protocol === "sensing") return <SensingWorkspace />;

  if (!experiment) {
    return <p className="hint" data-testid="lab-evidence-empty">No representation evidence loaded.</p>;
  }

  const a = experiment.fits.find((f) => f.representation_id === "A");
  const b = experiment.fits.find((f) => f.representation_id === "B");

  return (
    <section className="lab-evidence" data-testid="lab-evidence-representation">
      <h2>Experimental evidence</h2>
      <div className="collective-metrics" data-testid="rep-metrics">
        <div><small>Train RMSE A</small><strong>{a?.train_rmse.toFixed(3) ?? "—"}</strong></div>
        <div><small>Train RMSE B</small><strong>{b?.train_rmse.toFixed(3) ?? "—"}</strong></div>
        <div><small>Held-out RMSE A</small><strong>{a?.held_out_rmse.toFixed(3) ?? "—"}</strong></div>
        <div><small>Held-out RMSE B</small><strong>{b?.held_out_rmse.toFixed(3) ?? "—"}</strong></div>
      </div>
      <div className="validation-card">
        <h3>What this establishes</h3>
        <p>{experiment.claims?.established}</p>
        <h3>What this does not establish</h3>
        <ul>
          {(experiment.claims?.not_established || []).map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
      </div>
      <div className="validation-card" data-testid="rep-verification-layers">
        <h3>Verification layers</h3>
        <p><strong>Recorded:</strong> {experiment.verification?.status ?? "—"} · max abs error {experiment.verification?.max_abs_error?.toExponential?.(3) ?? "—"}</p>
        <p><strong>Load-time check:</strong> {experiment.load_time_numerical_check?.status ?? "—"}</p>
        <p className="hint">{experiment.verification?.note}</p>
        <p className="mono">SHA-256: {experiment.content_sha256 ?? "—"}</p>
      </div>
      {graph && (
        <div className="validation-card" data-testid="rep-evidence-graph">
          <h3>Evidence graph</h3>
          <p className="hint">Read-only. Production fit rerun: {String(graph.refit_performed)}. Independent reference recomputation on load: {String(graph.independent_reference_recomputation_on_load??false)}.</p>
          <ul>
            {graph.nodes.map((n) => (
              <li key={n.id}><span className="mono">{n.kind}</span> — {n.label}</li>
            ))}
          </ul>
          <h4>Recorded relationships</h4>
          <ul>{graph.edges.map((e,i)=><li key={i}><span className="mono">{e.from.split(":").slice(0,-1).join(":")}</span> — {e.rel} → <span className="mono">{e.to.split(":").slice(0,-1).join(":")}</span></li>)}</ul>
          <h4>Unavailable relationships</h4>
          <ul>
            {graph.unavailable.map((u) => (
              <li key={u.rel}><span className="mono">{u.rel}</span>: {u.note}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
