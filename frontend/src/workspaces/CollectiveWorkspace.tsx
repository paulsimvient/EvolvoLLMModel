import { useEffect, useRef, useState } from "react";
import { ResearchAssessment } from "../lab/ResearchAssessment";

type Action = "discuss" | "reveal";
type Condition = "homogeneous" | "diverse_rules" | "diverse_quality";
type Term = {input:string;value:number|null;weight:number;contribution:number};
type Group = {model:string;count:number;mean_belief:number;mean_absolute_error:number;disagreement:number};
type Comparison = {design:string;limitations:string;conditions:Array<{condition:Condition;description:string;frames:Array<{round:number;mean_absolute_error:number;group_absolute_error:number;disagreement:number}>}>};
const conditionNames:Record<Condition,string> = {homogeneous:"Homogeneous control",diverse_rules:"Diverse fixed rules",diverse_quality:"Diverse rules + observation quality"};
type Agent = { id:string; belief:number; private_observation:number; previous_belief:number; neighbor_ids:string[]; neighbor_mean_before_round:number; change:number; absolute_error:number; model:string; private_noise_sigma:number; public_observation_history:number[]; update:{public_input_source:string;terms:Term[];output:number}|null };
type Frame = { round:number; action:string; public_clue:number|null; clues_remaining:number; agents:Agent[]; group_estimate:number; mean_absolute_error:number; group_absolute_error:number; disagreement:number; model_groups:Group[] };
type Game = { model_id:string; seed:number; actions:Action[]; round_limit:number; clue_budget:number; truth:number; complete:boolean; frames:Frame[]; edges:string[][]; limitations:string; condition:Condition; condition_description:string };
const fmt = (v:number) => v.toFixed(2);
const pos = (i:number,n:number) => [300+215*Math.cos(i*2*Math.PI/n-Math.PI/2),260+190*Math.sin(i*2*Math.PI/n-Math.PI/2)];
const tone = (v:number) => "hsl(" + (210-170*v/100) + " 65% 55%)";

