import { useEffect, useMemo, useState } from "react";
import { ExperimentNarrative } from "../components/SciSection";

type ProgramSummary = {
  program_id: string;
  run?: string;
  parent_id?: string | null;
  iteration_found?: number;
  evaluation_status?: string;
  checkpoint_membership?: Array<{ checkpoint: string }>;
  code_sha256?: string;
  conflicts?: string[] | null;
  failed_evaluation?: boolean;
};

type ProgramDetail = ProgramSummary & {
  code?: string;
  structural_analysis?: Record<string, unknown>;
  parent_source_diff?: { diff?: string; identical?: boolean; error?: string };
  descendants?: string[];
  evaluation_history?: unknown[];
  artifact_sha256?: string;
  complexity?: number;
  diversity?: number;
  structural_vs_native_note?: string;
  source_executed?: boolean;
  native_openevolve_complexity?: number;
  native_openevolve_diversity?: number;
};

type Graph = {
  nodes: Array<{
    program_id: string;
    iteration_found?: number;
    evaluation_status?: string;
    run?: string;
  }>;
  edges: Array<{
    parent_id: string;
    child_id: string;
    relationship: string;
    parent_present: boolean;
  }>;
  missing_parents: Array<{ program_id: string; parent_id: string }>;
};

function escapeText(s: string): string {
  // Render as text content via React (no HTML injection). Still escape for <pre> clarity.
  return s.replace(/\u0000/g, "");
}

