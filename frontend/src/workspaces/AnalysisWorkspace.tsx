import { useEffect, useState } from "react";

/** Cross-workspace analysis / provenance panel — no fabricated temporal links. */
export function AnalysisWorkspace() {
  const [health, setHealth] = useState<Record<string, unknown> | null>(null);
  const [evo, setEvo] = useState<Record<string, unknown> | null>(null);
  const [lineage, setLineage] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    void fetch("/api/health")
      .then((r) => r.json())
      .then(setHealth);
    void fetch("/api/evolution/inventory")
      .then((r) => r.json())
      .then(setEvo);
    void fetch("/api/math/lineage-inventory")
      .then((r) => r.json())
      .then(setLineage);
  }, []);

  return (
    <div className="analysis-workspace panel" style={{ overflow: "auto", padding: "1rem" }}>
      <h2>Analysis</h2>
      <p className="hint">
        Independent tracks summary. World (maritime), Evolution (SciPy numerical populations), and
        Program lineage (OpenEvolve artifacts) do not share fabricated temporal links.
      </p>
      <pre className="inspector-body">
        {JSON.stringify(
          {
            tracks: {
              world: "synthetic maritime lab — client-paced simulation clock",
              evolution: evo,
              lineage: {
                program_count: lineage?.program_count,
                source_execution: lineage?.source_execution,
                runs_scanned: lineage?.runs_scanned,
              },
            },
            health: {
              studio_version: health?.studio_version,
              packages: health?.packages,
              tracks: health?.tracks,
            },
          },
          null,
          2,
        )}
      </pre>
    </div>
  );
}
