import {useState} from "react";
import type {PerspectiveId,RepBundle,RepresentationSelection,RepExperiment} from "./types";
import {ExperimentWorld} from "./ExperimentWorld";
import {ComputationalEngineering} from "./ComputationalEngineering";
import {ExperimentalEvidence} from "./ExperimentalEvidence";
import {useRepresentationSession} from "./useRepresentationSession";
import {ObservationReadout,RecordedIndex} from "./ObservationInspection";
import {ScalarOpenEvolvePanel} from "./ScalarOpenEvolvePanel";

const fmt=(v:number|undefined)=>typeof v==="number"?v.toFixed(5):"—";
function ObservationInspector({experiment,selection,onSelect}:{experiment:RepExperiment;selection:RepresentationSelection;onSelect:(s:RepresentationSelection)=>void}){
 const fit=experiment.fits.find(f=>f.representation_id===selection.model);
 const chosen=selection.observation;
 const obs=chosen?(chosen.split==="training"?experiment.training_observations:experiment.held_out_observations)[chosen.index]:undefined;
 const prediction=chosen?(chosen.split==="training"?fit?.predictions:fit?.held_out_predictions)?.[chosen.index]:undefined;
 const residual=chosen?(chosen.split==="training"?fit?.residuals:fit?.held_out_residuals)?.[chosen.index]:undefined;
 return <section className="unified-observation" data-testid="rep-observation-inspector">
  <div className="unified-panel-title"><h3>Observation inspector</h3><span>Representation {selection.model}</span></div>
  {obs&&chosen?<><ObservationReadout testId="rep-selected-observation" identity={{protocol:"representation",recordId:experiment.experiment_id,contentHash:experiment.content_sha256||"",split:chosen.split,index:chosen.index}} fields={[{label:"Record",value:chosen.split+" / "+chosen.index},{label:"Input",value:fmt(obs.x)},{label:"Observed",value:fmt(obs.y)},{label:"Predicted",value:fmt(prediction)},{label:"Residual (prediction − observation)",value:fmt(residual)}]}/><RecordedIndex label="Observation" testId="rep-observation-index" index={chosen.index} count={(chosen.split==="training"?experiment.training_observations:experiment.held_out_observations).length} onChange={index=>onSelect({...selection,observation:{split:chosen.split,index}})}/></>:<p className="hint">Select a recorded observation below or in the World.</p>}
  <div className="unified-observation-list">{(["training","held_out"] as const).map(split=><div key={split}><h4>{split==="training"?"Training observations":"Held-out observations"}</h4>{(split==="training"?experiment.training_observations:experiment.held_out_observations).map((o,index)=><button type="button" className="secondary" key={index} aria-pressed={chosen?.split===split&&chosen.index===index} data-testid={"rep-observation-"+split+"-"+index} onClick={()=>onSelect({...selection,observation:{split,index}})}>x = {o.x} · y = {o.y}</button>)}</div>)}</div>
 </section>;
}
function SelectedExperiment({bundle,perspective,session}:{bundle:RepBundle|null;perspective:PerspectiveId;session:ReturnType<typeof useRepresentationSession>}){
 const [selection,setSelection]=useState<RepresentationSelection>({model:"B",observation:null});
 const experiment=bundle?.experiment||null;
 return <div className="unified-experiment-grid">
  <ExperimentWorld protocol="representation" experiment={experiment} selection={selection} onSelect={setSelection}/>
  <aside className="unified-context-inspector" data-testid="unified-context-inspector">
   <div className="unified-panel-title"><h2>{perspective==="world"?"Observations":perspective==="engineering"?"Computational engineering":"Experimental evidence"}</h2></div>
   {experiment&&<><div className="unified-model-controls"><label>Representation <select data-testid="rep-model" value={selection.model} onChange={e=>setSelection(s=>({...s,model:e.target.value as "A"|"B"}))}><option value="A">A · linear</option><option value="B">B · quadratic</option></select></label><p className="hint">Same observations; two fixed representations.</p></div>
   <ObservationInspector experiment={experiment} selection={selection} onSelect={setSelection}/></>}
   {perspective==="engineering"&&<><ComputationalEngineering protocol="representation" experiment={experiment} busy={session.busy} onRun={session.run} inventory={[]} onLoad={session.load} embedded/><ScalarOpenEvolvePanel/></>}
   {perspective==="evidence"&&<ExperimentalEvidence protocol="representation" experiment={experiment} graph={bundle?.graph||null}/>}
   {perspective==="world"&&!experiment&&<p className="hint">Run the fixed comparison explicitly or select recorded evidence.</p>}
  </aside>
 </div>;
}
export function RepresentationWorkbench({perspective,session}:{perspective:PerspectiveId;session:ReturnType<typeof useRepresentationSession>}){
 const exp=session.bundle?.experiment;
 return <section className="unified-experiment" data-testid="unified-experiment">
  <header className="unified-experiment-bar"><div><small>EXPERIMENT / REPRESENTATION STRUCTURE</small><h2>One problem, two computational representations</h2><span data-testid="rep-context-id" className="mono">{exp?.experiment_id||"No selected experiment"}{exp?" · "+exp.content_sha256?.slice(0,12):""}</span></div><div className="lab-controls"><button type="button" data-testid="rep-run" disabled={session.busy} onClick={session.run}>{session.busy?"Reading evidence…":"Run sealed comparison"}</button><label>Recorded experiment <select data-testid="rep-select" value={exp?.experiment_id||""} onChange={e=>session.load(e.target.value)} disabled={session.busy}><option value="">Select…</option>{session.inventory.map(i=><option key={i.experiment_id} value={i.experiment_id} disabled={!!i.error}>{i.experiment_id}{i.error?" · invalid":""}</option>)}</select></label><button className="secondary" type="button" disabled={session.busy} onClick={session.refresh}>Refresh archive</button></div></header>
  {session.error&&<p role="alert" className="error-banner">{session.error}</p>}
  <SelectedExperiment key={exp?.experiment_id||"empty"} bundle={session.bundle} perspective={perspective} session={session}/>
 </section>;
}
