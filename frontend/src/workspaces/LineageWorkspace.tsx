import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { ExperimentNarrative, SciRow, SciSection } from "../components/SciSection";
import { HistoricalAttempts } from "./HistoricalAttempts";
import { RobotLaboratory } from "./RobotLaboratory";
import { ResearchAssessment } from "../lab/ResearchAssessment";

type Program = {
  program_id:string;run:string;parent_id?:string|null;iteration_found?:number;generation?:number;
  evaluation_status?:string;checkpoint_membership?:{checkpoint:string;artifact_sha256:string}[];
  code_sha256?:string;conflicts?:string[]|null;failed_evaluation?:boolean;metrics?:Record<string,unknown>;
};
type Outline={nodes:{depth:number;label:string;line:number|null}[];truncated:boolean};
type Comparison={status:string;classification?:string;note?:string;reason?:string;rows?:{kind:string;parent_line:number|null;child_line:number|null;parent_text:string|null;child_text:string|null}[];rows_truncated?:boolean;parent_outline?:Outline;child_outline?:Outline;node_type_changes?:{node_type:string;parent_count:number;child_count:number}[]};
type Scalar={status:string;x?:number;y?:number;recorded_objective?:number;independent_objective?:number;absolute_discrepancy?:number;rounding_bound?:number;recorded_combined_score?:number;note?:string;reason?:string};
type Provenance={status:string;recorded_evaluator_path?:string;recorded_openevolve_revision?:string;recorded_model?:string;recorded_seed?:string;recorded_host?:string;recorded_python?:string;sources?:{path:string;sha256?:string;status:string}[];note?:string};
type Detail=Program&{snapshot_id?:string;scalar_verification?:Scalar;evaluator_provenance?:Provenance;code?:string;load_error?:string;parse_status?:string;artifact_sha256?:string;source_executed?:boolean;structural_comparison?:Comparison|null;parent_source_diff?:{diff?:string;error?:string};recorded_objective_improvement?:{status:string;evidence?:string;note?:string};independent_validation_status?:{status:string;note?:string};evaluation_history?:{checkpoint?:string;evaluation_status?:string;metrics?:Record<string,unknown>;diagnostic?:unknown}[];structural_analysis?:Record<string,unknown>};
type Edge={run?:string;parent_id:string;child_id:string;relationship:string;parent_present:boolean};
type Graph={snapshot_id:string;edges:Edge[];missing_parents:{run?:string;program_id:string;parent_id:string}[]};
type Inventory={snapshot_id:string;snapshot_scope:string;programs:Program[];available_runs:string[];unique_program_count:number;observation_count:number;repeated_checkpoint_membership_count:number;conflicts:unknown[];malformed_artifacts:unknown[];source_execution:string};
const key=(p:Program)=>p.run+"/"+p.program_id;
const DEFAULT_RUN="openevolve_full_rewrite_run";
const classify:Record<string,string>={identical_source:"Identical source",same_parsed_ast:"Same parsed AST (text differs)",numeric_literal_only_ast_difference:"Numeric literal differences only",other_ast_difference:"Other syntactic structure changes",parse_unavailable:"AST parse unavailable"};
const runName=(s:string)=>s==="openevolve_full_rewrite_run"?"Mathematics · full rewrite":s==="openevolve_diff_run"?"Mathematics · diff-based":s;
const display=(v:unknown)=>v==null?"Unavailable":typeof v==="object"?JSON.stringify(v):String(v);
const clean=(s:string)=>s.replace(/\u0000/g,"");

