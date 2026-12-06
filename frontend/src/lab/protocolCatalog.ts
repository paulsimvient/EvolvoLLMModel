import type {PerspectiveId,ProtocolId} from "./types";

export type Capability="contextual"|"embedded"|"separate_archive"|"unavailable";
export type ProtocolDefinition={
 id:ProtocolId;label:string;testId:string;question:string;scope:string;
 defaultPerspective:PerspectiveId;history:string;selection:string;evidence:string;
 perspectives:Record<PerspectiveId,Capability>;
};
export const PROTOCOLS:readonly ProtocolDefinition[]=[
 {id:"discovery",label:"Program discovery",testId:"nav-discovery",question:"Can evolutionary search discover more useful computational structures than independent LLM sampling?",scope:"Allowlisted sorting/scalar benchmarks; evolutionary OpenEvolve vs independent LLM sampling; candidate source interpreted as data.",defaultPerspective:"world",history:"Evaluator attempts and recorded proposals",selection:"Benchmark + condition + run + candidate + observation",evidence:"Sealed dispositions, source identity, bounded replay; acceptance not inferred from best pointer",perspectives:{world:"contextual",engineering:"contextual",evidence:"contextual"}},
 {id:"representation",label:"Representation positive control",testId:"nav-representation",question:"How does changing computational structure change error under matched parameter counts?",scope:"Fixed synthetic least-squares comparison; no evolutionary discovery.",defaultPerspective:"world",history:"Training / held-out observation index",selection:"Validated bundle + representation + observation",evidence:"Complete numerical recomputation and bound graph",perspectives:{world:"contextual",engineering:"contextual",evidence:"contextual"}},
 {id:"sensing",label:"Stationary instruments",testId:"nav-sensing",question:"How does correlated measurement noise change the accuracy of an arithmetic mean?",scope:"Fixed synthetic measurements; geometry is presentation only.",defaultPerspective:"world",history:"Recorded sample index",selection:"Report + condition + seed + sample + channel",evidence:"Recorded fixed-protocol numerical verification",perspectives:{world:"embedded",engineering:"embedded",evidence:"embedded"}},
 {id:"lineage",label:"Program archive",testId:"nav-lineage",question:"What recorded structural and evaluation changes occurred across program artifacts?",scope:"Inert historical source; execution HOLD.",defaultPerspective:"engineering",history:"Native recorded iteration, run-scoped",selection:"Archive snapshot + run + program",evidence:"Recorded status, source differences, limited scalar check",perspectives:{world:"embedded",engineering:"embedded",evidence:"embedded"}},
 {id:"collective",label:"Collective estimation",testId:"nav-collective",question:"How does shared evidence change collective estimates?",scope:"Abstract fixed-rule estimation; validation archive is independent.",defaultPerspective:"engineering",history:"Recorded round index",selection:"Seed, condition, action prefix, round and agent",evidence:"Live-trial measurements; separate validation archive",perspectives:{world:"embedded",engineering:"embedded",evidence:"separate_archive"}},
 {id:"evolution",label:"Numerical search",testId:"nav-evolution",question:"How does the observed numerical candidate population change during search?",scope:"Fixed mathematical search, not structural code evolution.",defaultPerspective:"engineering",history:"Native numerical solver iteration",selection:"Numerical record + candidate / iteration",evidence:"Independent objective checks; separate archive selection",perspectives:{world:"embedded",engineering:"embedded",evidence:"separate_archive"}},
 {id:"geographic",label:"Environmental transport",testId:"nav-world",question:"How does a documented synthetic current transport passive particles?",scope:"Passive synthetic transport; independent session and clock.",defaultPerspective:"world",history:"Simulation step / time",selection:"Session + experiment + observation",evidence:"Recorded observations and synthetic assumptions",perspectives:{world:"embedded",engineering:"unavailable",evidence:"unavailable"}}
];
export const PERSPECTIVES:readonly {id:PerspectiveId;label:string;testId:string}[]=[
 {id:"world",label:"Experiment World",testId:"perspective-world"},
 {id:"engineering",label:"Computational Engineering",testId:"perspective-engineering"},
 {id:"evidence",label:"Experimental Evidence",testId:"perspective-evidence"}
];
export function definition(id:ProtocolId):ProtocolDefinition{
 const p=PROTOCOLS.find(p=>p.id===id);if(!p)throw Error("Unknown protocol");return p;
}
export type WorkbenchLocation={protocol:ProtocolId;perspective:PerspectiveId;archive:boolean};
export const INITIAL_LOCATION:WorkbenchLocation={protocol:"discovery",perspective:"world",archive:false};
export type NavigationAction={type:"protocol";id:ProtocolId}|{type:"perspective";id:PerspectiveId}|{type:"archive"};
export function navigate(current:WorkbenchLocation,action:NavigationAction):WorkbenchLocation{
 if(action.type==="protocol"){const p=definition(action.id);return current.protocol===p.id&&!current.archive?current:{protocol:p.id,perspective:p.defaultPerspective,archive:false};}
 if(action.type==="archive")return {protocol:"evolution",perspective:"evidence",archive:true};
 if(definition(current.protocol).perspectives[action.id]==="unavailable")return current;
 return {...current,perspective:action.id,archive:false};
}
