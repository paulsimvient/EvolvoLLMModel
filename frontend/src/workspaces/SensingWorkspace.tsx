import { useEffect, useRef, useState } from "react";
import ReactECharts from "echarts-for-react";
import {ObservationReadout,RecordedIndex} from "../lab/ObservationInspection";

type Frame={sample:number;readings_c:number[];mean_c:number;mean_error_c:number};
type Trial={seed:number;condition:string;frames:Frame[]};
type Summary={condition:string;samples:number;sensor_readings:number;individual_rmse_c:number;mean_rmse_c:number;mean_bias_c:number};
type Report={report_id:string;protocol_id:string;content_sha256:string;reference_c:number;channels:string[];trials:Trial[];summaries:Summary[];conditions:{id:string;nominal_pairwise_correlation:number;theoretical_mean_rmse_c:number}[];verification:{verified:boolean;numerical_checks:number;max_abs_discrepancy:number;issues:string[];scope:string};limitations:string[]};
const fmt=(v:number)=>v.toFixed(3);
const label=(s:string)=>s==="independent"?"Independent noise":"Shared noise";

type V=[number,number,number];
function project(v:V,orbit:number):V{
 const a=orbit*Math.PI/180,b=.39;
 const x=Math.cos(a)*v[0]-Math.sin(a)*v[2],z=Math.sin(a)*v[0]+Math.cos(a)*v[2];
 return [410+x*57,211-57*(v[1]*Math.cos(b)-z*Math.sin(b)),z*Math.cos(b)+v[1]*Math.sin(b)];
}
function mesh(c:V,s:V,color:string,orbit:number){
 const [x,y,z]=c,[a,b,d]=s.map(v=>v/2);
 const v:V[]=[[x-a,y-b,z-d],[x+a,y-b,z-d],[x+a,y+b,z-d],[x-a,y+b,z-d],[x-a,y-b,z+d],[x+a,y-b,z+d],[x+a,y+b,z+d],[x-a,y+b,z+d]];
 const tint=(f:number)=>"#"+[1,3,5].map(i=>Math.min(255,Math.round(parseInt(color.slice(i,i+2),16)*f)).toString(16).padStart(2,"0")).join("");
 return [[0,1,2,3],[1,5,6,2],[5,4,7,6],[4,0,3,7],[3,2,6,7],[0,4,5,1]].map((side,i)=>{
  const p=side.map(j=>project(v[j],orbit));return {points:p.map(k=>k[0].toFixed(2)+","+k[1].toFixed(2)).join(" "),depth:p.reduce((a,k)=>a+k[2],0)/p.length,color:tint([.74,.87,1,.8,1.12,.5][i])};
 });
}

