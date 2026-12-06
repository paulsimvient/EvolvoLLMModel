import {useEffect,useState} from "react";
import {useWorkbench} from "../store/workbenchStore";
import {
  CONDITION_EVOLUTIONARY,
  CONDITION_LABELS,
  KNOWLEDGE_STATUS_LABELS,
  experimentForBenchmark,
  historyLabel,
  type DiscoveryCondition,
  type RunnableCondition,
} from "./discoveryContracts";
import type {PerspectiveId} from "./types";

type Benchmark = "sorting" | "scalar" | "compression" | "composition";
type Condition = RunnableCondition;
type KnowledgeItem = {
  knowledge_artifact_id:string;scientific_status?:string;artifact_kind?:string;
  experiment_id?:string;content_id?:string;validation_evidence?:Record<string,unknown>;
  structural_characteristics?:Record<string,unknown>;scientific_limitations?:string[];
};
type Metrics = Record<string,number>;
type Observation = {input:number[];expected:number[];output:number[];held_out?:boolean;inspection_partition?:boolean};
type Candidate = {
  candidate_id:string;native_id?:string;attempt?:number;parent_id?:string|null;
  content_id?:string;evaluation_id?:string;lineage_kind?:string;
  metric_check?:string;parent_unavailable?:boolean;source:string;source_sha256:string;metrics:Metrics;
  iteration?:number|null;generation?:number|null;error?:string|null;checkpoints?:string[];
  matching_native_ids?:string[];inspection_error?:string;
  inspection?:{metrics:Metrics;observations:Observation[];comparators?:number[][];validation?:Record<string,number|boolean>};
};
type Dispositions = {
  execution_status?:string;
  computational_correctness?:string;
  evidence_completeness?:string;
  evidence_verification_status?:string;
  scientific_acceptance?:string;
  recorded_improvement?:{
    vs_seed?:boolean;
    vs_known_reference?:boolean;
    seed_comparators?:number|null;
    known_reference_comparators?:number|null;
    best_comparators?:number|null;
  };
  reference_comparison?:Record<string,unknown>;
  independent_verification?:Record<string,unknown>|null;
  reasons?:string[];
  note?:string;
};
type RunSummary = {run_id:string;status:string;benchmark_id:Benchmark;condition?:Condition;evolutionary_search?:boolean;model?:string|null;iterations?:number|null;samples?:number|null;error?:string|null};
type Run = RunSummary & {discovery_error?:string;discovery?:{
  candidates:Candidate[];attempts:Candidate[];best_candidate_id:string|null;
  warnings:string[];evaluator_matches_manifest:boolean;validation_available:boolean;
  baseline?:{source:string;source_sha256:string;inspection:{metrics:Metrics;validation?:Record<string,number|boolean>}}|null;
  attempt_ledger_present:boolean;lineage_coverage:string;manifest?:Record<string,unknown>|null;
  condition?:Condition;evolutionary_search?:boolean;
  dispositions?:Dispositions|null;
  seal_identity?:string|null;
  evidence_inventory_verification?:{status?:string;ok?:boolean;missing?:string[];modified?:string[];inconsistent?:string[]}|null;
  known_reference?:{
    reference_id?:string;comparators?:number;construction?:string;evolutionary_discovery?:boolean;
    source_sha256?:string;verification?:Record<string,unknown>;
  }|null;
  lineage_kind?:string;
}};
type ComparisonPackage = {
  conditions?:Record<string,{label?:string;comparators?:number;run_id?:string;status?:string;metrics?:Metrics;evolutionary_search?:boolean}>;
  scientific_assessment?:{evolutionary_advantage_claimed?:boolean;note?:string};
  export_path?:string;
};
const endpoint="/api/representation/openevolve";
const isActive=(s:string)=>s==="running"||s==="queued";
const fmt=(n:number|boolean|undefined|null)=>typeof n==="number"?Number(n.toPrecision(5)).toString():typeof n==="boolean"?String(n):"—";
const label=(c:Candidate)=>c.native_id?c.native_id.slice(0,12):"Attempt "+c.attempt;

