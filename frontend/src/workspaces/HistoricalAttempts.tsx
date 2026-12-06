import {useEffect,useState} from "react";

type Attempt={iteration:number;kind:string;program_id:string|null;parent_id:string|null;reported_iteration_duration_s:number|null;tokens:{total:number;prompt:number;completion:number};line:number;evaluation_line:number|null;generation_error:string|null;evaluation_diagnostic:string|null;recorded_evaluation_status:string|null;checkpoint_status:string};
type History={snapshot_id?:string;run:string;status:string;attempts:Attempt[];issues:string[];log_path:string;log_sha256?:string;plan?:{attempt_count:number;first_iteration:number}|null;summed_attempt_tokens?:{total:number;prompt:number;completion:number};reported_token_summary?:{reported_calls:number;total:number;prompt:number;completion:number}|null;limitations?:string[]};
const runs=[{id:"openevolve_full_rewrite_run",label:"Full rewrite"},{id:"openevolve_diff_run",label:"Diff-based"}];
export function HistoricalAttempts({onSelect}:{onSelect:(run:string,id:string,snapshot:string)=>void}){
 const [run,setRun]=useState(runs[0].id);
 const [report,setReport]=useState<History|null>(null);
 const [error,setError]=useState("");
 useEffect(()=>{const c=new AbortController();setReport(null);setError("");fetch("/api/lineage/historical-attempts/"+encodeURIComponent(run),{signal:c.signal}).then(async r=>{if(!r.ok)throw new Error("Historical record unavailable");return await r.json() as History;}).then(r=>{if(!c.signal.aborted)setReport(r);}).catch(e=>{if(!c.signal.aborted)setError(String(e));});return()=>c.abort();},[run]);
 const active=report?.run===run?report:null;
 return <section className="validation-card historical-attempts" data-testid="historical-attempts">
 <h3>Historical mathematical attempts</h3><p className="hint">Recorded attempts, including those that produced no candidate file. Read-only original evidence; never executed.</p>
 <label>Mathematical run <select data-testid="historical-run" value={run} onChange={e=>setRun(e.target.value)}>{runs.map(r=><option value={r.id} key={r.id}>{r.label}</option>)}</select></label>
 {error&&<p role="alert">{error}</p>}
 {!active&&!error&&<p>Reading archived logs…</p>}
 {active&&<>
 <p data-testid="historical-status">Log reconciliation: {active.status}</p>
 {active.issues.map((x,i)=><p className="hint" key={i}>{x}</p>)}
 {active.status!=="unavailable"&&<>
 <div className="collective-metrics" data-testid="historical-totals">
 {[
 ["Observed attempts",String(active.attempts.length)+" / "+(active.plan?.attempt_count??"—")],
 ["Candidate files",String(active.attempts.filter(a=>a.kind==="candidate_recorded"&&a.checkpoint_status==="matched_identity").length)],
 ["No candidate",String(active.attempts.filter(a=>a.kind==="generation_failed").length)],
 ["Reported attempt tokens",active.summed_attempt_tokens?.total.toLocaleString()??"—"]
 ].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}
 </div>
 <div className="campaign-table"><table><thead><tr><th>Iteration</th><th>Observed outcome</th><th>Tokens (prompt / completion)</th><th>Reported iteration seconds</th><th>Log evidence</th></tr></thead><tbody>
 {active.attempts.map((a,i)=><tr key={i} data-testid="historical-attempt"><td>{a.iteration}</td><td>{a.kind==="generation_failed"?"No candidate generated":a.recorded_evaluation_status||"Evaluation unconfirmed"}<div className="hint">{a.generation_error||a.evaluation_diagnostic||""}</div>{a.program_id&&a.checkpoint_status==="matched_identity"&&active.status==="reconciled"&&active.snapshot_id&&<button className="secondary" onClick={()=>onSelect(run,a.program_id!,active.snapshot_id!)}>Inspect recorded source</button>}</td><td>{a.tokens.total.toLocaleString()} ({a.tokens.prompt}/{a.tokens.completion})</td><td>{a.reported_iteration_duration_s??"Not recorded"}</td><td>Line {a.line}{a.evaluation_line?"; evaluation "+a.evaluation_line:""}</td></tr>)}
 </tbody></table></div>
 <p className="hint">Recorded run token total: {active.reported_token_summary?.total.toLocaleString()??"Unavailable"}. Totals are not measured runtime or cost.</p>
 </>}
 <details><summary>Original log identity and limitations</summary><p className="mono">{active.log_path}</p><p className="mono">SHA-256: {active.log_sha256||"Unavailable"}</p>{active.limitations?.map((x,i)=><p className="hint" key={i}>{x}</p>)}</details>
 </>}
 </section>;
}
