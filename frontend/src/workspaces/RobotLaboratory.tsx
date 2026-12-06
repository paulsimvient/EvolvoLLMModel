import { useMemo, useState } from "react";

type Vec = [number, number, number];
type Face = { vertices: Vec[]; color: string; stroke?: string };
type RecordSummary = {program_id:string;run:string;parent_id?:string|null;iteration_found?:number;evaluation_status?:string;conflicts?:string[]|null};
type SelectedRecord = RecordSummary & {snapshot_id?:string;metrics?:Record<string,unknown>;scalar_verification?:{status:string;x?:number;y?:number;recorded_objective?:number;independent_objective?:number};recorded_objective_improvement?:{status:string};load_error?:string};
type Props = {programs:RecordSummary[];selected:SelectedRecord|null;loading:boolean;snapshotId?:string;onSelect:(p:RecordSummary)=>void;onInspect:()=>void};

const mathRuns = new Set(["openevolve_full_rewrite_run","openevolve_diff_run"]);
const id=(p:RecordSummary)=>p.run+"/"+p.program_id;
const objective=(x:number,y:number)=>Math.sin(x)*Math.cos(y)+Math.sin(x*y)+(x*x+y*y)/20;
const palette={metal:"#78949f",light:"#b8cbd0",dark:"#273d48",edge:"#54717b",screen:"#142b34",accent:"#82cbb7",floor:"#172630"};
function mix(hex:string,factor:number){
 const v=parseInt(hex.slice(1),16);
 const part=(n:number)=>Math.max(0,Math.min(255,Math.round(n*factor))).toString(16).padStart(2,"0");
 return "#"+part((v>>16)&255)+part((v>>8)&255)+part(v&255);
}
function box(faces:Face[],center:Vec,size:Vec,color:string){
 const [x,y,z]=center,[a,b,c]=size.map(v=>v/2);
 const v:Vec[]=[[x-a,y-b,z-c],[x+a,y-b,z-c],[x+a,y+b,z-c],[x-a,y+b,z-c],[x-a,y-b,z+c],[x+a,y-b,z+c],[x+a,y+b,z+c],[x-a,y+b,z+c]];
 const sides=[[0,1,2,3],[1,5,6,2],[5,4,7,6],[4,0,3,7],[3,2,6,7],[0,4,5,1]];
 sides.forEach((indices,i)=>faces.push({vertices:indices.map(j=>v[j]),color:mix(color,[.70,.84,1,.78,1.15,.52][i]),stroke:mix(color,.59)}));
}
function cylinder(faces:Face[],center:Vec,r:number,length:number,axis:"x"|"y"|"z",color:string){
 const n=20;
 const rings:Vec[][]=[-1,1].map(sign=>Array.from({length:n},(_,i)=>{
  const a=i*2*Math.PI/n,u=Math.cos(a)*r,v=Math.sin(a)*r,w=sign*length/2;
  const p:Vec=axis==="x"?[w,u,v]:axis==="y"?[u,w,v]:[u,v,w];
  return [center[0]+p[0],center[1]+p[1],center[2]+p[2]];
 }));
 for(let i=0;i<n;i++){const j=(i+1)%n;faces.push({vertices:[rings[0][i],rings[0][j],rings[1][j],rings[1][i]],color:mix(color,.68+.32*(1+Math.sin(i*2*Math.PI/n))/2)});}
 for(const ring of rings)faces.push({vertices:ring,color:mix(color,.86),stroke:mix(color,.60)});
}
function scene(math:boolean,point:{x:number;y:number}|null,status:string){
 const f:Face[]=[];
 // Architectural props have no dynamics or physical meaning.
 box(f,[-1.65,.12,0],[3.3,.24,2.9],"#405762");
 box(f,[-1.65,.26,0],[3.0,.12,2.6],"#607985");
 for(const side of [-1,1]){
  const x=-1.65+side*.88;
  box(f,[x,.65,0],[.43,.64,1.8],palette.dark);
  for(const z of [-.58,.58]){
   cylinder(f,[x,.64,z],.34,.47,"x","#23333c");
   cylinder(f,[x+side*.25,.64,z],.18,.035,"x","#728994");
  }
 }
 box(f,[-1.65,1.02,0],[1.48,.62,1.48],palette.metal);
 box(f,[-1.65,1.38,0],[1.16,.22,1.22],palette.light);
 box(f,[-1.65,1.10,.755],[.90,.30,.045],palette.screen);
 box(f,[-1.65,1.10,.787],[.57,.055,.018],palette.accent);
 cylinder(f,[-1.65,1.69,0],.29,.43,"y",palette.dark);
 box(f,[-1.65,2.15,0],[1.27,.86,.98],palette.light);
 box(f,[-1.65,2.15,.505],[1.07,.62,.07],palette.dark);
 box(f,[-1.65,2.15,.55],[.93,.49,.035],palette.screen);
 const led=status==="failed"?"#d5a18b":status==="successful"?"#8ed5b9":"#93b6c9";
 for(const x of [-1.92,-1.38]){
  cylinder(f,[x,2.20,.58],.11,.06,"z",led);
 }
 box(f,[-1.65,1.98,.58],[.26,.035,.025],led);
 cylinder(f,[-1.65,2.80,0],.035,.47,"y",palette.metal);
 cylinder(f,[-1.65,3.05,0],.085,.09,"y",led);
 // Fixed mathematical display: not robot telemetry, not generated-program output.
 box(f,[2.10,.15,0],[3.72,.30,3.30],"#344b58");
 box(f,[2.10,.72,0],[3.45,.84,3.02],"#263b47");
 box(f,[2.10,1.18,0],[3.54,.12,3.10],"#627b86");
 box(f,[2.10,.81,1.52],[2.7,.22,.035],palette.screen);
 if(math){
  const toWorld=(x:number,y:number):Vec=>[2.10+.28*x,1.28+.23*(objective(x,y)+2),.28*y];
  const n=18,step=10/n;
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){
   const x=-5+i*step,y=-5+j*step;
   const v=[toWorld(x,y),toWorld(x+step,y),toWorld(x+step,y+step),toWorld(x,y+step)];
   const mean=v.reduce((s,p)=>s+p[1],0)/4;
   f.push({vertices:v,color:mix("#438b86",.66+Math.max(0,Math.min(.65,(mean-1.28)*.70))),stroke:"#315f65"});
  }
  if(point){const p=toWorld(point.x,point.y);cylinder(f,[p[0],p[1]+.16,p[2]],.045,.32,"y","#f2ce85");box(f,[p[0],p[1]+.34,p[2]],[.13,.13,.13],"#f2ce85");}
 }else box(f,[2.10,1.28,0],[2.8,.07,2.5],palette.screen);
 return f;
}
function project(v:Vec,yaw:number,pitch:number){
 const a=yaw*Math.PI/180,b=pitch*Math.PI/180;
 const x=Math.cos(a)*v[0]-Math.sin(a)*v[2],z=Math.sin(a)*v[0]+Math.cos(a)*v[2],y=v[1]-.8;
 return {x:450+66*x,y:258-66*(Math.cos(b)*y-Math.sin(b)*z),depth:Math.cos(b)*z+Math.sin(b)*y};
}
const rounded=(n:number)=>Number.isFinite(n)?n.toFixed(2):"0";
export function RobotLaboratory({programs,selected,loading,snapshotId,onSelect,onInspect}:Props){
 const [yaw,setYaw]=useState(-18),[pitch,setPitch]=useState(24);
 const [collapsed,setCollapsed]=useState(false);
 const scope=selected?.run||programs[0]?.run;
 const math=!!scope&&mathRuns.has(scope);
 const scalar=selected?.scalar_verification;
 const usable=selected&&!selected.load_error&&!selected.conflicts?.length;
 const point=math&&usable&&scalar?.status==="consistent_with_reported_rounding"&&typeof scalar.x==="number"&&typeof scalar.y==="number"&&Number.isFinite(scalar.x)&&Number.isFinite(scalar.y)&&Math.abs(scalar.x)<=5&&Math.abs(scalar.y)<=5?{x:scalar.x,y:scalar.y}:null;
 const status=usable?selected.evaluation_status||"unknown":"unknown";
 const faces=useMemo(()=>scene(math,point,status),[math,point?.x,point?.y,status]);
 const projected=useMemo(()=>faces.map((face,i)=>{
  const points=face.vertices.map(v=>project(v,yaw,pitch));
  return {i,face,points:points.map(p=>rounded(p.x)+","+rounded(p.y)).join(" "),depth:points.reduce((s,p)=>s+p.depth,0)/points.length};
 }).sort((a,b)=>a.depth-b.depth||a.i-b.i),[faces,yaw,pitch]);
 const line=(a:Vec,b:Vec)=>{const p=project(a,yaw,pitch),q=project(b,yaw,pitch);return {x1:p.x,y1:p.y,x2:q.x,y2:q.y};};
 const ordered=[...programs].sort((a,b)=>a.run.localeCompare(b.run)||(a.iteration_found??Infinity)-(b.iteration_found??Infinity)||id(a).localeCompare(id(b)));
 const index=selected?ordered.findIndex(p=>id(p)===id(selected)):-1;
 const step=(delta:number)=>{const next=ordered[index+delta];if(next&&!loading)onSelect(next);};
 const score=usable&&status==="successful"&&typeof selected.metrics?.combined_score==="number"&&Number.isFinite(selected.metrics.combined_score)?selected.metrics.combined_score.toFixed(6):null;
 return <section className="robot-lab" data-testid="robot-lab">
  <header className="robot-lab-header"><div><span className="robot-kicker">LAB 01 / PROGRAM DISCOVERY</span><h2>Computational learner</h2><p>Recorded program evolution · stationary visual model</p></div><div className="robot-lab-actions"><button type="button" className="secondary" onClick={onInspect}>Inspect program ↓</button><button type="button" className="secondary" aria-expanded={!collapsed} onClick={()=>setCollapsed(v=>!v)}>{collapsed?"Show 3D lab":"Collapse lab"}</button></div></header>
  {!collapsed&&<>
   <div className="robot-lab-grid">
    <div className="robot-viewport">
     <div className="robot-viewport-label"><span>VIRTUAL LABORATORY</span><span>3D VIEW / ORTHOGRAPHIC</span></div>
     <svg className="robot-scene" data-testid="robot-scene" viewBox="0 0 900 395" role="img" aria-label="Orbitable three-dimensional stationary robot model beside a mathematical display. No robot motion or training.">
      <defs><linearGradient id="robot-lab-bg" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#12212b"/><stop offset="100%" stopColor="#1a2c36"/></linearGradient></defs>
      <rect width="900" height="395" fill="url(#robot-lab-bg)"/>
      <g stroke="#37515e" strokeWidth=".7" opacity=".68">{Array.from({length:13},(_,i)=><g key={i}><line {...line([i-6,0,-5],[i-6,0,5])}/><line {...line([-6,0,i-6],[6,0,i-6])}/></g>)}</g>
      <g data-testid="robot-mesh">{projected.map(p=><polygon key={p.i} points={p.points} fill={p.face.color} stroke={p.face.stroke||p.face.color} strokeWidth=".55" strokeLinejoin="round"/>)}</g>
      <text x="25" y="373" fill="#9fb5c3" fontSize="11" fontFamily="monospace">STATIONARY MODEL / NO PHYSICAL DYNAMICS</text>
      <text x="875" y="373" textAnchor="end" fill="#9fb5c3" fontSize="11" fontFamily="monospace">{math?"FIXED FORMULA SURFACE":"NO MATHEMATICAL SURFACE IN THIS SCOPE"}</text>
     </svg>
     <div className="robot-camera"><label>Camera orbit <input aria-label="Camera orbit" type="range" min="-60" max="60" step="1" value={yaw} onChange={e=>setYaw(Number(e.target.value))}/><output>{yaw}°</output></label><label>Elevation <input aria-label="Camera elevation" type="range" min="12" max="48" step="1" value={pitch} onChange={e=>setPitch(Number(e.target.value))}/><output>{pitch}°</output></label><button className="secondary" type="button" onClick={()=>{setYaw(-18);setPitch(24);}}>Reset camera</button></div>
     <p className="robot-scene-caption">{math?"Surface computed from the fixed documented mathematical formula, not from archived source. ":"No objective surface for this archive scope. "}{point?"Marker: independently checked rounded historical point.":"No verified point for the selected record."}</p>
    </div>
    <aside className="robot-readout" aria-live="polite" data-testid="robot-readout">
     <span className="robot-kicker">SELECTED RECORD</span>
     <strong className={"robot-record-status "+status}>{loading?"Reading record…":usable?status:"No usable record"}</strong>
     <dl><dt>Native iteration</dt><dd>{usable?selected.iteration_found??"Unknown":"—"}</dd><dt>Program identity</dt><dd className="mono">{usable?selected.program_id.slice(0,12):"—"}</dd><dt>Recorded score</dt><dd>{score??"No successful score"}</dd><dt>Structural evidence</dt><dd>{usable?selected.recorded_objective_improvement?.status||"Unavailable":"Unavailable"}</dd><dt>Independent scalar check</dt><dd>{usable?scalar?.status||"Unavailable":"Unavailable"}</dd></dl>
     <p className="robot-lab-limit">Robot is a presentation model. Archived programs are not executed. Robot learning, motion and control are not demonstrated.</p>
    </aside>
   </div>
   <div className="robot-history"><div className="robot-history-top"><strong>Recorded program history</strong><span className="hint mono">Snapshot {snapshotId?.slice(0,12)||"—"}</span><div className="robot-history-controls"><button type="button" className="secondary" aria-label="Previous recorded program" disabled={loading||index<=0} onClick={()=>step(-1)}>← Previous</button><button type="button" className="secondary" aria-label="Next recorded program" disabled={loading||index<0||index>=ordered.length-1} onClick={()=>step(1)}>Next →</button></div></div>
    <div className="robot-history-items">{ordered.map(p=><button type="button" key={id(p)} className={"secondary robot-history-item "+(selected&&id(selected)===id(p)?"selected":"")} aria-label={"Replay archived program "+p.program_id} aria-pressed={!!selected&&id(selected)===id(p)} disabled={loading} onClick={()=>onSelect(p)} data-testid="robot-history-record"><small>Iteration {p.iteration_found??"—"}</small><strong className="mono">{p.program_id.slice(0,8)}</strong><span>{p.evaluation_status||"unknown"}{p.conflicts?.length?" · conflict":""}</span><small>{p.run}</small></button>)}</div>
    <p className="hint">History selects archived program identities, not robot motion or a continuous learning trajectory. Generation attempts without a program remain in Historical attempts.</p>
   </div>
  </>}
 </section>;
}
