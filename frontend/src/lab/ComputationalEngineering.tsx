import { CollectiveWorkspace } from "../workspaces/CollectiveWorkspace";
import { EvolutionWorkspace } from "../workspaces/EvolutionWorkspace";
import { LineageWorkspace } from "../workspaces/LineageWorkspace";
import { SensingWorkspace } from "../workspaces/SensingWorkspace";
import type { ProtocolId, RepExperiment } from "./types";

const fmt = (v: number | undefined) => (v == null ? "—" : v.toPrecision(4));

export function ComputationalEngineering({
  protocol,
  experiment,
  busy,
  onRun,
  inventory,
  onLoad,embedded=false,
}: {
  protocol: ProtocolId;
  experiment: RepExperiment | null;
  busy: boolean;
  onRun: () => void;
  inventory: { experiment_id: string }[];
  onLoad: (id: string) => void;
  embedded?:boolean;
}) {
  if (protocol === "collective") return <CollectiveWorkspace />;
  if (protocol === "evolution") return <EvolutionWorkspace />;
  if (protocol === "lineage") return <LineageWorkspace />;
  if (protocol === "geographic") {
    return (
      <p className="hint" data-testid="lab-eng-geographic">
        Geographic prediction models and session controls live in Experiment World (map inspector).
        No evolved program controls geographic entities.
      </p>
    );
  }
  if (protocol === "sensing") return <SensingWorkspace />;

  return (
    <section className="lab-engineering" data-testid="lab-engineering-representation">
      <h2>Computational representations</h2>
      <p className="hint">
        Both representations have exactly two adjustable parameters. Structure differs; coefficient count does not.
        Sealed least-squares A vs B is below; native bounded OpenEvolve for the same y=x² task is in the panel beneath.
      </p>
      {!embedded&&<div className="lab-controls">
        <button type="button" data-testid="rep-run" disabled={busy} onClick={onRun}>
          Run sealed comparison
        </button>
        {inventory.length > 0 && (
          <label>
            Recorded experiment{" "}
            <select
              data-testid="rep-select"
              value={experiment?.experiment_id || ""}
              onChange={(e) => onLoad(e.target.value)}
            >
              <option value="">Select…</option>
              {inventory.map((it) => (
                <option key={it.experiment_id} value={it.experiment_id}>
                  {it.experiment_id}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>}
      {experiment && (
        <div className="campaign-table" data-testid="rep-fits">
          <table>
            <thead>
              <tr>
                <th>Representation</th>
                <th>Formula</th>
                <th>Params</th>
                <th>a</th>
                <th>b</th>
                <th>Train RMSE</th>
                <th>Held-out RMSE</th>
              </tr>
            </thead>
            <tbody>
              {experiment.fits.map((f) => (
                <tr key={f.representation_id}>
                  <td>{f.representation_id}</td>
                  <td className="mono">{f.formula}</td>
                  <td>{f.parameter_count}</td>
                  <td className="mono">{fmt(f.a)}</td>
                  <td className="mono">{fmt(f.b)}</td>
                  <td data-testid={`rep-train-${f.representation_id}`}>{fmt(f.train_rmse)}</td>
                  <td data-testid={`rep-held-${f.representation_id}`}>{fmt(f.held_out_rmse)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