async function read<T>(url:string,signal?:AbortSignal):Promise<T>{
  const response=await fetch(url,{signal});
  if(!response.ok)throw Error("Request failed: "+response.status);
  return await response.json() as T;
}

function MetricTable({metrics}:{metrics:Record<string,number|boolean>}){
  return <dl className="unified-readout">{Object.entries(metrics).map(([key,value])=>
    <div className="observation-field" key={key}><dt>{key.replaceAll("_"," ")}</dt><dd>{fmt(value)}</dd></div>)}</dl>;
}

function Network({candidate,observation}:{candidate:Candidate;observation:Observation|undefined}){
  const pairs=candidate.inspection?.comparators;
  if(!pairs)return null;
  const width=Math.max(500,100+pairs.length*23);
  const y=(i:number)=>24+i*30;
  return <div style={{overflowX:"auto"}} data-testid="discovery-network">
    <svg viewBox={"0 0 "+width+" 270"} width={width} height={270} role="img" aria-label="Selected candidate comparator network">
      {Array.from({length:8},(_,i)=><g key={i}><line x1="40" y1={y(i)} x2={width-40} y2={y(i)} stroke="currentColor" opacity=".4"/>
        <text x="8" y={y(i)+4} fontSize="12" fill="currentColor">{observation?.input[i]??i}</text>
        <text x={width-30} y={y(i)+4} fontSize="12" fill="currentColor">{observation?.output[i]??"—"}</text></g>)}
      {pairs.map(([a,b],i)=><g key={i} stroke="#52bfa7" fill="#52bfa7">
        <line x1={50+i*23} x2={50+i*23} y1={y(a)} y2={y(b)} strokeWidth="2"/>
        <circle cx={50+i*23} cy={y(a)} r="4"/><circle cx={50+i*23} cy={y(b)} r="4"/>
      </g>)}
    </svg>
    <p className="hint">{pairs.length} recorded comparator operations, left to right. Inputs and outputs belong to the selected case.</p>
  </div>;
}

function History({records,selected,onSelect,ledger,title}:{records:Candidate[];selected:string;onSelect:(id:string)=>void;ledger:boolean;title:string}){
  const ordered=ledger?records:records.filter(c=>typeof c.iteration==="number").sort((a,b)=>(a.iteration??0)-(b.iteration??0));
  const scored=ordered.filter(c=>typeof c.metrics.combined_score==="number");
  const xval=(c:Candidate)=>ledger?c.attempt??0:c.iteration??0;
  const minX=Math.min(0,...scored.map(xval)),maxX=Math.max(1,...scored.map(xval));
  const maxY=Math.max(1,...scored.map(c=>c.metrics.combined_score));
  const x=(c:Candidate)=>36+((xval(c)-minX)/Math.max(1,maxX-minX))*570;
  const y=(c:Candidate)=>125-c.metrics.combined_score/maxY*105;
  return <section className="validation-card" data-testid="discovery-history">
    <h3>{title}</h3>
    <p className="hint">{ledger?"Recorded evaluator invocations, including failures.":"Native checkpoint iterations only; omitted attempts are unknown."} Select a record to inspect its computation.</p>
    {scored.length>0?<svg viewBox="0 0 640 155" width="100%" role="img" aria-label="Recorded candidate fitness">
      <path d="M36 16 V125 H615" fill="none" stroke="currentColor" opacity=".45"/>
      <text x="4" y="22" fill="currentColor" fontSize="10">{fmt(maxY)}</text>
      <text x="10" y="128" fill="currentColor" fontSize="10">0</text>
      <text x="320" y="149" textAnchor="middle" fill="currentColor" fontSize="11">{ledger?"Evaluator attempt":"Native iteration"}</text>
      {scored.map(c=><circle key={c.candidate_id} cx={x(c)} cy={y(c)} r={selected===c.candidate_id?6:3.5}
        fill={selected===c.candidate_id?"#e6bd65":"#52bfa7"}><title>{label(c)} · {fmt(c.metrics.combined_score)}</title></circle>)}
    </svg>:<p>No recorded fitness points.</p>}
    <div style={{maxHeight:180,overflow:"auto"}}>{ordered.map(c=><button key={c.candidate_id} type="button"
      className="secondary" aria-pressed={selected===c.candidate_id} onClick={()=>onSelect(c.candidate_id)}>
      {label(c)} · {fmt(c.metrics.combined_score)}{c.error?" · rejected":""}
    </button>)}</div>
  </section>;
}

