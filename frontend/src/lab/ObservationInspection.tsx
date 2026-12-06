import type {ReactNode} from "react";
export type EvidenceIdentity={protocol:"representation"|"sensing";recordId:string;contentHash:string};
export type ObservationIdentity =
 | (EvidenceIdentity & {protocol:"representation";split:"training"|"held_out";index:number})
 | (EvidenceIdentity & {protocol:"sensing";condition:string;seed:number;sample:number;channel:string});
export type ObservationField={label:string;value:ReactNode};
export const observationKey=(o:ObservationIdentity)=>JSON.stringify(o.protocol==="representation"?[o.protocol,o.recordId,o.contentHash,o.split,o.index]:[o.protocol,o.recordId,o.contentHash,o.condition,o.seed,o.sample,o.channel]);
export function ObservationReadout({identity,fields,testId}:{identity:ObservationIdentity;fields:ObservationField[];testId:string}){
 return <div className="observation-readout" data-testid="shared-observation-readout" data-observation-key={observationKey(identity)}>
  <dl className="unified-readout" data-testid={testId}>{fields.map(({label,value})=><div className="observation-field" key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
  <details className="observation-origin"><summary>Observation identity</summary><p className="mono">{identity.recordId}</p><p className="mono">SHA-256: {identity.contentHash||"Unavailable"}</p><p className="hint">{identity.protocol==="representation"?identity.split+" / "+identity.index:identity.condition+" / seed "+identity.seed+" / sample "+identity.sample+" / "+identity.channel}</p></details>
 </div>;
}
export function RecordedIndex({label,index,count,onChange,testId}:{label:string;index:number;count:number;onChange:(i:number)=>void;testId:string}){
 if(count<1)return <p className="hint">No recorded indices.</p>;
 const valid=Number.isInteger(index)&&index>=0&&index<count;
 const update=(i:number)=>{if(Number.isInteger(i)&&i>=0&&i<count)onChange(i);};
 return <div className="recorded-index" data-testid="recorded-index">
  <label>{label} {valid?index:"—"} <input type="range" data-testid={testId} min={0} max={count-1} step={1} value={valid?index:0} disabled={!valid} onChange={e=>update(Number(e.target.value))}/></label>
  <button type="button" className="secondary" aria-label={"Previous "+label.toLowerCase()} disabled={!valid||index===0} onClick={()=>update(index-1)}>←</button>
  <button type="button" className="secondary" aria-label={"Next "+label.toLowerCase()} disabled={!valid||index===count-1} onClick={()=>update(index+1)}>→</button>
  <small>{count} recorded indices</small>
 </div>;
}
