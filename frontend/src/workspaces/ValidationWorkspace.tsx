import { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";

type Metric = "mean_absolute_error"|"group_absolute_error"|"disagreement";
type Summary = {n:number;mean:number;median:number;q25:number;q75:number;min:number;max:number};
type Group = {schedule:string;condition:string;verified_trials:number;expected_trials:number;initial:Record<Metric,Summary>|null;final:Record<Metric,Summary>|null;counterexample_seeds:number[]};
type TrialIndex = {schedule:string;condition:string;seed:number;status:string;counterexample:boolean|null};
type Frame = {round:number;public_clue:number|null;beliefs:number[];mean_absolute_error:number;group_absolute_error:number;disagreement:number};
type Trial = TrialIndex & {truth?:number;frames?:Frame[];verification?:{verified:boolean;checks:number;max_abs_error:number;issues:string[]};error?:string};
type Report = {report_id:string;protocol_id:string;content_sha256:string;expected_trials:number;verified_trials:number;recorded_agent_states:number;numerical_checks:number;maximum_abs_recomputation_error:number|null;elapsed_seconds:number;schedules:Record<string,string[]>;summaries:Group[];trial_index:TrialIndex[];limitations:string[];metric_definitions:Record<string,string>;archive_check:string;authenticity:string;provenance:Record<string,unknown>;verification_layers?:{recorded_at_capture:string;archive_inspection_now:string;still_unverified:string}};
const endpoint="/api/collective/validation/reports";
const fmt=(v:number|null|undefined)=>v==null?"—":v.toFixed(3);
const title=(v:string)=>({homogeneous:"Homogeneous",diverse_rules:"Diverse rules",diverse_quality:"Mixed observation quality",discussion_only:"Discussion only",three_public_observations:"Three public observations"}[v]||v);
async function get<T>(url:string,signal:AbortSignal):Promise<T>{const r=await fetch(url,{signal});if(!r.ok)throw new Error(await r.text());return r.json();}
export function ValidationWorkspace(){
 const [inventory,setInventory]=useState<string[]|null>(null);
 const [truncated,setTruncated]=useState(false);
 const [reportId,setReportId]=useState("");
 const [report,setReport]=useState<Report|null>(null);
 const [selection,setSelection]=useState<TrialIndex|null>(null);
 const [trial,setTrial]=useState<Trial|null>(null);
 const [round,setRound]=useState(0);
 const [error,setError]=useState("");
 const [trialError,setTrialError]=useState("");
 const [refresh,setRefresh]=useState(0);
 useEffect(()=>{const c=new AbortController();setInventory(null);setError("");get<{items:{report_id:string}[];truncated:boolean}>(endpoint,c.signal).then(r=>{if(c.signal.aborted)return;setInventory(r.items.map(x=>x.report_id));setTruncated(r.truncated);setReportId(id=>r.items.some(x=>x.report_id===id)?id:r.items[0]?.report_id||"");}).catch(e=>{if(!c.signal.aborted)setError(String(e));});return()=>c.abort();},[refresh]);
 useEffect(()=>{const c=new AbortController();setReport(null);setTrial(null);setSelection(null);setError("");if(reportId)get<Report>(endpoint+"/"+encodeURIComponent(reportId),c.signal).then(r=>{if(!c.signal.aborted)setReport(r);}).catch(e=>{if(!c.signal.aborted)setError(String(e));});return()=>c.abort();},[reportId,refresh]);
 useEffect(()=>{const c=new AbortController();setTrial(null);setRound(0);setTrialError("");if(selection&&reportId){const q=new URLSearchParams({schedule:selection.schedule,condition:selection.condition,seed:String(selection.seed)});get<Trial>(endpoint+"/"+encodeURIComponent(reportId)+"/trial?"+q,c.signal).then(r=>{if(!c.signal.aborted)setTrial(r);}).catch(e=>{if(!c.signal.aborted)setTrialError(String(e));});}return()=>c.abort();},[selection,reportId]);
 const frame=trial?.frames?.[round];
 const active=report?.report_id===reportId?report:null;
 function choose(s:Group,seed:number){setSelection(active?.trial_index.find(t=>t.schedule===s.schedule&&t.condition===s.condition&&t.seed===seed)||null);}
 return <section className="validation-workspace" data-testid="validation-workspace">
 <h2>Recorded collective validation evidence</h2>
 <p className="hint">Read-only archive of the fixed abstract estimation protocol. Selecting reports and observations does not run a simulation.</p>
 <div className="validation-controls"><button className="secondary" onClick={()=>setRefresh(v=>v+1)}>Refresh reports</button>{inventory&&inventory.length>0&&<label>Recorded report <select data-testid="validation-report-select" value={reportId} onChange={e=>{setReport(null);setSelection(null);setTrial(null);setReportId(e.target.value);}}>{inventory.map(id=><option key={id} value={id}>{id}</option>)}</select></label>}</div>
 {error&&<p role="alert" className="error-banner">{error}</p>}
 {truncated&&<p className="hint">Inventory limited to the first 100 report IDs.</p>}
 {inventory===null&&!error&&<p>Loading archive…</p>}
 {inventory?.length===0&&<div data-testid="validation-empty"><p>No recorded validation reports found on this machine.</p><p>Generate the fixed protocol explicitly in your repository terminal, or place the original CI JSON report in the archive directory.</p><pre>PYTHONPATH=src python -m evostrategy.studio.collective_validation</pre><p className="hint">Archive: artifacts/studio/collective-validation/</p></div>}
 {active&&<>
 <div className="collective-metrics" data-testid="validation-totals">{[["Verified at recording",active.verified_trials+" / "+active.expected_trials],["Recorded agent states",active.recorded_agent_states.toLocaleString()],["Recorded numeric checks",active.numerical_checks.toLocaleString()],["Max discrepancy",active.maximum_abs_recomputation_error?.toExponential(3)??"—"]].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
 <div className="validation-card" data-testid="validation-layers">
  <h3>Verification layers</h3>
  <p><strong>1. Recorded when captured:</strong> {active.verification_layers?.recorded_at_capture ?? "Per-trial verification objects written when the protocol originally ran."}</p>
  <p><strong>2. Checked while loading this archive:</strong> {active.verification_layers?.archive_inspection_now ?? active.archive_check}</p>
  <p><strong>3. Still unverified:</strong> {active.verification_layers?.still_unverified ?? "Historical authenticity of the original execution environment; empirical validity for real populations."}</p>
  <p className="hint" data-testid="validation-check">{active.archive_check}. {active.authenticity}. Archive inspection does not re-run the collective simulation.</p>
 </div>
 <div className="validation-card"><h3>Measured results</h3><p>Final group-level means across verified seeded trials. Error and disagreement are separate dimensionless quantities, not a composite score.</p>
 <ReactECharts notMerge style={{height:300}} option={{tooltip:{trigger:"axis"},legend:{textStyle:{color:"#9db2c6"}},grid:{left:60,right:20,bottom:80},xAxis:{type:"category",data:active.summaries.map(s=>title(s.schedule)+"\n"+title(s.condition)),axisLabel:{interval:0,rotate:20,color:"#9db2c6",fontSize:10}},yAxis:{type:"value"},series:[{name:"Group absolute error",type:"bar",data:active.summaries.map(s=>s.final?.group_absolute_error.mean??null)},{name:"Disagreement",type:"bar",data:active.summaries.map(s=>s.final?.disagreement.mean??null)}]}}/>
 <div className="campaign-table"><table><thead><tr><th>Protocol</th><th>Condition</th><th>Verified</th><th>Mean agent error</th><th>Group error</th><th>Disagreement</th><th>Agreement without accuracy</th></tr></thead><tbody>{active.summaries.map(s=><tr key={s.schedule+s.condition}><td>{title(s.schedule)}</td><td>{title(s.condition)}</td><td>{s.verified_trials}/{s.expected_trials}</td><td>{fmt(s.final?.mean_absolute_error.mean)}</td><td>{fmt(s.final?.group_absolute_error.mean)}</td><td>{fmt(s.final?.disagreement.mean)}</td><td>{s.counterexample_seeds.length}/{s.verified_trials}</td></tr>)}</tbody></table></div></div>
 <div className="validation-card"><h3>Scientific explanation: agreement is not accuracy</h3><p>Group error measures the distance of the average belief from the synthetic reference. Disagreement measures the spread of beliefs. They can change in different directions.</p><p>In the homogeneous discussion-only model, the average of neighbor means equals the group mean on the symmetric ring. The fixed update gives the group mean at the next round as 0.85 times its current mean plus 0.15 times the mean of private observations. Since initial beliefs equal private observations, the mean is conserved. This is an analytical property of the specified model, not a claim about real populations.</p>
 <p>Recorded cases below have lower final disagreement and higher final group error than their initial observations (tolerance 1e-10).</p>
 <div className="validation-examples">{active.summaries.map(s=><div key={s.schedule+s.condition}><strong>{title(s.schedule)} · {title(s.condition)}</strong><p>{s.counterexample_seeds.length?s.counterexample_seeds.map(seed=><button className="secondary" data-testid="validation-counterexample" key={seed} onClick={()=>choose(s,seed)}>Seed {seed}</button>):"No recorded cases."}</p></div>)}</div></div>
 <div className="validation-card"><h3>Inspect any recorded trial</h3><label>Trial identity <select data-testid="validation-trial-select" value={selection?selection.schedule+"|"+selection.condition+"|"+selection.seed:""} onChange={e=>setSelection(active.trial_index.find(t=>t.schedule+"|"+t.condition+"|"+t.seed===e.target.value)||null)}><option value="">Select a trial</option>{active.trial_index.map(t=><option key={t.schedule+t.condition+t.seed} value={t.schedule+"|"+t.condition+"|"+t.seed}>{title(t.schedule)} / {title(t.condition)} / seed {t.seed} / {t.status}</option>)}</select></label>
 {trialError&&<p role="alert">{trialError}</p>}
 {selection&&!trial&&!trialError&&<p>Loading recorded trial…</p>}
 {trial&&<div data-testid="validation-trial"><h4>{title(trial.schedule)} · {title(trial.condition)} · seed {trial.seed}</h4><p>Recorded status: {trial.status}</p>{trial.status!=="verified"?<p>{trial.error||trial.verification?.issues.join("; ")||"No verified observation display available."}</p>:<>
 <ReactECharts notMerge style={{height:240}} option={{tooltip:{trigger:"axis"},legend:{textStyle:{color:"#9db2c6"}},xAxis:{type:"category",data:trial.frames?.map(f=>String(f.round))},yAxis:{type:"value"},series:[{name:"Group absolute error",type:"line",data:trial.frames?.map(f=>f.group_absolute_error)},{name:"Disagreement",type:"line",data:trial.frames?.map(f=>f.disagreement)}]}}/>
 <label>Recorded round {round}<input data-testid="validation-round" type="range" min={0} max={(trial.frames?.length||1)-1} value={round} onChange={e=>setRound(Number(e.target.value))}/></label>
 {frame&&<div data-testid="validation-frame"><p>Round {frame.round} · reference {fmt(trial.truth)} · group error {fmt(frame.group_absolute_error)} · disagreement {fmt(frame.disagreement)} · new public observation {fmt(frame.public_clue)}</p><div className="validation-beliefs">{frame.beliefs.map((b,i)=><div key={i}>A{String(i+1).padStart(2,"0")} <strong>{fmt(b)}</strong></div>)}</div></div>}
 </>}</div>}</div>
 <div className="validation-card"><h3>Protocol, provenance and limitations</h3><p>{active.protocol_id}</p><p className="mono">Report: {active.report_id}<br/>SHA-256: {active.content_sha256}</p><p>Source revision: {String(active.provenance.source_revision??"unknown")} · Python {String(active.provenance.python??"unknown")}</p>
 {Object.entries(active.metric_definitions).map(([k,v])=><p key={k}><strong>{k}</strong>: {v}</p>)}
 {active.limitations.map((x,i)=><p className="hint" key={i}>{x}</p>)}
 <a className="validation-download" href={endpoint+"/"+encodeURIComponent(active.report_id)+"/download"} data-testid="validation-download">Download original sealed JSON report</a></div>
 </>}
 </section>;
}