function DispositionPanel({detail}:{detail:NonNullable<Run["discovery"]>}){
  const d=detail.dispositions??{};
  const improvement=d.recorded_improvement??{};
  const inv=detail.evidence_inventory_verification;
  return <section className="validation-card" data-testid="discovery-dispositions">
    <h4>Scientific dispositions</h4>
    <dl className="unified-readout">
      <div className="observation-field"><dt>Execution status</dt><dd data-testid="disp-execution">{d.execution_status??"—"}</dd></div>
      <div className="observation-field"><dt>Computational correctness</dt><dd data-testid="disp-correctness">{d.computational_correctness??"—"}</dd></div>
      <div className="observation-field"><dt>Evidence completeness</dt><dd data-testid="disp-evidence-completeness">{d.evidence_completeness??"—"}</dd></div>
      <div className="observation-field"><dt>Evidence integrity</dt><dd data-testid="disp-evidence">{d.evidence_verification_status??"—"}</dd></div>
      <div className="observation-field"><dt>Improvement vs seed</dt><dd data-testid="disp-improve-seed">{fmt(improvement.vs_seed)}</dd></div>
      <div className="observation-field"><dt>Improvement vs known reference</dt><dd data-testid="disp-improve-ref">{fmt(improvement.vs_known_reference)}</dd></div>
      <div className="observation-field"><dt>Scientific acceptance</dt><dd data-testid="disp-acceptance">{d.scientific_acceptance??"—"}</dd></div>
      <div className="observation-field"><dt>Evidence seal identity</dt><dd className="mono" data-testid="disp-seal" style={{overflowWrap:"anywhere"}}>{detail.seal_identity??"—"}</dd></div>
    </dl>
    <h4>Comparator references</h4>
    <dl className="unified-readout">
      <div className="observation-field"><dt>Seed comparators</dt><dd>{fmt(improvement.seed_comparators)}</dd></div>
      <div className="observation-field"><dt>Known reference</dt><dd>{detail.known_reference?.reference_id??"—"} · {fmt(detail.known_reference?.comparators??improvement.known_reference_comparators)} CE</dd></div>
      <div className="observation-field"><dt>Native best</dt><dd>{fmt(improvement.best_comparators)}</dd></div>
    </dl>
    <p className="hint">Known reference is a literature Batcher construction, not an evolutionary discovery.</p>
    {d.independent_verification&&<>
      <h4>Independent verification</h4>
      <MetricTable metrics={Object.fromEntries(Object.entries(d.independent_verification).filter(([,v])=>typeof v==="number"||typeof v==="boolean")) as Record<string,number|boolean>}/>
    </>}
    {inv&&<p className="hint" data-testid="disp-inventory">Inventory {inv.status??"unknown"}
      {(inv.missing?.length)?` · missing ${inv.missing.length}`:""}
      {(inv.modified?.length)?` · modified ${inv.modified.length}`:""}
    </p>}
    {d.reasons&&d.reasons.length>0&&<p className="hint">{d.reasons.join("; ")}</p>}
  </section>;
}

