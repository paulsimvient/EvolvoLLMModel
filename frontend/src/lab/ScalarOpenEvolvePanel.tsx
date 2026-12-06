import { useCallback, useEffect, useRef, useState } from "react";

type ScalarOeRun = {
  run_id: string;
  status: string;
  metrics?: Record<string, number | string | undefined>;
  best_source?: string | null;
  independent_review?: Record<string, number | string | undefined> | null;
  error?: string | null;
  iterations?: number | null;
  model?: string;
  note?: string;
  log_tail?: string;
};

const fmt = (v: unknown) =>
  typeof v === "number" && Number.isFinite(v) ? v.toFixed(4) : v == null ? "—" : String(v);

export function ScalarOpenEvolvePanel() {
  const [runs, setRuns] = useState<ScalarOeRun[]>([]);
  const [selected, setSelected] = useState<ScalarOeRun | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [iterations, setIterations] = useState(5);
  const pollRef = useRef<number | null>(null);

  const loadInventory = useCallback(async () => {
    const r = await fetch("/api/representation/openevolve/runs");
    if (!r.ok) throw new Error("OpenEvolve inventory unavailable: " + r.status);
    const body = await r.json();
    const items = (body.items || []) as ScalarOeRun[];
    setRuns(items);
    return items;
  }, []);

  const loadRun = useCallback(async (runId: string) => {
    const r = await fetch("/api/representation/openevolve/runs/" + encodeURIComponent(runId));
    if (!r.ok) throw new Error("Run unavailable: " + r.status);
    return (await r.json()) as ScalarOeRun;
  }, []);

  useEffect(() => {
    void loadInventory()
      .then((items) => {
        if (items[0]) setSelected(items[0]);
      })
      .catch((e) => setError(String(e)));
    return () => {
      if (pollRef.current != null) window.clearInterval(pollRef.current);
    };
  }, [loadInventory]);

  const selectedId = selected?.run_id;
  const selectedStatus = selected?.status;
  useEffect(() => {
    if (!selectedId || (selectedStatus !== "running" && selectedStatus !== "queued")) {
      if (pollRef.current != null) {
        window.clearInterval(pollRef.current);
        pollRef.current = null;
      }
      return;
    }
    const tick = () => {
      void loadRun(selectedId)
        .then((run) => {
          setSelected(run);
          setRuns((prev) => {
            const rest = prev.filter((x) => x.run_id !== run.run_id);
            return [run, ...rest];
          });
        })
        .catch((e) => setError(String(e)));
    };
    tick();
    pollRef.current = window.setInterval(tick, 1500);
    return () => {
      if (pollRef.current != null) window.clearInterval(pollRef.current);
    };
  }, [selectedId, selectedStatus, loadRun]);

  async function startRun() {
    setBusy(true);
    setError("");
    try {
      const r = await fetch("/api/representation/openevolve/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ iterations, model: "qwen2.5-coder:7b" }),
      });
      if (!r.ok) {
        const detail = await r.text();
        throw new Error("Start failed: " + r.status + " " + detail);
      }
      const run = (await r.json()) as ScalarOeRun;
      setSelected(run);
      await loadInventory();
      setSelected(run);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  const metrics = selected?.metrics || {};
  const review = selected?.independent_review || null;

  return (
    <section className="validation-card" data-testid="scalar-oe-panel">
      <h3>Native OpenEvolve · bounded scalar expression</h3>
      <p className="hint">
        Evolves a single <span className="mono">predict(x)</span> arithmetic return for y=x².
        Candidate source is parsed as data — never imported or exec&apos;d. General{" "}
        <span className="mono">/api/math/discover</span> remains HOLD.
      </p>
      <div className="lab-controls">
        <label>
          Iterations{" "}
          <input
            data-testid="scalar-oe-iterations"
            type="number"
            min={1}
            max={10}
            value={iterations}
            disabled={busy}
            onChange={(e) => setIterations(Math.max(1, Math.min(10, Number(e.target.value) || 1)))}
          />
        </label>
        <button type="button" data-testid="scalar-oe-run" disabled={busy} onClick={() => void startRun()}>
          {busy ? "Starting…" : "Run OpenEvolve"}
        </button>
        <button
          className="secondary"
          type="button"
          data-testid="scalar-oe-refresh"
          disabled={busy}
          onClick={() =>
            void loadInventory()
              .then((items) => {
                if (selected) {
                  const next = items.find((i) => i.run_id === selected.run_id) || items[0] || null;
                  setSelected(next);
                } else if (items[0]) setSelected(items[0]);
              })
              .catch((e) => setError(String(e)))
          }
        >
          Refresh runs
        </button>
        {runs.length > 0 && (
          <label>
            Recorded run{" "}
            <select
              data-testid="scalar-oe-select"
              value={selected?.run_id || ""}
              onChange={(e) => {
                const id = e.target.value;
                void loadRun(id)
                  .then(setSelected)
                  .catch((err) => setError(String(err)));
              }}
            >
              {runs.map((r) => (
                <option key={r.run_id} value={r.run_id}>
                  {r.run_id} · {r.status}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {error && (
        <p role="alert" className="error-banner">
          {error}
        </p>
      )}
      {selected && (
        <div data-testid="scalar-oe-result">
          <div className="collective-metrics">
            <div>
              <small>Status</small>
              <strong data-testid="scalar-oe-status">{selected.status}</strong>
            </div>
            <div>
              <small>Train RMSE</small>
              <strong data-testid="scalar-oe-train-rmse">{fmt(metrics.train_rmse)}</strong>
            </div>
            <div>
              <small>Combined score</small>
              <strong data-testid="scalar-oe-score">{fmt(metrics.combined_score)}</strong>
            </div>
            <div>
              <small>Held-out RMSE</small>
              <strong data-testid="scalar-oe-held-rmse">{fmt(review?.held_out_rmse)}</strong>
            </div>
          </div>
          <p className="mono" data-testid="scalar-oe-run-id">
            {selected.run_id}
            {selected.model ? ` · ${selected.model}` : ""}
            {selected.iterations != null ? ` · ${selected.iterations} iter` : ""}
          </p>
          {selected.error && <p className="error-banner">{selected.error}</p>}
          <h4>Best recorded source</h4>
          <pre className="mono" data-testid="scalar-oe-source">
            {selected.best_source || "(not yet recorded)"}
          </pre>
          <p className="hint">{selected.note}</p>
        </div>
      )}
    </section>
  );
}
