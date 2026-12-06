import type {RepExperiment,RepresentationSelection} from "../types";
import {project,projectedLine,type Vec,type Camera} from "./geometry";
import {CameraControls,useOrbit} from "./Viewport3D";
export function ResidualWorld({experiment,selection,onSelect}:{experiment:RepExperiment;selection:RepresentationSelection;onSelect:(s:RepresentationSelection)=>void}){
 const orbit=useOrbit(-25,24);
 const camera:Camera={yaw:orbit.yaw,pitch:orbit.pitch,cx:380,cy:240,scale:64,centerY:1.25};
 const fit=experiment.fits.find(f=>f.representation_id===selection.model);
 // Coordinates use recorded x, y and residual; fixed axis scales are the same for both models.
 const coord=(x:number,y:number,r:number):Vec=>[x*1.35,y*.75,r*.8];
 const points=(["training","held_out"] as const).flatMap(split=>(split==="training"?experiment.training_observations:experiment.held_out_observations).flatMap((o,index)=>{
  const r=(split==="training"?fit?.residuals:fit?.held_out_residuals)?.[index];
  if(typeof r!=="number"||!Number.isFinite(r))return [];
  return [{split,index,o,r,zero:coord(o.x,o.y,0),point:coord(o.x,o.y,r)}];
 }));
 const axes:{from:Vec;to:Vec;label:string}[]=[{from:coord(-2.5,0,0),to:coord(2.5,0,0),label:"Input x"},{from:coord(-2.5,0,0),to:coord(-2.5,4.6,0),label:"Observed y"},{from:coord(0,0,-2.5),to:coord(0,0,2.5),label:"Residual +"}];
 return <section className="residual-world" data-testid="residual-world">
  <div className="unified-panel-title"><h3>Recorded residuals · representation {selection.model}</h3><span>3D observation coordinates</span></div>
  <svg viewBox="0 0 760 400" role="group" aria-label="Recorded input, observed output, and residual coordinates. Select an observation." data-testid="residual-scene">
   <rect width="760" height="400" rx="4" fill="#142630"/>
   <g stroke="#345261" strokeWidth=".8">{[-2,-1,0,1,2].map(x=><line key={"x"+x} {...projectedLine(coord(x,0,0),coord(x,4,0),camera)}/>)}{[0,1,2,3,4].map(y=><line key={"y"+y} {...projectedLine(coord(-2, y,0),coord(2,y,0),camera)}/>)}</g>
   {axes.map(a=>{const p=project(a.to,camera);return <g key={a.label}><line {...projectedLine(a.from,a.to,camera)} stroke="#8faab9" strokeWidth="1.3"/><text x={p.x} y={p.y-8} fill="#c6dbe6" textAnchor="middle" fontSize="11">{a.label}</text></g>})}
   <path d={Array.from({length:81},(_,i)=>{const x=-2+i/20,p=project(coord(x,x*x,0),camera);return (i?"L":"M")+p.x+" "+p.y;}).join(" ")} stroke="#84b8ac" strokeWidth="1.8" strokeDasharray="4 4" fill="none"/>
   {points.sort((a,b)=>project(a.point,camera).depth-project(b.point,camera).depth).map(p=>{
    const active=selection.observation?.split===p.split&&selection.observation.index===p.index;
    const v=project(p.point,camera),z=project(p.zero,camera);
    const color=p.split==="training"?"#e9c67e":"#c58cff";
    const choose=()=>onSelect({...selection,observation:{split:p.split,index:p.index}});
    return <g key={p.split+p.index} data-testid={"residual-point-"+p.split+"-"+p.index} role="button" tabIndex={0} aria-pressed={active} aria-label={p.split+" observation "+p.index} onClick={choose} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();choose();}}} className="instrument-node"><title>{p.split} / {p.index}: residual {p.r.toPrecision(5)}</title><line x1={z.x} y1={z.y} x2={v.x} y2={v.y} stroke={color} strokeWidth={active?3:1.6}/><circle cx={v.x} cy={v.y} r={active?9:6} fill={color} stroke={active?"#fff1ca":"#142630"} strokeWidth={active?2:1}/>{active&&<text x={v.x+12} y={v.y-10} fontSize="11" fill="#f1deaf">{p.r.toFixed(4)}</text>}</g>;
   })}
   <text x="18" y="385" fontSize="11" fill="#b0c6d3">Dashed curve: synthetic truth at zero residual</text>
  </svg>
  <CameraControls orbit={orbit}/>
  <p className="hint">Axes are input, observed output and recorded prediction minus observation. Gold: training. Violet: held-out. This is a mathematical visualization, not physical space or program execution.</p>
 </section>;
}