export function DiscoveryWorkbench({perspective}:{perspective:PerspectiveId}){
  const discoverySelection=useWorkbench(s=>s.discoverySelection);
  const setDiscoverySelection=useWorkbench(s=>s.setDiscoverySelection);
  const revalidateDiscoverySelection=useWorkbench(s=>s.revalidateDiscoverySelection);
  const benchmark=(discoverySelection.benchmark_id??"sorting") as Benchmark;
  const supportsConditions=benchmark==="sorting"||benchmark==="compression"||benchmark==="composition";
  const condition=((supportsConditions?discoverySelection.condition:CONDITION_EVOLUTIONARY)??CONDITION_EVOLUTIONARY) as Condition;
  const runId=discoverySelection.run_id??"";
  const candidateId=discoverySelection.candidate_id??"";
  const sample=discoverySelection.observation_index??0;
  const knowledgeId=discoverySelection.knowledge_artifact_id??"";
  const [runs,setRuns]=useState<RunSummary[]>([]);
  const [run,setRun]=useState<Run|null>(null);
  const [iterations,setIterations]=useState(condition==="llm_sample"?3:20);
  const [model,setModel]=useState("qwen2.5-coder:7b");
  const [starting,setStarting]=useState(false);
  const [cli,setCli]=useState<boolean|null>(null);
  const [globalActive,setGlobalActive]=useState(false);
  const [refresh,setRefresh]=useState(0);
  const [error,setError]=useState("");
  const [comparison,setComparison]=useState<ComparisonPackage|null>(null);
  const [knowledge,setKnowledge]=useState<KnowledgeItem[]>([]);
  const [knowledgeDetail,setKnowledgeDetail]=useState<Record<string,unknown>|null>(null);
  const maxIterations=benchmark==="sorting"?40:(benchmark==="compression"||benchmark==="composition")?20:10;
  const effectiveCondition=supportsConditions?condition:CONDITION_EVOLUTIONARY;

  useEffect(()=>{void revalidateDiscoverySelection();},[revalidateDiscoverySelection]);

  useEffect(()=>{
    const controller=new AbortController();
    void read<{items:RunSummary[];cli_available:boolean;active_job?:boolean}>(
      endpoint+"/runs?benchmark="+benchmark+"&condition="+effectiveCondition,controller.signal)
      .then(body=>{
        if(controller.signal.aborted)return;
        setRuns(body.items);setCli(body.cli_available);setGlobalActive(body.active_job??false);
        if(!runId&&body.items[0]?.run_id){
          setDiscoverySelection({run_id:body.items[0].run_id,candidate_id:null,evaluation_id:null,evidence_seal_id:null});
        }
      }).catch(e=>{if(!controller.signal.aborted)setError(String(e))});
    return ()=>controller.abort();
  },[benchmark,effectiveCondition,refresh,runId,setDiscoverySelection]);

  useEffect(()=>{
    const kind=benchmark==="composition"?"composition":"sorting";
    void read<{latest:ComparisonPackage|null;composition_latest?:ComparisonPackage|null}>(
      "/api/discovery/comparison?kind="+kind)
      .then(body=>setComparison(benchmark==="composition"?(body.composition_latest??body.latest):body.latest))
      .catch(()=>setComparison(null));
  },[refresh,benchmark]);

  useEffect(()=>{
    const controller=new AbortController();
    void read<{items:KnowledgeItem[]}>("/api/discovery/knowledge",controller.signal)
      .then(body=>{if(!controller.signal.aborted)setKnowledge(body.items??[])})
      .catch(()=>{if(!controller.signal.aborted)setKnowledge([])});
    return ()=>controller.abort();
  },[refresh]);

  useEffect(()=>{
    if(!knowledgeId){setKnowledgeDetail(null);return}
    const controller=new AbortController();
    void read<Record<string,unknown>>("/api/discovery/knowledge/"+encodeURIComponent(knowledgeId),controller.signal)
      .then(body=>{if(!controller.signal.aborted)setKnowledgeDetail(body)})
      .catch(()=>{if(!controller.signal.aborted)setKnowledgeDetail(null)});
    return ()=>controller.abort();
  },[knowledgeId,refresh]);

  useEffect(()=>{
    if(!runId)return;
    const controller=new AbortController();
    let timer:number|undefined;
    async function poll(){
      try{
        const data=await read<Run>(endpoint+"/runs/"+encodeURIComponent(runId),controller.signal);
        if(controller.signal.aborted)return;
        if(data.run_id!==runId||data.benchmark_id!==benchmark)throw Error("Run identity mismatch");
        setRun(data);setError("");
        setRuns(previous=>[data,...previous.filter(r=>r.run_id!==data.run_id)]);
        if(data.discovery?.seal_identity){
          setDiscoverySelection({evidence_seal_id:data.discovery.seal_identity});
        }
        if(isActive(data.status))timer=window.setTimeout(()=>void poll(),1500);
        else setGlobalActive(false);
      }catch(e){if(!controller.signal.aborted){setError(String(e));timer=window.setTimeout(()=>void poll(),3000)}}
    }
    void poll();
    return ()=>{controller.abort();if(timer!==undefined)window.clearTimeout(timer)};
  },[runId,benchmark,refresh,setDiscoverySelection]);

  function chooseRun(id:string){
    setRun(null);setError("");
    setDiscoverySelection({run_id:id||null,candidate_id:null,evaluation_id:null,observation_index:0,evidence_seal_id:null});
  }
  function chooseBenchmark(b:Benchmark){
    chooseRun("");setRuns([]);setCli(null);setIterations(b==="sorting"?20:5);
    setDiscoverySelection({
      benchmark_id:b,
      experiment_id:experimentForBenchmark(b),
      condition:CONDITION_EVOLUTIONARY,
      run_id:null,candidate_id:null,evaluation_id:null,observation_index:0,evidence_seal_id:null,knowledge_artifact_id:null,
    });
  }
  function chooseCondition(c:Condition){
    chooseRun("");setRuns([]);setIterations(c==="llm_sample"?3:20);
    setDiscoverySelection({condition:c as DiscoveryCondition,run_id:null,candidate_id:null,evaluation_id:null,observation_index:0,evidence_seal_id:null});
  }
  function chooseCandidate(id:string){
    const rec=[...(run?.discovery?.candidates??[]),...(run?.discovery?.attempts??[])].find(c=>c.candidate_id===id);
    setDiscoverySelection({candidate_id:id,evaluation_id:rec?.evaluation_id??null,observation_index:0});
  }

  async function start(){
    setStarting(true);setError("");
    try{
      const response=await fetch(endpoint+"/run",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({
          benchmark,
          iterations,
          model,
          condition:effectiveCondition,
          samples:effectiveCondition==="llm_sample"?iterations:undefined,
        })});
      if(!response.ok)throw Error("Launch failed: "+response.status+" "+await response.text());
      const data=await response.json() as Run;
      if(data.benchmark_id!==benchmark||!data.run_id)throw Error("Launch identity mismatch");
      chooseRun(data.run_id);
      setRuns(previous=>[data,...previous.filter(r=>r.run_id!==data.run_id)]);
      setRun(data);
    }catch(e){setError(String(e))}
    finally{setStarting(false)}
  }

  const active=run?.run_id===runId&&run.benchmark_id===benchmark?run:null;
  const detail=active?.discovery;
  const native=detail?.candidates??[],attempts=detail?.attempts??[];
  const all=[...native,...attempts];
  const candidate=all.find(c=>c.candidate_id===candidateId)??all.find(c=>c.candidate_id===detail?.best_candidate_id)??native[0]??attempts[0];
  const parent=native.find(c=>c.native_id===candidate?.parent_id);
  const observations=candidate?.inspection?.observations??[];
  const observation=observations[sample];
  const busy=starting||globalActive||runs.some(r=>isActive(r.status));
  const selected=candidate?.candidate_id??"";
  return <section className="unified-experiment" data-testid="discovery-workbench">
    <header className="unified-experiment-bar">
      <div><small>EVOSTRATEGY / NATIVE PROGRAM EVOLUTION</small>
        <h2>{benchmark==="sorting"?"Discover a compact sorting algorithm":benchmark==="compression"?"Lossless reconstruction efficiency":benchmark==="composition"?"Computational composition and generalization":"Scalar expression positive control"}</h2>
        <span className="mono" data-testid="discovery-run-id">{active?.run_id||runId||"No recorded run selected"}</span></div>
      <div className="lab-controls">
        <label>Research problem <select data-testid="discovery-benchmark" value={benchmark} disabled={starting}
          onChange={e=>chooseBenchmark(e.target.value as Benchmark)}>
          <option value="sorting">Eight-wire sorting network</option>
          <option value="compression">Lossless reconstruction</option>
          <option value="composition">Typed composition / generalization</option>
          <option value="scalar">Scalar expression (control)</option>
        </select></label>
        {supportsConditions&&<label>Condition <select data-testid="discovery-condition" value={condition} disabled={starting}
          onChange={e=>chooseCondition(e.target.value as Condition)}>
          <option value="evolutionary">{CONDITION_LABELS.evolutionary}</option>
          <option value="llm_sample">{CONDITION_LABELS.llm_sample}</option>
        </select></label>}
        <label>Ollama model <input value={model} disabled={busy} onChange={e=>setModel(e.target.value)}/></label>
        <label>{effectiveCondition==="llm_sample"?"Samples":"Iterations"} <input type="number" min={1} max={effectiveCondition==="llm_sample"?8:maxIterations} step={1} value={iterations} disabled={busy}
          onChange={e=>setIterations(Math.max(1,Math.min(effectiveCondition==="llm_sample"?8:maxIterations,Math.trunc(Number(e.target.value)||1))))}/></label>
        <button type="button" data-testid="discovery-start" disabled={busy||cli!==true||!model.trim()} onClick={()=>void start()}>
          {starting?"Launching…":effectiveCondition==="llm_sample"?"Run independent sample":"Run native OpenEvolve"}
        </button>
        <button type="button" className="secondary" data-testid="discovery-refresh" onClick={()=>setRefresh(n=>n+1)}>Refresh archive</button>
        <label>Run <select data-testid="discovery-run-select" value={runId} onChange={e=>chooseRun(e.target.value)} disabled={starting}>
          <option value="">Select recorded run</option>{runs.map(r=><option key={r.run_id} value={r.run_id}>{r.run_id} · {r.status}</option>)}
        </select></label>
      </div>
    </header>
    <p className="hint">{benchmark==="sorting"?(effectiveCondition==="llm_sample"?"Independent LLM proposals under the same sorting evaluator and evidence rules. This is not evolutionary search and does not invent lineage.":"Evolutionary OpenEvolve search. Fitness requires exhaustive correctness on all 256 binary inputs before any compactness credit. Binary index partitions are inspection readouts only — not held-out validation datasets."):benchmark==="compression"?(effectiveCondition==="llm_sample"?"Independent LLM codec proposals under the same lossless evaluator. Exact reconstruction is required before efficiency credit.":"Evolutionary OpenEvolve search over bounded codec specifications. Exact reconstruction of synthetic fixtures is mandatory before representation-efficiency credit."):benchmark==="composition"?(effectiveCondition==="llm_sample"?"Independent LLM typed compositions. Development fixtures only for scoring; assessment measures generalization. Syntactic novelty is not computational benefit.":"Compose typed reversible transforms. Exact reconstruction required; header overhead counted. Assessment corpora are withheld from fitness."):"Evolve the arithmetic expression. This is an integration control, not algorithmic general intelligence."}
      {" "}Candidate Python is never executed as a program. General discovery and generated-policy execution remain HOLD.</p>
    <section className="validation-card" data-testid="discovery-knowledge-catalog">
      <h3>Computational knowledge</h3>
      <p className="hint">Persistent content-addressed artifacts independent of runs. Statuses distinguish reference, proposed, evolutionary, independently verified and scientifically accepted findings.</p>
      <label>Artifact <select data-testid="discovery-knowledge-select" value={knowledgeId}
        onChange={e=>setDiscoverySelection({knowledge_artifact_id:e.target.value||null})}>
        <option value="">Select persistent artifact</option>
        {knowledge.map(item=><option key={item.knowledge_artifact_id} value={item.knowledge_artifact_id}>
          {KNOWLEDGE_STATUS_LABELS[item.scientific_status??""]??item.scientific_status} · {item.knowledge_artifact_id.slice(0,18)}
        </option>)}
      </select></label>
      {knowledgeDetail&&<dl className="unified-readout" data-testid="discovery-knowledge-detail">
        <div className="observation-field"><dt>Status</dt><dd>{KNOWLEDGE_STATUS_LABELS[String(knowledgeDetail.scientific_status)]??String(knowledgeDetail.scientific_status)}</dd></div>
        <div className="observation-field"><dt>Content identity</dt><dd className="mono">{String(knowledgeDetail.content_id??"—")}</dd></div>
        <div className="observation-field"><dt>Kind</dt><dd>{String(knowledgeDetail.artifact_kind??"—")}</dd></div>
        <div className="observation-field"><dt>Experiment</dt><dd>{String(knowledgeDetail.experiment_id??"—")}</dd></div>
      </dl>}
      {knowledgeDetail&&Array.isArray(knowledgeDetail.scientific_limitations)&&<p className="hint">{(knowledgeDetail.scientific_limitations as string[]).join(" ")}</p>}
    </section>
    {cli===false&&<p role="status">Native OpenEvolve is not available in the server environment.</p>}
    {globalActive&&!isActive(active?.status??"")&&<p role="status">A native job is active. Select its benchmark and run, or refresh the archive.</p>}
    {error&&<p role="alert" className="error-banner">{error}</p>}
    {active&&<p className="mono" data-testid="discovery-status">{active.status} · {CONDITION_LABELS[effectiveCondition]} · {active.model??"model unrecorded"} · {active.iterations??active.samples??"budget unrecorded"} {effectiveCondition==="llm_sample"?"samples":"iterations"} {active.error??""}</p>}
    {active?.discovery_error&&<p role="alert">{active.discovery_error}</p>}
    {benchmark==="sorting"&&comparison&&<section className="validation-card" data-testid="discovery-comparison">
      <h3>Comparative conditions</h3>
      <p className="hint">{comparison.scientific_assessment?.note??"Conditions share the same experiment context. Unsuccessful outcomes remain visible."}</p>
      <dl className="unified-readout">
        {Object.entries(comparison.conditions??{}).map(([key,value])=>
          <div className="observation-field" key={key}>
            <dt>{value.label??CONDITION_LABELS[key as DiscoveryCondition]??key}</dt>
            <dd>{value.comparators!=null?`${value.comparators} comparators`:value.status??"—"}{value.run_id?` · ${value.run_id}`:""}</dd>
          </div>)}
      </dl>
      <p className="hint">Evolutionary advantage claimed: {String(comparison.scientific_assessment?.evolutionary_advantage_claimed??false)}</p>
    </section>}
    <div className="unified-experiment-grid">
      <section className="lab-world" data-testid="discovery-world">
        <h3>Candidate computation</h3>
        {candidate?<><p className="mono" data-testid="discovery-candidate-id">{candidate.candidate_id}</p>
          {observations.length>0?<><label>Observation <select data-testid="discovery-observation" value={sample} onChange={e=>setDiscoverySelection({observation_index:Number(e.target.value)})}>
            {observations.map((o,i)=><option key={i} value={i}>{o.held_out||o.inspection_partition?"Post-run review":"Inspection sample"} {i+1} · [{o.input.join(", ")}]</option>)}</select></label>
            {observation&&<dl className="unified-readout" data-testid="discovery-observation-readout">
              <div className="observation-field"><dt>Input</dt><dd>{observation.input.join(", ")}</dd></div>
              <div className="observation-field"><dt>Reference output</dt><dd>{observation.expected.join(", ")}</dd></div>
              <div className="observation-field"><dt>Candidate output</dt><dd>{observation.output.join(", ")}</dd></div>
            </dl>}
            <Network candidate={candidate} observation={observation}/>
            <p className="hint">Recomputed by the trusted benchmark evaluator matching the run manifest. Exhaustive fitness is independent of these sample views.</p></>:<p className="hint">No verified computation replay for this record. {candidate.inspection_error??candidate.error??""}</p>}
          <History records={attempts.length?attempts:native} selected={selected} onSelect={chooseCandidate} ledger={attempts.length>0}
            title={historyLabel(detail?.lineage_kind==="independent_sample"||effectiveCondition==="llm_sample"?"llm_sample":"evolutionary")}/>
        </>:<p>No candidate evidence yet. Launch a native run or select a recorded experiment.</p>}
      </section>
      <aside className="unified-context-inspector" data-testid="discovery-inspector">
        <h3>{perspective==="world"?"Representation inspector":perspective==="engineering"?"Computational engineering":"Experimental evidence"}</h3>
        {detail&&<DispositionPanel detail={detail}/>}
        {candidate&&<><label>Candidate <select data-testid="discovery-candidate" value={selected} onChange={e=>chooseCandidate(e.target.value)}>
          <optgroup label={effectiveCondition==="llm_sample"?"Independent proposals":"Native programs"}>{native.map(c=><option key={c.candidate_id} value={c.candidate_id}>{label(c)}{c.candidate_id===detail?.best_candidate_id?" · recorded best":""}</option>)}</optgroup>
          <optgroup label="Evaluator invocations">{attempts.map(c=><option key={c.candidate_id} value={c.candidate_id}>{label(c)} · {fmt(c.metrics.combined_score)}{c.error?" · rejected":""}</option>)}</optgroup>
        </select></label>
        <h4>Recorded fitness</h4><MetricTable metrics={candidate.metrics}/>
        {detail?.baseline&&<><h4>Launch seed</h4><MetricTable metrics={detail.baseline.inspection.metrics}/>
          <p className="hint">Seed comparison is separate from the known 19-comparator literature reference.</p></>}
        {candidate.error&&<p role="status">{candidate.error}</p>}
        <h4>Source</h4><pre className="mono" data-testid="discovery-source" style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{candidate.source||"Source unavailable"}</pre>
        {perspective==="engineering"&&<section className="validation-card" data-testid="discovery-lineage">
          <h4>{effectiveCondition==="llm_sample"?"Independent proposal record":"Recorded program ancestry"}</h4>
          <p>Content identity: {candidate.content_id??candidate.source_sha256??"Unavailable"}</p>
          <p>Evaluation identity: {candidate.evaluation_id??candidate.candidate_id}</p>
          <p>Native program identity: {candidate.native_id??"Not assigned"}</p>
          {effectiveCondition==="llm_sample"
            ?<p className="hint">Independent samples do not fabricate parent relationships or evolutionary history. Identical source bytes share one content identity and keep separate evaluation identities.</p>
            :<><p>Parent: {candidate.parent_id??"Not recorded"} {candidate.parent_unavailable?"(source unavailable)":""}</p>
              {parent&&<><button type="button" className="secondary" onClick={()=>chooseCandidate(parent.candidate_id)}>Inspect parent</button><h4>Parent source (comparison)</h4><pre className="mono" style={{whiteSpace:"pre-wrap"}}>{parent.source}</pre></>}
              {candidate.matching_native_ids&&<p>Exact source matches: {candidate.matching_native_ids.join(", ")||"None recorded"}. Matching bytes do not prove ancestry.</p>}
              <p className="hint">{detail?.lineage_coverage}</p></>}
        </section>}
        {perspective==="evidence"&&<section className="validation-card" data-testid="discovery-validation">
          <h4>Post-run validation</h4>
          {candidate.inspection?.validation?<MetricTable metrics={candidate.inspection.validation}/>:<p>Unavailable until a completed, evaluator-matched run.</p>}
          <h4>Recorded source identity</h4><p className="mono" style={{overflowWrap:"anywhere"}}>{candidate.content_id??candidate.source_sha256}</p>
          <p>Evaluator matches manifest: {String(detail?.evaluator_matches_manifest??false)}</p>
          <p>Recorded vs recomputed training metrics: {candidate.metric_check??"unavailable"}</p>
          {candidate.metric_check==="mismatch"&&<p role="alert">Recorded and recomputed metrics disagree; withhold acceptance.</p>}
          {detail?.baseline?.inspection.validation&&<><h4>Seed post-run validation</h4><MetricTable metrics={detail.baseline.inspection.validation}/></>}
          {candidate.inspection&&<><h4>Recomputed training metrics</h4><MetricTable metrics={candidate.inspection.metrics}/></>}
          <p className="hint">Binary partitions are inspection readouts. Acceptance requires sealed evidence and verified improvement; it is never inferred from the native best pointer alone.</p>
        </section>}
        </>}
        {detail&&<details><summary>Evidence coverage and run provenance</summary>
          <p>{native.length} {effectiveCondition==="llm_sample"?"proposals":"native programs"} · {attempts.length} evaluator invocations. Archive coverage may be incomplete.</p>
          {detail.warnings.map((w,i)=><p key={i} className="hint">{w}</p>)}
          <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(detail.manifest,null,2)}</pre>
        </details>}
      </aside>
    </div>
  </section>;
}