function Ancestry({programs,graph,selected,onSelect}:{programs:Program[];graph:Graph|null;selected:Detail|null;onSelect:(p:Program)=>void}){
 const lanes=useMemo(()=>{
  const runs=[...new Set(programs.map(p=>p.run))];
  return runs.map(run=>{
    const members=programs.filter(p=>p.run===run);
    const its=[...new Set(members.map(p=>p.iteration_found??-1))].sort((a,b)=>a-b);
    const pos=new Map<string,{x:number;y:number;p:Program}>();
    let maxRows=1;
    its.forEach((it,i)=>{const group=members.filter(p=>(p.iteration_found??-1)===it);maxRows=Math.max(maxRows,group.length);group.forEach((p,j)=>pos.set(p.program_id,{x:100+i*164,y:44+j*45,p}));});
    return {run,its,pos,width:Math.max(420,its.length*164+60),height:58+maxRows*45};
  });
 },[programs]);
 return <div className="ide-ancestry" data-testid="ide-ancestry">
  <div className="ide-section-title"><strong>Recorded ancestry</strong><span>Native iteration · select a program · no inferred links</span></div>
  {!lanes.length&&<p className="hint">No matching archived programs.</p>}
  {lanes.map(l=><div className="ide-lane" key={l.run}><small>{runName(l.run)}</small>
   <svg viewBox={"0 0 "+l.width+" "+l.height} width={l.width} height={l.height} aria-label={"Recorded ancestry for "+l.run}>
    {l.its.map((it,i)=><text key={it} x={100+i*164} y={13} textAnchor="middle" className="ide-graph-label">Iteration {it===-1?"unknown":it}</text>)}
    {(graph?.edges||[]).filter(e=>e.run===l.run&&e.relationship==="recorded").map(e=>{const a=l.pos.get(e.parent_id),b=l.pos.get(e.child_id);if(!a||!b)return null;return <path key={e.parent_id+"/"+e.child_id} d={"M"+(a.x+57)+" "+a.y+" C"+(a.x+85)+" "+a.y+" "+(b.x-85)+" "+b.y+" "+(b.x-57)+" "+b.y} className="ide-graph-edge"/>;})}
    {[...l.pos.values()].map(({p,x,y})=>{const active=selected&&key(selected)===key(p);const status=p.evaluation_status||"unknown";const edge=graph?.edges.find(e=>e.run===p.run&&e.child_id===p.program_id);return <g key={key(p)} role="button" tabIndex={0} aria-label={"Inspect "+p.program_id+" "+status} aria-pressed={!!active} onClick={()=>onSelect(p)} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();onSelect(p);}}} data-testid="ide-ancestry-node" className={"ide-graph-node "+status+(active?" selected":"")}>
     <rect x={x-57} y={y-16} width="114" height="33" rx="4"/>
     <text x={x} y={y-2} textAnchor="middle">{p.program_id.slice(0,8)}</text><text x={x} y={y+10} textAnchor="middle" className="ide-graph-status">{edge?.relationship==="missing_parent"?"missing parent":edge?.relationship==="parent_filtered"?"parent filtered":status}</text>
    </g>;})}
   </svg>
  </div>)}
 </div>;
}

