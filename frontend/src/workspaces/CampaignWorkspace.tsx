import {useEffect,useState} from "react";
import ReactECharts from "echarts-for-react";

type Row={seed:number;status:string;value?:number;nfev?:number;converged?:boolean;experiment_id?:string;experiment_sha256?:string;error?:string;termination_reason?:string;verification?:{status:string;max_abs_error:number};provenance?:{source_revision?:string;working_tree_clean?:boolean}};
type Summary={n:number;median:number;q25:number;q75:number;iqr:number};
type Report={manifest:{campaign_id:string;question:string;hypothesis:string;content_sha256:string;seeds:number[];evaluation_budget_upper_bound:number;objective_formula:string;config:Record<string,unknown>};execution_state:string;trials:Row[];counts:Record<string,number>;statistics:{objective:Summary|null;nfev:Summary|null;total_nfev_verified:number;convergence_fraction:number|null;uncertainty_note:string;dispersion_by_native_iteration:Array<{iteration:number;median:number;n:number}>};reference?:{value:number;n_per_axis:number;global_optimum_proven:boolean};limitations:string[];computational_accounting?:{solver_budget_upper_bound:number;verified_solver_evaluations:number;reference_evaluations_this_execution:number|null;scalar_checks_this_inspection:number;note:string}};
const fmt=(n:number|undefined|null)=>n==null?"—":n.toPrecision(6);
async function request(url:string,body?:unknown){const res=await fetch(url,body===undefined?undefined:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});if(!res.ok)throw new Error(await res.text());return res.json();}
export function CampaignWorkspace(){
 const [items,setItems]=useState<Array<{campaign_id:string;question?:string;error?:string}>>([]);
 const [report,setReport]=useState<Report|null>(null);
 const [question,setQuestion]=useState("How variable is final objective quality under a fixed evaluation budget?");
 const [hypothesis,setHypothesis]=useState("Final objective values differ across predefined seeds.");
 const [seedText,setSeedText]=useState("42,43,44,45,46,47,48,49,50,51");
 const [iterations,setIterations]=useState(10);
 const [popsize,setPopsize]=useState(12);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const refresh=async()=>setItems((await request("/api/campaigns")).items);
 useEffect(()=>{void refresh().catch(e=>setError(String(e)));},[]);
 async function perform(fn:()=>Promise<void>){setBusy(true);setError("");try{await fn();}catch(e){setError(String(e));}finally{setBusy(false);}}
 async function create(){await perform(async()=>{const seeds=seedText.split(",").map(s=>s.trim());if(seeds.some(s=>!/^\d+$/.test(s)))throw new Error("Enter comma-separated integer seeds.");const m=await request("/api/campaigns",{question,hypothesis,seeds:seeds.map(Number),maxiter:iterations,popsize});setReport(await request("/api/campaigns/"+m.campaign_id));await refresh();});}
 function download(){if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="campaign-"+report.manifest.campaign_id+".json";a.click();URL.revokeObjectURL(url);}
 return <section className="campaign-workspace" data-testid="campaign-workspace">
 <div className="collective-intro"><h1>Scientific campaigns</h1><p>Declare a fixed protocol, then explicitly execute independent scalar mathematical experiments. Reading records never launches the solver.</p></div>
 {error&&<div role="alert" className="error-banner">{error}</div>}
 <div className="campaign-grid">
 <aside className="panel campaign-form"><h2>Protocol</h2>
 <label>Research question<textarea value={question} onChange={e=>setQuestion(e.target.value)}/></label>
 <label>Hypothesis<textarea value={hypothesis} onChange={e=>setHypothesis(e.target.value)}/></label>
 <label>Predefined seeds<input value={seedText} onChange={e=>setSeedText(e.target.value)}/></label>
 <label>Iterations<input type="number" min={1} max={40} value={iterations} onChange={e=>setIterations(Number(e.target.value))}/></label>
 <label>Population multiplier<input type="number" min={5} max={15} value={popsize} onChange={e=>setPopsize(Number(e.target.value))}/></label>
 <button disabled={busy} data-testid="campaign-create" onClick={()=>void create()}>Seal protocol</button>
 <h3>Recorded campaigns</h3>{items.map(i=><button className="secondary" key={i.campaign_id} disabled={busy||!!i.error} onClick={()=>void perform(async()=>setReport(await request("/api/campaigns/"+i.campaign_id)))}>{i.question||i.error} · {i.campaign_id.slice(0,8)}</button>)}</aside>
 <main className="campaign-results">{!report?<p>Select or create a protocol.</p>:<>
 <h2>{report.manifest.question}</h2><p>{report.manifest.hypothesis}</p>
 <p className="hint">Protocol {report.manifest.campaign_id} · solver evaluation budget ≤ {report.manifest.evaluation_budget_upper_bound} objective evaluations</p>
 <p data-testid="campaign-state">{report.execution_state}</p>
 <button disabled={busy||report.execution_state!=="planned"} data-testid="campaign-execute" onClick={()=>void perform(async()=>setReport(await request("/api/campaigns/"+report.manifest.campaign_id+"/execute",{})))}>Execute sealed campaign</button>{" "}
 <button className="secondary" disabled={busy} onClick={()=>void perform(async()=>setReport(await request("/api/campaigns/"+report.manifest.campaign_id)))}>Refresh evidence</button>{" "}
 <button className="secondary" data-testid="campaign-export" onClick={download}>Export research report (JSON)</button>
 <div className="collective-metrics">{[["Completed",report.counts.completed],["Missing",report.counts.missing],["Failed / invalid",report.counts.failed+report.counts.invalid_evidence],["Median f",fmt(report.statistics.objective?.median)],["Verified evaluations",report.statistics.total_nfev_verified]].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
 <ReactECharts notMerge style={{height:260}} option={{title:{text:"Final objective by seed (lower is better)",textStyle:{color:"#9db2c6",fontSize:12}},tooltip:{},xAxis:{type:"category",data:report.trials.map(r=>String(r.seed))},yAxis:{type:"value",scale:true},series:[{type:"scatter",data:report.trials.map(r=>r.value??null),symbolSize:10}]}}/>
 <ReactECharts notMerge style={{height:220}} option={{title:{text:"Median population dispersion by recorded iteration",textStyle:{color:"#9db2c6",fontSize:12}},tooltip:{},xAxis:{type:"value",name:"iteration"},yAxis:{type:"value"},series:[{type:"line",data:report.statistics.dispersion_by_native_iteration.map(g=>[g.iteration,g.median]),connectNulls:false}]}}/>
 <div className="campaign-table"><table><thead><tr><th>Seed</th><th>Status</th><th>Objective</th><th>Evaluations</th><th>Verification / termination</th></tr></thead><tbody>{report.trials.map(r=><tr key={r.seed}><td>{r.seed}</td><td>{r.status}</td><td>{fmt(r.value)}</td><td>{r.nfev??"—"}</td><td>{r.error||[r.verification?.status,r.termination_reason].filter(Boolean).join(" · ")||"—"}</td></tr>)}</tbody></table></div>
 <p>Objective IQR: {fmt(report.statistics.objective?.iqr)} · Converged fraction: {fmt(report.statistics.convergence_fraction)} · Grid reference: {fmt(report.reference?.value)} (not a proven optimum)</p>
 <p className="hint">{report.statistics.uncertainty_note}</p>
 {report.computational_accounting&&<p data-testid="campaign-accounting">Reference evaluations this execution: {report.computational_accounting.reference_evaluations_this_execution??"—"} · Scalar checks this inspection: {report.computational_accounting.scalar_checks_this_inspection}. {report.computational_accounting.note}</p>}
 <details><summary>Protocol and evidence provenance</summary><p>Manifest SHA-256: <code>{report.manifest.content_sha256}</code></p><p>{report.manifest.objective_formula}</p>{report.trials.filter(r=>r.experiment_id).map(r=><p key={r.seed}>Seed {r.seed} · {r.experiment_id} · SHA-256 {r.experiment_sha256} · revision {r.provenance?.source_revision??"unknown"} · max objective error {fmt(r.verification?.max_abs_error)}</p>)}</details>
 {report.limitations.map(s=><p className="hint" key={s}>{s}</p>)}
 </>}</main></div></section>;
}
