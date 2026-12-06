import { useEffect, useMemo, useRef, useState } from "react";
import { ExperimentNarrative } from "../components/SciSection";
import { HistoricalAttempts } from "./HistoricalAttempts";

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
  structural_comparison?: { status:string; classification?:string; note?:string; reason?:string; rows?: {kind:string;parent_line:number|null;child_line:number|null;parent_text:string|null;child_text:string|null}[];rows_truncated?:boolean;parent_outline?:Outline;child_outline?:Outline;node_type_changes?:{node_type:string;parent_count:number;child_count:number}[] };
  recorded_objective_improvement?: {status:string;evidence?:string;note?:string};
  load_error?:string;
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

type Outline = {nodes:{depth:number;label:string;line:number|null}[];truncated:boolean};
const identity=(p:ProgramSummary)=>String(p.run)+" / "+p.program_id;
const classifications:Record<string,string>={identical_source:"Identical source",same_parsed_ast:"Same parsed AST (text differs)",numeric_literal_only_ast_difference:"Numeric literal differences only",other_ast_difference:"Other syntactic structure changes",parse_unavailable:"AST parse unavailable"};

type Graph = {
  nodes: Array<{
    program_id: string;
    iteration_found?: number;
    evaluation_status?: string;
    run?: string;
  }>;
  edges: Array<{
    run?: string;
    parent_id: string;
    child_id: string;
    relationship: string;
    parent_present: boolean;
  }>;
  missing_parents: Array<{ program_id: string; parent_id: string;run?:string }>;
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
  const [availableRuns,setAvailableRuns]=useState<string[]>([]);
  const [centerView,setCenterView]=useState<"source"|"attempts">("source");
  const listRequest=useRef<AbortController|null>(null);
  const detailRequest=useRef<AbortController|null>(null);

  const refresh = async () => {
    listRequest.current?.abort();detailRequest.current?.abort();
    const c=new AbortController();listRequest.current=c;
    setSelected(null);setError(null);
    const q = new URLSearchParams();
    if (runFilter) q.set("run", runFilter);
    if (evalFilter) q.set("evaluation_status", evalFilter);
    const qs = q.toString() ? `?${q}` : "";
    try {
      const [invR, graphR] = await Promise.all([
        fetch(`/api/lineage/inventory${qs}`,{signal:c.signal}),
        fetch(`/api/lineage/graph${qs}`,{signal:c.signal}),
      ]);
      if(!invR.ok||!graphR.ok)throw new Error("Archive request failed");
      const inv = await invR.json();
      const g = await graphR.json();
      if(c.signal.aborted)return;
      setAvailableRuns(inv.available_runs||[]);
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
      if(!c.signal.aborted)setError(String(e));
    }
  };

  useEffect(() => {
    void refresh();
    return ()=>{listRequest.current?.abort();detailRequest.current?.abort();};
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadProgram = async (p: ProgramSummary) => {
    setCenterView("source");
    detailRequest.current?.abort();
    const c=new AbortController();detailRequest.current=c;
    setSelected(null);setError(null);
    try{
      const r=await fetch("/api/lineage/programs/"+encodeURIComponent(p.program_id)+"?run="+encodeURIComponent(p.run||""),{signal:c.signal});
      if(!r.ok)throw new Error("Program not available");
      const d=await r.json() as ProgramDetail;
      if(!c.signal.aborted){if(identity(d)!==identity(p))throw new Error("Program identity mismatch");setSelected(d);}
    }catch(e){if(!c.signal.aborted)setError(String(e));}
  };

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
            {availableRuns.map((r) => (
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
            <li key={identity(p)}>
              <button
                type="button"
                className="secondary"
                onClick={() => void loadProgram(p)}
              >
                {p.program_id.slice(0, 8)}… · {p.evaluation_status}
                 <span className="hint"> · {p.run}</span>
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
        <nav className="analysis-surface-nav lineage-center-nav" aria-label="Lineage research views">
          <button type="button" className={centerView==="source"?"active":"secondary"} data-testid="lineage-source-tab" onClick={()=>setCenterView("source")}>Program changes</button>
          <button type="button" className={centerView==="attempts"?"active":"secondary"} data-testid="lineage-attempts-tab" onClick={()=>setCenterView("attempts")}>Historical attempts</button>
        </nav>
        {centerView==="attempts" ? <HistoricalAttempts onSelect={(run,program_id)=>void loadProgram({run,program_id})}/> : <>
        <h3>Lineage (iteration axis)</h3>
        <div className="lineage-graph">
          {byIteration.map(([iter, nodes]) => (
            <div key={iter} style={{ marginBottom: "0.75rem" }}>
              <div className="hint mono">iteration_found = {iter}</div>
              <div>
                {nodes.map((n) => (
                  <button
                    key={identity(n)}
                    type="button"
                    className={[
                      "lineage-node",
                      selected && identity(selected)===identity(n) ? "selected" : "",
                      n.failed_evaluation ? "failed" : "",
                      n.parent_id &&
                      graph?.missing_parents?.some((m) => m.program_id === n.program_id && m.run===n.run)
                        ? "missing-parent"
                        : "",
                    ]
                      .filter(Boolean)
                      .join(" ")}
                    onClick={() => void loadProgram(n)}
                  >
                    <span className="mono">{n.program_id.slice(0, 12)}…</span>
                    <span>{n.evaluation_status}</span>
                    <span className="hint">
                      parent:{" "}
                      {n.parent_id
                        ? graph?.edges?.find((e) => e.child_id === n.program_id && e.run===n.run)?.relationship==="missing_parent"
                          ? "MISSING "+n.parent_id.slice(0,8)+"…"
                          : n.parent_id.slice(0,8)+"…"+(graph?.edges?.find(e=>e.child_id===n.program_id&&e.run===n.run)?.relationship==="parent_filtered"?" (filtered)":"")
                        : "root"}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ))}
          {programs.length === 0 && <p className="hint">No programs match filters.</p>}
        </div>
        {selected?.structural_comparison && <section className="structural-diff" data-testid="structural-comparison">
          <h3>Recorded parent / child source changes</h3>
          <p data-testid="structural-classification">{classifications[selected.structural_comparison.classification||""]||selected.structural_comparison.reason||"Comparison unavailable"}</p>
          <p className="hint">{selected.structural_comparison.note}</p>
          <p data-testid="structural-performance">Performance evidence: {selected.recorded_objective_improvement?.status||"unknown"}. {selected.recorded_objective_improvement?.note}</p>
          <div className="structural-diff-scroll"><table><thead><tr><th colSpan={2}>Recorded parent</th><th colSpan={2}>Recorded child</th></tr></thead><tbody>{selected.structural_comparison.rows?.map((r,i)=><tr key={i} data-testid="structural-diff-row" className={r.kind==="equal"?"": "structural-changed"}><td className="line-number">{r.parent_line??""}</td><td className={r.kind==="equal"||r.parent_text===null?"":"structural-removed"}><code>{r.parent_text??""}</code></td><td className="line-number">{r.child_line??""}</td><td className={r.kind==="equal"||r.child_text===null?"":"structural-added"}><code>{r.child_text??""}</code></td></tr>)}</tbody></table></div>
          {selected.structural_comparison.rows_truncated&&<p>Source comparison truncated; original source remains available.</p>}
          {selected.structural_comparison.node_type_changes&&<details><summary>AST node-type count changes</summary><table><thead><tr><th>Syntax node</th><th>Parent</th><th>Child</th></tr></thead><tbody>{selected.structural_comparison.node_type_changes.map(n=><tr key={n.node_type}><td>{n.node_type}</td><td>{n.parent_count}</td><td>{n.child_count}</td></tr>)}</tbody></table></details>}
          {selected.structural_comparison.parent_outline&&selected.structural_comparison.child_outline&&<details><summary>Static syntax trees (bounded outline)</summary><div className="structural-trees">{[selected.structural_comparison.parent_outline,selected.structural_comparison.child_outline].map((o,i)=><div key={i}><h4>{i===0?"Parent":"Child"}</h4>{o.nodes.map((n,j)=><div className="mono" key={j} style={{paddingLeft:Math.min(n.depth,16)*8}}>{n.label} {n.line===null?"":"· L"+n.line}</div>)}{o.truncated&&<p>Outline truncated</p>}</div>)}</div></details>}
        </section>}
        {selected?.parent_source_diff?.diff && !selected.structural_comparison && (
          <>
            <h3>Parent → child source diff</h3>
            <pre className="source-view">{escapeText(selected.parent_source_diff.diff)}</pre>
          </>
        )}
        {selected?.parent_source_diff?.error && (
          <p className="hint">Diff: {selected.parent_source_diff.error}</p>
        )}
        </>}
      </section>

      <aside className="panel right">
        <h2>Model inspector</h2>
        {!selected && <p className="hint">Select a program.</p>}
        {selected?.load_error&&<p role="alert">{selected.load_error}</p>}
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