function SourceComparison({d}:{d:Detail}){
 const c=d.structural_comparison;
 const [changedOnly,setChangedOnly]=useState(false);
 const [query,setQuery]=useState("");
 const [active,setActive]=useState<number|null>(null);
 const tableRef=useRef<HTMLDivElement|null>(null);
 const rows=c?.rows||[];
 // Stable row identities refer to the bounded response, not rendered list offsets.
 const indexed=rows.map((r,i)=>({...r,index:i}));
 const visible=indexed.filter(r=>!changedOnly||r.kind!=="equal");
 const blocks=indexed.filter((r,i)=>r.kind!=="equal"&&(i===0||indexed[i-1].kind==="equal")).map(r=>r.index);
 const term=query.trim().toLowerCase();
 const matches=term?visible.filter(r=>(r.parent_text||"").toLowerCase().includes(term)||(r.child_text||"").toLowerCase().includes(term)).map(r=>r.index):[];
 const targets=term?matches:blocks;
 const position=active===null?-1:targets.indexOf(active);
 function go(direction:number){
   if(!targets.length)return;
   const next=position<0?(direction>0?0:targets.length-1):(position+direction+targets.length)%targets.length;
   setActive(targets[next]);
 }
 useEffect(()=>{
   if(active===null)return;
   const row=tableRef.current?.querySelector('[data-row-index="'+active+'"]');
   if(row)row.scrollIntoView({block:"nearest",inline:"nearest"});
 },[active,changedOnly]);
 function marked(text:string|null){
   if(text===null)return "";
   if(!term)return text;
   const at=text.toLowerCase().indexOf(term);
   if(at<0)return text;
   return <>{text.slice(0,at)}<mark>{text.slice(at,at+term.length)}</mark>{text.slice(at+term.length)}</>;
 }
 if(d.load_error)return <p role="alert">{d.load_error}</p>;
 if(!c)return <><h3>Source (untrusted text)</h3>{d.parent_source_diff?.error&&<p className="hint">{d.parent_source_diff.error}</p>}{d.parent_source_diff?.diff?<pre className="source-view">{clean(d.parent_source_diff.diff)}</pre>:<pre className="source-view">{clean(d.code||"")||"Source unavailable"}</pre>}</>;
 const changed=indexed.filter(r=>r.kind!=="equal");
 const added=changed.filter(r=>r.child_line!==null).length,removed=changed.filter(r=>r.parent_line!==null).length;
 return <section className="structural-diff ide-code" data-testid="structural-comparison">
  <div className="ide-section-title"><strong>Recorded parent / child source changes</strong><span>{c.rows_truncated?"Bounded preview":"Recorded comparison"}</span></div>
  <div className="ide-diff-toolbar"><span data-testid="structural-classification">{classify[c.classification||""]||c.reason||"Comparison unavailable"}</span><label><input type="checkbox" checked={changedOnly} onChange={e=>{setChangedOnly(e.target.checked);setActive(null);}}/> Changes only</label></div>
  <div className="ide-diff-summary" data-testid="diff-summary"><span className="diff-removed-count">−{removed} parent lines</span><span className="diff-added-count">+{added} child lines</span><span>{blocks.length} change blocks{c.rows_truncated?" in preview":""}</span></div>
  <div className="ide-diff-navigation">
   <label className="ide-search">Find in visible source<input type="search" value={query} placeholder="Function, variable, expression…" onChange={e=>{setQuery(e.target.value);setActive(null);}} onKeyDown={e=>{if(e.key==="Enter"){e.preventDefault();go(e.shiftKey?-1:1);}}}/></label>
   <div className="ide-diff-buttons"><button type="button" className="secondary" aria-label="Previous change or match" disabled={!targets.length} onClick={()=>go(-1)}>↑ Previous</button><button type="button" className="secondary" aria-label="Next change or match" disabled={!targets.length} onClick={()=>go(1)}>Next ↓</button><span className="mono hint" data-testid="diff-position" aria-live="polite">{position<0?"—":position+1} / {targets.length} {term?"matches":"blocks"}</span></div>
  </div>
  {term&&!matches.length&&<p className="hint">No matching lines in the visible comparison. {changedOnly?"Turn off Changes only to search unchanged lines.":""}</p>}
  <div className="structural-diff-scroll" ref={tableRef}><table><colgroup><col className="ide-ln"/><col/><col className="ide-ln"/><col/></colgroup><thead><tr><th colSpan={2}>Parent · {d.parent_id?.slice(0,8)||"—"}</th><th colSpan={2}>Child · {d.program_id.slice(0,8)}</th></tr></thead><tbody>{visible.map(r=><tr key={r.index} data-testid="structural-diff-row" data-row-index={r.index} data-active={active===r.index?"true":"false"} className={active===r.index?"ide-active-row":""}><td className="line-number">{r.parent_line??""}</td><td className={r.kind==="equal"||r.parent_text===null?"":"structural-removed"}><code>{marked(r.parent_text)}</code></td><td className="line-number">{r.child_line??""}</td><td className={r.kind==="equal"||r.child_text===null?"":"structural-added"}><code>{marked(r.child_text)}</code></td></tr>)}</tbody></table></div>
  {!rows.length&&<p className="hint">No comparison rows available.</p>}
  {c.rows_truncated&&<p className="hint">Comparison truncated; counts and search cover the displayed preview only. See archived source in inspector.</p>}
  <p data-testid="structural-performance" className="hint">Performance evidence: {d.recorded_objective_improvement?.status||"unknown"}. {d.recorded_objective_improvement?.note}</p>
  <p className="hint">{c.note}</p>
  {c.parent_outline&&c.child_outline&&<details><summary>Static syntax trees (bounded outline)</summary><Trees comparison={c}/></details>}
 </section>;
}
function Trees({comparison:c}:{comparison:Comparison}){
 return <div className="structural-trees">{[c.parent_outline,c.child_outline].map((o,i)=><div key={i}><h4>{i===0?"Parent":"Child"}</h4>{o?.nodes.map((n,j)=><div className="mono" key={j} style={{paddingLeft:Math.min(n.depth,16)*8}}>{n.label} {n.line==null?"":"· L"+n.line}</div>)}{o?.truncated&&<p>Outline truncated</p>}</div>)}</div>;
}