export function CollectiveWorkspace() {
  const [game,setGame] = useState<Game|null>(null);
  const [seed,setSeed] = useState(42);
  const [condition,setCondition] = useState<Condition>("homogeneous");
  const [comparison,setComparison] = useState<Comparison|null>(null);
  const [view,setView] = useState(0);
  const [selected,setSelected] = useState("A01");
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState<string|null>(null);
  const pending = useRef(false);
  const mounted = useRef(true);
  async function run(nextSeed:number,actions:Action[],nextCondition:Condition="homogeneous") {
    if(pending.current) return;
    pending.current=true; setBusy(true); setError(null);
    try {
      const res=await fetch("/api/collective/study",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({seed:nextSeed,actions,condition:nextCondition})});
      if(!res.ok) throw new Error("Experiment request failed: "+res.status);
      const data:Game=await res.json();
      if(mounted.current){setGame(data);setView(data.frames.length-1);setComparison(null);}
    } catch(e){if(mounted.current)setError(String(e));}
    finally{pending.current=false;if(mounted.current)setBusy(false);}
  }
  useEffect(()=>{mounted.current=true;void run(42,[]);return()=>{mounted.current=false;};},[]);
  const frame=game?.frames[view];
  const last=game?.frames[game.frames.length-1];
  const agent=frame?.agents.find(a=>a.id===selected);
  // Only compare records for this exact trial and agent. No cross-trial joins.
  const initialAgent=game?.frames[0]?.agents.find(a=>a.id===selected);
  const initialFrame=game?.frames[0];
  const atTip=!!game && view===game.frames.length-1;
  const canAct=!!game && !game.complete && atTip && !busy;
  async function comparePrefix(){
    if(!game||pending.current)return;
    pending.current=true;setBusy(true);setError(null);
    try{const r=await fetch("/api/collective/compare",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({seed:game.seed,actions:game.actions.slice(0,view)})});if(!r.ok)throw new Error("Comparison failed: "+r.status);const data:Comparison=await r.json();if(mounted.current)setComparison(data);}
    catch(e){if(mounted.current)setError(String(e));}finally{pending.current=false;if(mounted.current)setBusy(false);}
  }
  function exportGame(){
    if(!game)return;
    const url=URL.createObjectURL(new Blob([JSON.stringify({...game,comparison},null,2)],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download="collective-"+game.seed+".json";a.click();URL.revokeObjectURL(url);
  }
  return <section className="collective-workspace" data-testid="collective-workspace">
    <div className="collective-intro"><h1>Collective estimation</h1><p>Twelve agents estimate a synthetic quantity using fixed mathematical models. Share up to three public clues over twelve rounds, or inspect matched conditions with the same evidence sequence. The reference is visible to you as observer; agents do not receive it.</p></div>
    {error&&<div className="error-banner">{error}</div>}
    {!game||!frame||!last?<p>{busy?"Computing initial observations…":"No experiment loaded."}</p>:<>
    <div className="collective-metrics">
      <div><small>Selected round</small><strong data-testid="collective-round">{frame.round} / {game.round_limit}</strong></div>
      <div><small>Public clues remaining at live tip</small><strong>{last.clues_remaining}</strong></div>
      <div><small>Group estimate</small><strong>{fmt(frame.group_estimate)}</strong></div>
      <div><small>Mean agent error</small><strong>{fmt(frame.mean_absolute_error)}</strong></div>
      <div><small>Disagreement (std. dev.)</small><strong>{fmt(frame.disagreement)}</strong></div>
    </div>
    <div className="collective-grid">
      <aside className="panel"><h2>Experiment controls</h2>
        <label>Seed <input type="number" min="0" max="4294967295" value={seed} onChange={e=>setSeed(Number(e.target.value))}/></label>
        <label>Study condition <select data-testid="collective-condition" value={condition} onChange={e=>setCondition(e.target.value as Condition)}>{Object.entries(conditionNames).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
        <button className="secondary" disabled={busy||!Number.isInteger(seed)||seed<0||seed>4294967295} onClick={()=>void run(seed,[],condition)}>New experiment</button>
        <p data-testid="collective-active-condition" className="hint">Active: {conditionNames[game.condition]}. {game.condition_description}</p>
        <h3>Choose the next round</h3>
        <button data-testid="collective-discuss" disabled={!canAct} onClick={()=>void run(game.seed,[...game.actions,"discuss"],game.condition)}>Discuss with neighbors</button>
        <button data-testid="collective-reveal" disabled={!canAct||last.clues_remaining===0} onClick={()=>void run(game.seed,[...game.actions,"reveal"],game.condition)}>Share public clue</button>
        <p className="hint">{!atTip?"Replay is read-only. Return to the latest round to make a choice.":game.complete?"Experiment complete. Review the history or start again.":"One choice advances exactly one round."}</p>
        <h3>Model</h3><p>Each agent retains a private observation, listens to two neighbors, and optionally receives a common public measurement.</p>
        <p className="hint">The inspector displays the actual rule, input values, and weighted contributions for the selected agent and round.</p>
        <button className="secondary" data-testid="collective-compare" disabled={busy} onClick={()=>void comparePrefix()}>Compare this evidence prefix</button>
        <button className="secondary" onClick={exportGame}>Export recorded game</button>
      </aside>
      <div className="collective-network"><h2>Abstract social network</h2>
        <p className="hint">Node color = estimate (0–100). Lines = fixed social relationships, not physical trajectories.</p>
        <svg viewBox="0 0 600 520" role="group" aria-label="Agent belief network">
          {game.edges.map(([a,b])=>{const p=pos(frame.agents.findIndex(x=>x.id===a),frame.agents.length),q=pos(frame.agents.findIndex(x=>x.id===b),frame.agents.length);return <line key={a+b} x1={p[0]} y1={p[1]} x2={q[0]} y2={q[1]} stroke="#456078" strokeWidth="2"/>;})}
          <text x="300" y="242" textAnchor="middle" fill="#9db2c6" fontSize="15">Group estimate</text>
          <text x="300" y="281" textAnchor="middle" fill="#dce8f3" fontSize="36">{fmt(frame.group_estimate)}</text>
          <text x="300" y="310" textAnchor="middle" fill="#9db2c6" fontSize="13">{frame.public_clue===null?"No new public clue":"Public clue: "+fmt(frame.public_clue)}</text>
          {frame.agents.map((a,i)=>{const [x,y]=pos(i,frame.agents.length);return <g key={a.id} data-testid="collective-agent" role="button" tabIndex={0} aria-label={"Select "+a.id} onClick={()=>setSelected(a.id)} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();setSelected(a.id);}}}>
            <circle cx={x} cy={y} r="29" fill="#15212e" stroke={a.id===selected?"#e9c67e":tone(a.belief)} strokeWidth={a.id===selected?4:2}/>
            <text x={x} y={y-3} textAnchor="middle" fill="#dce8f3" fontSize="13">{a.id}</text>
            <text x={x} y={y+13} textAnchor="middle" fill={tone(a.belief)} fontSize="12">{fmt(a.belief)}</text>
          </g>;})}
        </svg>
      </div>
      <aside className="panel" data-testid="collective-inspector"><h2>{agent?.id||"Select an agent"}</h2>
      {agent&&<dl className="sci-dl">{[["Fixed model",agent.model],["Private noise sigma",fmt(agent.private_noise_sigma)],["Current estimate",fmt(agent.belief)],["Private observation",fmt(agent.private_observation)],["Previous estimate",fmt(agent.previous_belief)],["Peers",agent.neighbor_ids.join(", ")],["Peer mean before round",fmt(agent.neighbor_mean_before_round)],["Change",fmt(agent.change)],["Absolute error",fmt(agent.absolute_error)]].map(([k,v])=><div className="sci-row" key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>}
      {agent&&<><h3>Observation history</h3><p>{agent.public_observation_history.length?agent.public_observation_history.map(fmt).join(" · "):"No public clues received."}</p><h3>Recorded update</h3>{agent.update?<div data-testid="collective-update"><p className="hint">Public input: {agent.update.public_input_source}</p>{agent.update.terms.map(t=><div className="sci-row" key={t.input}><dt>{t.input} ({Math.round(t.weight*100)}%)</dt><dd>{t.value===null?"—":fmt(t.value)} → {fmt(t.contribution)}</dd></div>)}<p>Sum = {fmt(agent.update.output)}</p></div>:<p className="hint">Initial observation; no update applied.</p>}</>}
      {agent&&initialAgent&&initialFrame&&<ResearchAssessment testId="collective-representation-evidence"
        scope="Fixed-rule synthetic estimation. This is a live trial response, not a sealed validation report."
        identity={JSON.stringify([game.model_id,game.condition,game.seed,game.actions.slice(0,frame.round),frame.round,agent.id])}
        facets={[
          {label:"Agent state",status:"Recorded",detail:<span data-testid="agent-state-change">Initial {fmt(initialAgent.belief)} → round {frame.round} {fmt(agent.belief)} (change {fmt(agent.belief-initialAgent.belief)})</span>},
          {label:"Model identity",status:"Recorded",detail:<span data-testid="agent-model-continuity">{initialAgent.model} → {agent.model}. {initialAgent.model===agent.model?"Same fixed model identity.":"Different recorded model identities; investigate."}</span>},
          {label:"Source identity / structural change",status:"Unavailable",detail:"This trial does not record a versioned source artifact or program lineage. Fixed rules are not evolved."},
          {label:"Individual outcome",status:"Recorded",detail:"Absolute error: "+fmt(initialAgent.absolute_error)+" → "+fmt(agent.absolute_error)},
          {label:"Collective outcome",status:"Recorded",detail:"Group error: "+fmt(initialFrame.group_absolute_error)+" → "+fmt(frame.group_absolute_error)+"; disagreement: "+fmt(initialFrame.disagreement)+" → "+fmt(frame.disagreement)},
          {label:"Structural learning",status:"Not established",detail:"Changes in estimates under a fixed model do not establish changes in computational structure."}
        ]}/>}
      <h3>Scientific interpretation</h3><p>Agreement is not necessarily accuracy. Compare the dispersion of beliefs with their error against the synthetic reference.</p>
      <p>Reference quantity: {fmt(game.truth)} (visible to the experiment observer, not supplied to agents).</p><p className="hint">{game.limitations}</p></aside>
    </div>
    <section className="collective-history"><h2>Model groups at round {frame.round}</h2><div className="campaign-table"><table><thead><tr><th>Model</th><th>Agents</th><th>Mean estimate</th><th>Mean absolute error</th><th>Disagreement</th></tr></thead><tbody>{frame.model_groups.map(g=><tr key={g.model}><td>{g.model}</td><td>{g.count}</td><td>{fmt(g.mean_belief)}</td><td>{fmt(g.mean_absolute_error)}</td><td>{fmt(g.disagreement)}</td></tr>)}</tbody></table></div></section>
    {comparison&&<section className="collective-history" data-testid="collective-comparison"><h2>Matched condition comparison</h2><p className="hint">{comparison.design}. {comparison.limitations}</p><div className="campaign-table"><table><thead><tr><th>Condition</th><th>Round</th><th>Mean agent error</th><th>Group error</th><th>Disagreement</th></tr></thead><tbody>{comparison.conditions.map(c=>{const f=c.frames[c.frames.length-1];return <tr key={c.condition}><td>{conditionNames[c.condition]}</td><td>{f.round}</td><td>{fmt(f.mean_absolute_error)}</td><td>{fmt(f.group_absolute_error)}</td><td>{fmt(f.disagreement)}</td></tr>})}</tbody></table></div></section>}
    <div className="collective-history"><h2>Recorded rounds</h2><label>Replay round {view} <input data-testid="collective-replay" type="range" min={0} max={game.frames.length-1} value={view} onChange={e=>setView(Number(e.target.value))}/></label>
    <button className="secondary" onClick={()=>setView(game.frames.length-1)}>Latest round</button>
    <div className="collective-rounds">{game.frames.map(f=><button key={f.round} className={"secondary "+(view===f.round?"active-round":"")} onClick={()=>setView(f.round)}><b>{f.round}</b><span>{f.action}</span><small>error {fmt(f.mean_absolute_error)}</small><small>spread {fmt(f.disagreement)}</small></button>)}</div></div>
    </>}
  </section>;
}
