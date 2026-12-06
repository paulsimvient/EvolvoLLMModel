import type {ReactNode} from "react";

export type EvidenceFacet={label:string;status:"Recorded"|"Independently checked"|"Unavailable"|"Not established"|"Not applicable"|"Conflicting";detail:ReactNode};

/** Inspection of existing records only. No cross-experiment identity inference. */
export function ResearchAssessment({scope,identity,facets,testId}:{scope:string;identity:string;facets:EvidenceFacet[];testId:string}){
 return <section data-testid={testId}>
  <h3>Representation and evidence</h3>
  <p className="hint">{scope}</p>
  <p className="hint mono" style={{overflowWrap:"anywhere"}} data-testid="research-record-identity">{identity}</p>
  <dl className="sci-dl">{facets.map(f=><div key={f.label} className="observation-field"><dt>{f.label}</dt><dd><strong>{f.status}</strong><div>{f.detail}</div></dd></div>)}</dl>
 </section>;
}