export function LineageWorkspace(){
 const [programs,setPrograms]=useState<Program[]>([]);
 const [graph,setGraph]=useState<Graph|null>(null);
 const [selected,setSelected]=useState<Detail|null>(null);
 const [runFilter,setRunFilter]=useState(DEFAULT_RUN);
 const [evalFilter,setEvalFilter]=useState("");
 const [meta,setMeta]=useState<Inventory|null>(null);
 const [error,setError]=useState("");
 const [loading,setLoading]=useState(true);
 const [detailLoading,setDetailLoading]=useState(false);
 const [view,setView]=useState<"source"|"ast"|"attempts">("source");
 const [evidence,setEvidence]=useState<"evaluation"|"provenance"|"structure">("evaluation");
 const [left,setLeft]=useState(235),[right,setRight]=useState(255);
 const [focus,setFocus]=useState(false);
 const [explorerQuery,setExplorerQuery]=useState("");
 const listRequest=useRef<AbortController|null>(null),detailRequest=useRef<AbortController|null>(null);
 const activeSnapshot=useRef<Inventory|null>(null);
 const inspectionRef=useRef<HTMLDivElement|null>(null);
 async function loadProgram(p:Program, snapshot=activeSnapshot.current){
   if(!snapshot||!snapshot.programs.some(q=>key(q)===key(p))){setError("Program outside current snapshot; refresh or change filters.");return;}
   detailRequest.current?.abort();const c=new AbortController();detailRequest.current=c;
   setSelected(null);setDetailLoading(true);setView("source");setError("");
   try{const query=new URLSearchParams({run:p.run,snapshot_id:snapshot.snapshot_id,snapshot_scope:snapshot.snapshot_scope});const r=await fetch("/api/lineage/programs/"+encodeURIComponent(p.program_id)+"?"+query,{signal:c.signal});if(r.status===409)throw new Error("Archive changed; apply filters to refresh.");if(!r.ok)throw new Error("Program not available");const d=await r.json() as Detail;if(!c.signal.aborted){if(key(d)!==key(p)||d.snapshot_id!==snapshot.snapshot_id)throw new Error("Program or snapshot identity mismatch");setSelected(d);}}
   catch(e){if(!c.signal.aborted)setError(String(e));}
   finally{if(!c.signal.aborted)setDetailLoading(false);}
 }
 async function refresh(scope=runFilter, status=evalFilter, target?:string, expected?:string){
   listRequest.current?.abort();detailRequest.current?.abort();const c=new AbortController();listRequest.current=c;
   activeSnapshot.current=null;setSelected(null);setPrograms([]);setGraph(null);setLoading(true);setDetailLoading(false);setError("");
   const q=new URLSearchParams();if(scope)q.set("run",scope);if(status)q.set("evaluation_status",status);
   try{const r=await fetch("/api/lineage/snapshot?"+q,{signal:c.signal});if(!r.ok)throw new Error("Archive request failed");const {inventory:inv,graph:g}=await r.json() as {inventory:Inventory;graph:Graph};if(c.signal.aborted)return;if(inv.snapshot_id!==g.snapshot_id||expected&&inv.snapshot_id!==expected)throw new Error("Archive changed; refresh historical evidence.");activeSnapshot.current=inv;setMeta(inv);setPrograms(inv.programs);setGraph(g);
     const sorted=[...inv.programs].sort((p,q)=>(p.iteration_found??Infinity)-(q.iteration_found??Infinity)||key(p).localeCompare(key(q)));
     const first=target?sorted.find(p=>p.program_id===target&&p.run===scope):sorted.find(p=>p.run===DEFAULT_RUN&&p.parent_id&&!p.conflicts)||sorted[0];if(first)void loadProgram(first,inv);else if(target)throw new Error("Recorded candidate not in refreshed archive");
   }catch(e){if(!c.signal.aborted)setError(String(e));}
   finally{if(!c.signal.aborted)setLoading(false);}
 }
 useEffect(()=>{void refresh();return()=>{listRequest.current?.abort();detailRequest.current?.abort();};},[]);
 const c=selected?.structural_comparison;
 const explorerTerm=explorerQuery.trim().toLowerCase();
 const visiblePrograms=programs.filter(p=>!explorerTerm||[p.program_id,p.run,runName(p.run),p.evaluation_status||"",String(p.iteration_found??"")].some(v=>v.toLowerCase().includes(explorerTerm)));
 return <div className="workspace-stack structural-ide" data-testid="structural-ide">
  <div className="ide-intro"><div><h1>Structural learning laboratory</h1><p>Observe how computational programs change. Recorded evaluation is not proof of learning.</p></div><span className="chip warn">READ ONLY · HOLD</span><details><summary>Research scope</summary><ExperimentNarrative question="What recorded structural and evaluation changes occurred across historical executable program artifacts?" computing="Static inspection only; no archived code execution." observe="Native ancestry, source differences, and recorded evidence." supports="Historical observations within each benchmark." unknown="Independent evaluation validity and successful structural learning."/></details></div>
  {!focus&&<RobotLaboratory programs={programs} selected={selected} loading={loading||detailLoading} snapshotId={meta?.snapshot_id} onSelect={p=>void loadProgram(p)} onInspect={()=>{setView("source");inspectionRef.current?.scrollIntoView({block:"start"});}}/>}
  <div ref={inspectionRef} className={"lineage-workspace ide-grid"+(focus?" ide-focus":"")} style={{"--ide-left":left+"px","--ide-right":right+"px"} as CSSProperties}>
   <Ancestry programs={programs} graph={graph} selected={selected} onSelect={p=>void loadProgram(p)}/>
   <aside className="panel left ide-explorer">
    <h2>Program lineage</h2><p className="hint">Archived source is never executed.</p>
    <label className="field">Run filter<select value={runFilter} onChange={e=>setRunFilter(e.target.value)}><option value="">All archived runs</option>{(meta?.available_runs||[DEFAULT_RUN]).map(r=><option key={r} value={r}>{runName(r)}</option>)}</select></label>
    <label className="field">Evaluation status<select value={evalFilter} onChange={e=>setEvalFilter(e.target.value)}>{["","successful","failed","partial","unknown","not_evaluated"].map(s=><option key={s} value={s}>{s||"All"}</option>)}</select></label>
    <button onClick={()=>void refresh()}>Apply filters</button>
    {error&&<p role="alert" className="error-banner">{error}</p>}
    {loading&&<p className="hint">Reading archive…</p>}
    <div className="ide-counts"><strong>{programs.length}</strong> shown · {meta?.unique_program_count??"—"} unique in scope</div><p className="hint mono" data-testid="archive-snapshot">Snapshot {meta?.snapshot_id.slice(0,12)||"—"}</p>
    <label className="field ide-explorer-search">Find program<input type="search" value={explorerQuery} onChange={e=>setExplorerQuery(e.target.value)} placeholder="ID, iteration, status…"/></label>
    {explorerTerm&&<p className="hint" data-testid="explorer-matches">{visiblePrograms.length} of {programs.length} in snapshot</p>}
    <ul className="evo-list">{visiblePrograms.map(p=><li key={key(p)}><button type="button" className={"secondary ide-program "+(selected&&key(selected)===key(p)?"selected":"")} onClick={()=>void loadProgram(p)}><strong>{p.program_id.slice(0,8)}…</strong><small>Iteration {p.iteration_found??"—"} · {p.evaluation_status}</small><small>{runName(p.run)}</small>{p.conflicts&&<small>Conflicting evidence</small>}</button></li>)}</ul>
    <details><summary>Archive counts and layout</summary><p>Observations: {meta?.observation_count??"—"} · repeated identities: {meta?.repeated_checkpoint_membership_count??"—"}</p><label>Explorer width<input type="range" min="180" max="300" value={left} onChange={e=>setLeft(Number(e.target.value))}/></label><label>Inspector width<input type="range" min="200" max="340" value={right} onChange={e=>setRight(Number(e.target.value))}/></label></details>
   </aside>
   <section className="lineage-main ide-editor">
    <nav className="analysis-surface-nav lineage-center-nav" aria-label="Lineage research views">
      <button type="button" className={view==="source"?"active":"secondary"} data-testid="lineage-source-tab" onClick={()=>setView("source")}>Program changes</button>
      <button type="button" className={view==="ast"?"active":"secondary"} data-testid="lineage-ast-tab" onClick={()=>setView("ast")}>Syntax structure</button>
      <button type="button" className={view==="attempts"?"active":"secondary"} data-testid="lineage-attempts-tab" onClick={()=>setView("attempts")}>Historical attempts</button>
      <button type="button" className="secondary ide-focus-button" data-testid="ide-focus" aria-pressed={focus} onClick={()=>setFocus(v=>!v)}>{focus?"Restore panels":"Focus code"}</button>
    </nav>
    {selected&&view!=="attempts"&&<div className="ide-selection" data-testid="ide-selection"><span>{runName(selected.run)}</span><span>Iteration {selected.iteration_found??"unknown"}</span><span className="mono">{selected.program_id.slice(0,8)}</span><strong className={"ide-status "+(selected.evaluation_status||"unknown")}>{selected.evaluation_status||"unknown"}</strong></div>}
    {view==="attempts"?<HistoricalAttempts onSelect={(run,program_id,snapshot)=>{setRunFilter(run);setEvalFilter("");void refresh(run,"",program_id,snapshot);}}/>:detailLoading?<p>Reading recorded source…</p>:!selected?<p className="hint">Select an archived program. No generated source is executed.</p>:view==="source"?<SourceComparison key={key(selected)} d={selected}/>:<section data-testid="ide-ast"><h3>Static syntax structure</h3><p className="hint">Parsed syntax, not semantic equivalence or a measure of intelligence.</p>{c?.parent_outline&&c.child_outline?<Trees comparison={c}/>:<p>Parent/child AST evidence unavailable.</p>}{c?.node_type_changes&&<table><thead><tr><th>Node type</th><th>Parent</th><th>Child</th></tr></thead><tbody>{c.node_type_changes.map(n=><tr key={n.node_type}><td>{n.node_type}</td><td>{n.parent_count}</td><td>{n.child_count}</td></tr>)}</tbody></table>}</section>}
   </section>
   <aside className="panel ide-inspector" data-testid="lineage-inspector"><h2>Scientific inspector</h2>
    {!selected?<p className="hint">No selected program.</p>:<>
      <SciSection title="Program identity"><SciRow label="Program" value={selected.program_id} mono/><SciRow label="Parent" value={selected.parent_id??"Root / no recorded parent"} mono/><SciRow label="Native iteration" value={selected.iteration_found}/><SciRow label="Generation" value={selected.generation}/><SciRow label="Run" value={runName(selected.run)}/></SciSection>
      <SciSection title="Scientific status"><SciRow label="Structure" value={classify[c?.classification||""]||"Comparison unavailable"}/><SciRow label="Parse" value={selected.parse_status}/><SciRow label="Recorded evaluation" value={selected.evaluation_status}/><SciRow label="Performance evidence" value={selected.recorded_objective_improvement?.status}/><SciRow label="Independent scalar check" value={selected.scalar_verification?.status}/><SciRow label="Execution reproduction" value="Not established"/><SciRow label="Source executed" value={selected.source_executed===false?"No": "Unconfirmed"}/></SciSection>
      <ResearchAssessment testId="lineage-representation-evidence"
        scope="Historical standalone mathematical program. Inert source and recorded evaluation only."
        identity={JSON.stringify([selected.run,selected.snapshot_id??null,selected.program_id,selected.code_sha256??null])}
        facets={[
          {label:"Program source",status:selected.conflicts?.length?"Conflicting":selected.code_sha256&&typeof selected.code==="string"?"Recorded":"Unavailable",detail:selected.code_sha256??"No source hash recorded"},
          {label:"Structural comparison",status:selected.conflicts?.length?"Conflicting":c?.status==="available"&&c.classification&&c.classification!=="parse_unavailable"&&c.classification!=="unavailable"?"Recorded":"Unavailable",detail:(classify[c?.classification||""]||c?.reason||"No usable parent comparison")+". Static syntax only."},
          {label:"Historical outcome",status:selected.conflicts?.length?"Conflicting":selected.evaluation_status&&selected.evaluation_status!=="unknown"&&selected.evaluation_status!=="not_evaluated"?"Recorded":"Unavailable",detail:(selected.evaluation_status||"Unknown")+"; "+(selected.recorded_objective_improvement?.status||"comparison unavailable")},
          {label:"Reported scalar point",status:selected.scalar_verification?.status==="consistent_with_reported_rounding"?"Independently checked":"Unavailable",detail:(selected.scalar_verification?.status||"No check available")+". Not reproduction of original execution."},
          {label:"Agent and collective outcome linkage",status:"Unavailable",detail:"No agent or collective trial is bound to this standalone mathematical program."},
          {label:"Structural learning",status:"Not established",detail:"Source variation and recorded metrics do not establish capability improvement."}
        ]}/>
      {selected.conflicts&&<p role="alert">Conflicting archive observations: {selected.conflicts.join(", ")}</p>}
      <details><summary>Source (untrusted text)</summary><pre className="source-view">{clean(selected.code||"")||"Unavailable"}</pre></details>
      <details><summary>Raw evidence metadata</summary><pre className="mini">{JSON.stringify({program_id:selected.program_id,run:selected.run,source_executed:selected.source_executed,code_sha256:selected.code_sha256,artifact_sha256:selected.artifact_sha256,structural_analysis:selected.structural_analysis},null,2)}</pre></details>
    </>}
   </aside>
   <section className="ide-evidence" data-testid="ide-evidence">
    <nav className="analysis-surface-nav" aria-label="Scientific evidence views">{(["evaluation","provenance","structure"] as const).map(v=><button key={v} className={evidence===v?"active":"secondary"} data-testid={"ide-evidence-"+v} onClick={()=>setEvidence(v)}>{v==="evaluation"?"Recorded evaluation":v==="provenance"?"Provenance":"Structural measurements"}</button>)}</nav>
    {!selected?<p className="hint">Select a program to examine recorded evidence.</p>:evidence==="evaluation"?<div className="ide-evidence-content"><div><strong>{selected.evaluation_status||"Unknown"}</strong><p className="hint">{selected.recorded_objective_improvement?.note||"No comparable improvement established."}</p></div><div data-testid="scalar-evidence"><strong>Independent scalar check</strong><p>{selected.scalar_verification?.status||"Unavailable"}</p>{selected.scalar_verification?.independent_objective!==undefined&&<><div>Reported objective: {selected.scalar_verification.recorded_objective}</div><div>Calculated at rounded point: {selected.scalar_verification.independent_objective.toFixed(10)}</div><div>Absolute difference: {selected.scalar_verification.absolute_discrepancy?.toExponential(4)}</div><div>Rounding bound: {selected.scalar_verification.rounding_bound?.toExponential(4)}</div></>}<p className="hint">Combined score and original execution not reproduced.</p></div><div><strong>Recorded metrics</strong>{Object.entries(selected.metrics||{}).map(([k,v])=><div key={k} className="ide-metric"><span>{k}</span><span>{display(v)}</span></div>)}{!Object.keys(selected.metrics||{}).length&&<p>Unavailable</p>}</div><div><strong>Checkpoint observations</strong><p>{selected.checkpoint_membership?.length??0} recorded memberships</p><p className="hint">Repeated membership is not a new learning event.</p></div></div>:evidence==="provenance"?<div className="ide-evidence-content"><div><strong>Source SHA-256</strong><p className="mono">{selected.code_sha256||"Unavailable"}</p></div><div><strong>Artifact SHA-256</strong><p className="mono">{selected.artifact_sha256||"Unavailable"}</p></div><div data-testid="evaluator-provenance"><strong>Recorded evaluator provenance</strong><p>{selected.evaluator_provenance?.recorded_evaluator_path||"Unavailable"}</p><p className="mono">{selected.evaluator_provenance?.recorded_openevolve_revision||"Revision unavailable"}</p><p>{selected.evaluator_provenance?.recorded_model||"Model unavailable"}</p><p className="hint">Exact executed evaluator bytes and full environment not established.</p><details><summary>Provenance source hashes</summary>{selected.evaluator_provenance?.sources?.map(s=><p key={s.path} className="mono">{s.path}: {s.sha256||s.status}</p>)}</details></div></div>:<div className="ide-evidence-content">{Object.entries(selected.structural_analysis||{}).filter(([k])=>["function_count","branch_count","loop_count","ast_node_count","source_length_chars"].includes(k)).map(([k,v])=><div key={k}><small>{k.replaceAll("_"," ")}</small><p>{display(v)}</p></div>)}</div>}
   </section>
  </div>
 </div>;
}