export function LineageWorkspace() {
  const [programs, setPrograms] = useState<ProgramSummary[]>([]);
  const [graph, setGraph] = useState<Graph | null>(null);
  const [selected, setSelected] = useState<ProgramDetail | null>(null);
  const [runFilter, setRunFilter] = useState("");
  const [evalFilter, setEvalFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [meta, setMeta] = useState<Record<string, unknown> | null>(null);

  const refresh = async () => {
    setError(null);
    const q = new URLSearchParams();
    if (runFilter) q.set("run", runFilter);
    if (evalFilter) q.set("evaluation_status", evalFilter);
    const qs = q.toString() ? `?${q}` : "";
    try {
      const [invR, graphR] = await Promise.all([
        fetch(`/api/lineage/inventory${qs}`),
        fetch(`/api/lineage/graph${qs}`),
      ]);
      const inv = await invR.json();
      const g = await graphR.json();
      setPrograms(inv.programs || []);
      setMeta({
        unique_program_count: inv.unique_program_count,
        observation_count: inv.observation_count,
        repeated_checkpoint_membership_count: inv.repeated_checkpoint_membership_count,
        missing_parents: inv.missing_parents,
        conflicts: inv.conflicts,
        source_execution: inv.source_execution,
        runs_scanned: inv.runs_scanned,
      });
      setGraph(g);
    } catch (e) {
      setError(String(e));
    }
  };

  useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadProgram = async (id: string) => {
    setError(null);
    const r = await fetch(`/api/lineage/programs/${encodeURIComponent(id)}`);
    if (!r.ok) {
      setError("program not found");
      return;
    }
    setSelected((await r.json()) as ProgramDetail);
  };

  const runs = useMemo(() => {
    const s = new Set<string>();
    for (const p of programs) if (p.run) s.add(p.run);
    return [...s].sort();
  }, [programs]);

  const byIteration = useMemo(() => {
    const map = new Map<number, ProgramSummary[]>();
    for (const p of programs) {
      const it = typeof p.iteration_found === "number" ? p.iteration_found : -1;
      if (!map.has(it)) map.set(it, []);
      map.get(it)!.push(p);
    }
    return [...map.entries()].sort((a, b) => a[0] - b[0]);
  }, [programs]);

  return (
    <div className="workspace-stack">
      <ExperimentNarrative
        question="What recorded structural and evaluation changes occurred across historical executable program artifacts?"
        computing="Nothing — Studio inspects inert archived OpenEvolve JSON/source text under HOLD."
        observe="Native ancestry, source diffs, structural measurements, evaluation status, and provenance."
        supports="Checkpoint membership, recorded metrics, and parse-time structure for a single benchmark family at a time."
        unknown="Independent validation; ranking across incompatible objectives; any execution of archived code."
      />
    <div className="lineage-workspace">
      <aside className="panel left">
        <h2>Program lineage</h2>
        <p className="hint">
          Native OpenEvolve checkpoint artifacts. Source is untrusted text — never executed.
          Independent from World and Evolution clocks.
        </p>
        <label className="field">
          Run filter
          <select value={runFilter} onChange={(e) => setRunFilter(e.target.value)}>
            <option value="">all scanned runs</option>
            {runs.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Evaluation status
          <select value={evalFilter} onChange={(e) => setEvalFilter(e.target.value)}>
            <option value="">all</option>
            <option value="successful">successful</option>
            <option value="failed">failed</option>
            <option value="partial">partial</option>
            <option value="unknown">unknown</option>
            <option value="not_evaluated">not_evaluated</option>
          </select>
        </label>
        <div className="btn-row">
          <button type="button" onClick={() => void refresh()}>
            Apply filters
          </button>
        </div>
        {error && <div className="error-banner">{error}</div>}
        <pre className="mini">{JSON.stringify(meta, null, 2)}</pre>
        <h3>Programs</h3>
        <ul className="evo-list">
          {programs.map((p) => (
            <li key={p.program_id}>
              <button
                type="button"
                className="secondary"
                onClick={() => void loadProgram(p.program_id)}
              >
                {p.program_id.slice(0, 8)}… · {p.evaluation_status}
              </button>
              <span className="mono hint">
                iter={p.iteration_found ?? "—"} · ckpts=
                {p.checkpoint_membership?.length ?? 0}
                {p.conflicts ? " · CONFLICT" : ""}
              </span>
            </li>
          ))}
        </ul>
      </aside>

      <section className="lineage-main">
        <h3>Lineage (iteration axis)</h3>
        <div className="lineage-graph">
          {byIteration.map(([iter, nodes]) => (
            <div key={iter} style={{ marginBottom: "0.75rem" }}>
              <div className="hint mono">iteration_found = {iter}</div>
              <div>
                {nodes.map((n) => (
                  <button
                    key={n.program_id}
                    type="button"
                    className={[
                      "lineage-node",
                      selected?.program_id === n.program_id ? "selected" : "",
                      n.failed_evaluation ? "failed" : "",
                      n.parent_id &&
                      graph?.missing_parents?.some((m) => m.program_id === n.program_id)
                        ? "missing-parent"
                        : "",
                    ]
                      .filter(Boolean)
                      .join(" ")}
                    onClick={() => void loadProgram(n.program_id)}
                  >
                    <span className="mono">{n.program_id.slice(0, 12)}…</span>
                    <span>{n.evaluation_status}</span>
                    <span className="hint">
                      parent:{" "}
                      {n.parent_id
                        ? graph?.edges?.find((e) => e.child_id === n.program_id)
                            ?.parent_present
                          ? n.parent_id.slice(0, 8) + "…"
                          : `MISSING ${n.parent_id.slice(0, 8)}…`
                        : "root"}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ))}
          {programs.length === 0 && <p className="hint">No programs match filters.</p>}
        </div>
        {selected?.parent_source_diff?.diff && (
          <>
            <h3>Parent → child source diff</h3>
            <pre className="source-view">{escapeText(selected.parent_source_diff.diff)}</pre>
          </>
        )}
        {selected?.parent_source_diff?.error && (
          <p className="hint">Diff: {selected.parent_source_diff.error}</p>
        )}
      </section>

      <aside className="panel right">
        <h2>Model inspector</h2>
        {!selected && <p className="hint">Select a program.</p>}
        {selected && (
          <>
            <pre className="mini" data-testid="lineage-inspector">
              {JSON.stringify(
                {
                  program_id: selected.program_id,
                  run: selected.run,
                  parent_id: selected.parent_id,
                  descendants: selected.descendants,
                  source_generation: (selected as ProgramDetail & { source_generation?: unknown })
                    .source_generation,
                  parse_status: (selected as ProgramDetail & { parse_status?: string }).parse_status,
                  recorded_execution_status: (
                    selected as ProgramDetail & { recorded_execution_status?: unknown }
                  ).recorded_execution_status,
                  recorded_evaluation_status:
                    (selected as ProgramDetail & { recorded_evaluation_status?: string })
                      .recorded_evaluation_status || selected.evaluation_status,
                  recorded_objective_improvement: (
                    selected as ProgramDetail & { recorded_objective_improvement?: unknown }
                  ).recorded_objective_improvement,
                  independent_validation_status: (
                    selected as ProgramDetail & { independent_validation_status?: unknown }
                  ).independent_validation_status,
                  benchmark_separation: (
                    selected as ProgramDetail & { benchmark_separation?: unknown }
                  ).benchmark_separation,
                  evaluation_history: selected.evaluation_history,
                  checkpoint_membership: selected.checkpoint_membership,
                  code_sha256: selected.code_sha256,
                  artifact_sha256: selected.artifact_sha256,
                  conflicts: selected.conflicts,
                  native_openevolve_complexity:
                    selected.complexity ?? selected.native_openevolve_complexity,
                  native_openevolve_diversity:
                    selected.diversity ?? selected.native_openevolve_diversity,
                  structural_analysis: selected.structural_analysis,
                  note: selected.structural_vs_native_note,
                  source_executed: selected.source_executed,
                },
                null,
                2,
              )}
            </pre>
            <h3>Source (untrusted text)</h3>
            <pre className="source-view">{escapeText(selected.code || "")}</pre>
          </>
        )}
      </aside>
    </div>
    </div>
  );
}