export function SensingWorkspace(){
 const [report,setReport]=useState<Report|null>(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [seed,setSeed]=useState(0);
 const [sample,setSample]=useState(0);
 const [condition,setCondition]=useState("independent");
 const [channel,setChannel]=useState(0);
 const [orbit,setOrbit]=useState(-20);
 const controller=useRef<AbortController|null>(null);
 useEffect(()=>()=>controller.current?.abort(),[]);
 async function run(){
   if(controller.current)return;
   const c=new AbortController();controller.current=c;setBusy(true);setError("");setReport(null);
   try{const res=await fetch("/api/collective/sensing-benchmark",{method:"POST",signal:c.signal});if(!res.ok)throw new Error("Benchmark failed: "+res.status);const r:Report=await res.json();if(!c.signal.aborted){setReport(r);setSeed(0);setSample(0);setCondition("independent");setChannel(0);}}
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
      <div className="validation-card"><h3>Inspect a recorded sample</h3>
      <div className="validation-controls"><label>Noise condition <select value={condition} onChange={e=>setCondition(e.target.value)}>{report.conditions.map(c=><option key={c.id} value={c.id}>{label(c.id)}</option>)}</select></label><label>Seed <select value={seed} onChange={e=>setSeed(Number(e.target.value))}>{Array.from(new Set(report.trials.map(t=>t.seed))).map(s=><option key={s}>{s}</option>)}</select></label></div>
      {trial&&<RecordedIndex label="Sample" index={sample} count={trial.frames.length} testId="sensing-sample" onChange={setSample}/>}

      {frame&&<section className="instrument-lab" data-testid="instrument-lab">
       <div className="unified-panel-title"><h3>Stationary instrument World</h3><span>Recorded channel measurements · presentation geometry</span></div>
       <div className="instrument-lab-grid">
        <svg viewBox="0 0 820 345" className="instrument-scene" role="group" aria-label="Stationary measurement instruments, select a recorded channel">
         <rect width="820" height="345" fill="#142630"/>
         {Array.from({length:13},(_,i)=>{const a=project([i-6,0,-3],orbit),b=project([i-6,0,3],orbit),c=project([-6,0,(i-6)/2],orbit),d=project([6,0,(i-6)/2],orbit);return <g key={i} stroke="#385260" strokeWidth=".8"><line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]}/><line x1={c[0]} y1={c[1]} x2={d[0]} y2={d[1]}/></g>})}
         {report.channels.map((name,i)=>({name,i,x:(i%4-1.5)*2.6,z:i<4?-1.45:1.45})).sort((a,b)=>project([a.x,0,a.z],orbit)[2]-project([b.x,0,b.z],orbit)[2]).map(({name,i,x,z})=>{
          const selected=i===channel,anchor=project([x,0,z],orbit),top=project([x,1.5,z],orbit);
          const parts=[{c:[x,.20,z] as V,s:[1.6,.4,1.2] as V,color:"#3f5967"},{c:[x,.55,z] as V,s:[1.15,.55,.9] as V,color:"#7895a1"},{c:[x,1.12,z] as V,s:[.8,.65,.68] as V,color:"#a7bec6"},{c:[x,1.15,z+.36] as V,s:[.58,.34,.07] as V,color:selected?"#c8b582":"#254853"}];
          return <g key={name} data-testid={"instrument-"+name} tabIndex={0} role="button" aria-label={"Inspect instrument "+name} aria-pressed={selected} onClick={()=>setChannel(i)} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();setChannel(i);}}} className="instrument-node">
           <ellipse cx={anchor[0]} cy={anchor[1]} rx="43" ry="13" fill="#0c1820" stroke={selected?"#e3c88e":"#344f5c"} strokeWidth={selected?2:1}/>
           {parts.flatMap(p=>mesh(p.c,p.s,p.color,orbit)).sort((a,b)=>a.depth-b.depth).map((p,j)=><polygon key={j} points={p.points} fill={p.color} stroke="#395460" strokeWidth=".6"/>)}
           <text x={top[0]} y={top[1]-12} fill={selected?"#f0d6a3":"#b4cbd6"} textAnchor="middle" fontSize="11">{name}</text>
           <text x={anchor[0]} y={anchor[1]+24} textAnchor="middle" fill="#d4e4ea" fontSize="11">{fmt(frame.readings_c[i])} °C</text>
          </g>;
         })}
        </svg>
        <div className="instrument-selected" data-testid="instrument-selected"><small>SELECTED CHANNEL</small><h3>{report.channels[channel]}</h3><ObservationReadout testId="sensing-channel-readout" identity={{protocol:"sensing",recordId:report.report_id,contentHash:report.content_sha256,condition,seed,sample:frame.sample,channel:report.channels[channel]}} fields={[{label:"Sample",value:sample},{label:"Observed",value:fmt(frame.readings_c[channel])+" °C"},{label:"Reference",value:fmt(report.reference_c)+" °C"},{label:"Error",value:fmt(frame.readings_c[channel]-report.reference_c)+" °C"},{label:"Recorded mean",value:fmt(frame.mean_c)+" °C"}]}/><p className="hint mono">{report.report_id}</p></div>
       </div>
       <label className="instrument-orbit">Camera orbit <input type="range" min="-55" max="55" value={orbit} onChange={e=>setOrbit(Number(e.target.value))}/><output>{orbit}°</output></label>
       <p className="hint">The eight meshes identify the eight recorded channels. Placement and camera are visual only; no spatial sensor model, motion, learned behavior or controller.</p>
      </section>}
      {frame&&<div data-testid="sensing-frame"><p>Sample {frame.sample} · Synthetic reference {fmt(report.reference_c)} °C · Recorded mean {fmt(frame.mean_c)} °C</p><div className="validation-beliefs">{frame.readings_c.map((v,i)=><div key={i} data-testid="sensing-channel"><button type="button" className="secondary" aria-pressed={i===channel} onClick={()=>setChannel(i)}>{report.channels[i]} <strong>{fmt(v)} °C</strong></button></div>)}</div></div>}
      </div>
      <div className="validation-card" data-testid="sensing-computation"><h3>Measured errors and analytical reference</h3>
      <ReactECharts notMerge style={{height:300}} option={{tooltip:{trigger:"axis"},legend:{textStyle:{color:"#9db2c6"}},xAxis:{type:"category",data:report.summaries.map(s=>label(s.condition))},yAxis:{type:"value",name:"RMSE °C"},series:[{name:"Individual sensors",type:"bar",data:report.summaries.map(s=>s.individual_rmse_c)},{name:"Offline mean",type:"bar",data:report.summaries.map(s=>s.mean_rmse_c)},{name:"Analytic mean RMSE",type:"bar",data:report.summaries.map(s=>report.conditions.find(c=>c.id===s.condition)?.theoretical_mean_rmse_c)}]}}/>
      <div className="campaign-table"><table><thead><tr><th>Noise condition</th><th>Readings</th><th>Individual RMSE °C</th><th>Mean RMSE °C</th><th>Theory °C</th></tr></thead><tbody>{report.summaries.map(s=><tr key={s.condition}><td>{label(s.condition)}</td><td>{s.sensor_readings}</td><td>{fmt(s.individual_rmse_c)}</td><td>{fmt(s.mean_rmse_c)}</td><td>{fmt(report.conditions.find(c=>c.id===s.condition)!.theoretical_mean_rmse_c)}</td></tr>)}</tbody></table></div>
      <p>With N equal-variance channels and pairwise error correlation ρ, the variance of their arithmetic mean is σ²[ρ + (1−ρ)/N]. This fixed synthetic model illustrates why correlated measurement error is not removed by simple averaging. It is not a physical sensor validation.</p></div>

    </>}
    <div className="validation-card" data-testid="sensing-evidence"><h3>Evidence and limitations</h3><p>{report.verification.scope}</p><p>Maximum numerical discrepancy: {report.verification.max_abs_discrepancy.toExponential(3)}</p><p className="mono">{report.report_id}<br/>SHA-256: {report.content_sha256}</p>{report.limitations.map((v,i)=><p className="hint" key={i}>{v}</p>)}<button data-testid="sensing-export" className="secondary" onClick={download}>Download recorded JSON</button></div>
  </>}
 </section>;
}
