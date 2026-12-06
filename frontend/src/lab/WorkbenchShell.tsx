import {useEffect,useRef,type ReactNode} from "react";
import {definition,PROTOCOLS,type WorkbenchLocation,type NavigationAction} from "./protocolCatalog";
export function ExperimentExplorer({location,onNavigate}:{location:WorkbenchLocation;onNavigate:(a:NavigationAction)=>void}){
 const current=definition(location.protocol);
 return <aside className="experiment-explorer" data-testid="experiment-explorer">
  <div className="explorer-label">EXPERIMENTS</div>
  <nav className="experiment-catalog" aria-label="Protocols" data-testid="protocol-nav">
   {PROTOCOLS.map(p=><button type="button" key={p.id} data-testid={p.testId} className={"experiment-catalog-item"+(!location.archive&&location.protocol===p.id?" selected":"")} aria-current={!location.archive&&location.protocol===p.id?"page":undefined} onClick={()=>onNavigate({type:"protocol",id:p.id})}><strong>{p.label}</strong><small>{p.history}</small></button>)}
   <button type="button" data-testid="nav-analysis" className={"experiment-catalog-item archive-entry"+(location.archive?" selected":"")} aria-current={location.archive?"page":undefined} onClick={()=>onNavigate({type:"archive"})}><strong>Evidence archive</strong><small>Independent recorded studies</small></button>
  </nav>
  <details className="experiment-contract" data-testid="experiment-contract"><summary>Experiment contract</summary><dl><dt>Scope</dt><dd>{location.archive?"Independent evidence browser; not synchronized to a live selection.":current.scope}</dd><dt>Selection</dt><dd>{location.archive?"Archive-specific record selection":current.selection}</dd><dt>History</dt><dd>{location.archive?"Record-specific iteration or sample":current.history}</dd><dt>Evidence</dt><dd>{location.archive?"Archive-specific recorded checks and provenance":current.evidence}</dd></dl></details>
 </aside>;
}
export function IntegratedSurface({children,anchor}:{children:ReactNode;anchor?:string}){
 const root=useRef<HTMLDivElement|null>(null);const previous=useRef(anchor);
 useEffect(()=>{if(previous.current===anchor)return;previous.current=anchor;if(!anchor)return;const target=root.current?.querySelector<HTMLElement>(anchor);if(target&&target.getClientRects().length)target.scrollIntoView({block:"nearest"});},[anchor]);
 return <div className="integrated-surface" ref={root}>{children}</div>;
}
export function WorkbenchContext({location}:{location:WorkbenchLocation}){
 const p=definition(location.protocol);
 return <footer className="workbench-context" data-testid="workbench-context"><span><strong>{location.archive?"Evidence archive":p.label}</strong></span><span>{location.archive?"Independent record selection":p.history}</span><span data-testid="context-capability">{location.archive?"Archive view":p.perspectives[location.perspective].replaceAll("_"," ")}</span><span>Arbitrary generated-code execution: HOLD</span></footer>;
}
