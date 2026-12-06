import { useEffect, useRef, useState } from "react";
import ReactECharts from "echarts-for-react";

type Frame={sample:number;readings_c:number[];mean_c:number;mean_error_c:number};
type Trial={seed:number;condition:string;frames:Frame[]};
type Summary={condition:string;samples:number;sensor_readings:number;individual_rmse_c:number;mean_rmse_c:number;mean_bias_c:number};
type Report={report_id:string;protocol_id:string;content_sha256:string;reference_c:number;channels:string[];trials:Trial[];summaries:Summary[];conditions:{id:string;nominal_pairwise_correlation:number;theoretical_mean_rmse_c:number}[];verification:{verified:boolean;numerical_checks:number;max_abs_discrepancy:number;issues:string[];scope:string};limitations:string[]};
const fmt=(v:number)=>v.toFixed(3);
const label=(s:string)=>s==="independent"?"Independent noise":"Shared noise";
export function SensingWorkspace(){
 const [report,setReport]=useState<Report|null>(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [seed,setSeed]=useState(0);
 const [sample,setSample]=useState(0);
 const [condition,setCondition]=useState("independent");
 const controller=useRef<AbortController|null>(null);
 useEffect(()=>()=>controller.current?.abort(),[]);
 async function run(){
   if(controller.current)return;
   const c=new AbortController();controller.current=c;setBusy(true);setError("");setReport(null);
   try{const res=await fetch("/api/collective/sensing-benchmark",{method:"POST",signal:c.signal});if(!res.ok)throw new Error("Benchmark failed: "+res.status);const r:Report=await res.json();if(!c.signal.aborted){setReport(r);setSeed(0);setSample(0);setCondition("independent");}}
   catch(e){if(!c.signal.aborted)setError(String(e));}
   finally{controller.current=null;if(!c.signal.aborted)setBusy(false);}
 }
 function download(){if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download=report.report_id+".json";a.click();URL.revokeObjectURL(url);}
 const trial=report?.trials.find(t=>t.seed===seed&&t.condition===condition);
 const frame=trial?.frames[sample];
 return <section className="validation-workspace" data-testid="sensing-workspace">
  <h2>Stationary instrument benchmark</h2>
  <p className="hint">Offline, simulated measurements from eight stationary instruments, such as temperature sensors mounted on virtual robots. All observe the same constant synthetic reference. No robot motion, communication control, hardware or actuation.</p>
  <div className="validation-card"><h3>Research question</h3><p>When does combining measurements reduce error, and when does common-mode noise remain in the combined estimate? Each sensor has the same nominal noise standard deviation in both conditions. Only the assumed correlation differs.</p><button data-testid="sensing-run" disabled={busy} onClick={()=>void run()}>{busy?"Computing fixed benchmark…":"Run fixed sensing benchmark"}</button></div>
  {error&&<p role="alert" className="error-banner">{error}</p>}
  {!report&&!busy&&<p data-testid="sensing-empty">No recorded benchmark in this view. Run explicitly to generate synthetic measurements and sealed JSON evidence.</p>}
  {report&&<>
    <div className="collective-metrics" data-testid="sensing-totals">{[["Trials",String(report.trials.length)],["Sensor readings",String(report.summaries.reduce((a,b)=>a+b.sensor_readings,0))],["Numerical checks",String(report.verification.numerical_checks)],["Verification",report.verification.verified?"verified":"failed"]].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
    {!report.verification.verified&&<div role="alert" className="error-banner">{report.verification.issues.join("; ")}</div>}
    {report.verification.verified&&<>
      <div className="validation-card"><h3>Measured errors and analytical reference</h3>
      <ReactECharts notMerge style={{height:300}} option={{tooltip:{trigger:"axis"},legend:{textStyle:{color:"#9db2c6"}},xAxis:{type:"category",data:report.summaries.map(s=>label(s.condition))},yAxis:{type:"value",name:"RMSE °C"},series:[{name:"Individual sensors",type:"bar",data:report.summaries.map(s=>s.individual_rmse_c)},{name:"Offline mean",type:"bar",data:report.summaries.map(s=>s.mean_rmse_c)},{name:"Analytic mean RMSE",type:"bar",data:report.summaries.map(s=>report.conditions.find(c=>c.id===s.condition)?.theoretical_mean_rmse_c)}]}}/>
      <div className="campaign-table"><table><thead><tr><th>Noise condition</th><th>Readings</th><th>Individual RMSE °C</th><th>Mean RMSE °C</th><th>Theory °C</th></tr></thead><tbody>{report.summaries.map(s=><tr key={s.condition}><td>{label(s.condition)}</td><td>{s.sensor_readings}</td><td>{fmt(s.individual_rmse_c)}</td><td>{fmt(s.mean_rmse_c)}</td><td>{fmt(report.conditions.find(c=>c.id===s.condition)!.theoretical_mean_rmse_c)}</td></tr>)}</tbody></table></div>
      <p>With N equal-variance channels and pairwise error correlation ρ, the variance of their arithmetic mean is σ²[ρ + (1−ρ)/N]. This fixed synthetic model illustrates why correlated measurement error is not removed by simple averaging. It is not a physical sensor validation.</p></div>
      <div className="validation-card"><h3>Inspect a recorded sample</h3>
      <div className="validation-controls"><label>Noise condition <select value={condition} onChange={e=>setCondition(e.target.value)}>{report.conditions.map(c=><option key={c.id} value={c.id}>{label(c.id)}</option>)}</select></label><label>Seed <select value={seed} onChange={e=>setSeed(Number(e.target.value))}>{Array.from(new Set(report.trials.map(t=>t.seed))).map(s=><option key={s}>{s}</option>)}</select></label></div>
      {trial&&<label>Sample {sample}<input data-testid="sensing-sample" type="range" min={0} max={trial.frames.length-1} value={sample} onChange={e=>setSample(Number(e.target.value))}/></label>}
      {frame&&<div data-testid="sensing-frame"><p>Sample {frame.sample} · Synthetic reference {fmt(report.reference_c)} °C · Recorded mean {fmt(frame.mean_c)} °C</p><div className="validation-beliefs">{frame.readings_c.map((v,i)=><div key={i} data-testid="sensing-channel">{report.channels[i]} <strong>{fmt(v)} °C</strong></div>)}</div></div>}
      </div>
    </>}
    <div className="validation-card"><h3>Evidence and limitations</h3><p>{report.verification.scope}</p><p>Maximum numerical discrepancy: {report.verification.max_abs_discrepancy.toExponential(3)}</p><p className="mono">{report.report_id}<br/>SHA-256: {report.content_sha256}</p>{report.limitations.map((v,i)=><p className="hint" key={i}>{v}</p>)}<button data-testid="sensing-export" className="secondary" onClick={download}>Download recorded JSON</button></div>
  </>}
 </section>;
}
