import {useEffect,useRef,useState} from "react";
import type {RepBundle} from "./types";

type InventoryItem={experiment_id:string;error?:string};
export function useRepresentationSession(){
 const [bundle,setBundle]=useState<RepBundle|null>(null);
 const [inventory,setInventory]=useState<InventoryItem[]>([]);
 const [busy,setBusy]=useState(true);
 const [error,setError]=useState("");
 const active=useRef<AbortController|null>(null);
 async function request(run:boolean,id?:string){
  active.current?.abort();
  const c=new AbortController();active.current=c;
  setBusy(true);setError("");setBundle(null);
  try{
   let target=id;
   if(run){
    const r=await fetch("/api/representation/run",{method:"POST",signal:c.signal});
    if(!r.ok)throw new Error("Comparison failed: "+r.status);
    target=(await r.json()).experiment_id;
    if(typeof target!=="string"||!target)throw new Error("Missing experiment identity");
   }
   const list=await fetch("/api/representation/experiments",{signal:c.signal});
   if(!list.ok)throw new Error("Archive inventory unavailable: "+list.status);
   const items:InventoryItem[]=(await list.json()).items||[];
   if(c.signal.aborted)return;
   setInventory(items);
   // Read-only startup: use first valid inventory entry, not a claimed latest record.
   target=target||items.find(i=>!i.error)?.experiment_id;
   if(!target)return;
   const r=await fetch("/api/representation/experiments/"+encodeURIComponent(target)+"/bundle",{signal:c.signal});
   if(!r.ok)throw new Error("Evidence bundle unavailable: "+r.status);
   const b=await r.json() as RepBundle;
   if(b.experiment.experiment_id!==target||b.graph.experiment_id!==target||
      !b.experiment.content_sha256||b.experiment.content_sha256!==b.graph.content_sha256||
      b.experiment.load_time_numerical_check?.status!=="verified")throw new Error("Evidence identity or verification mismatch");
   if(!c.signal.aborted)setBundle(b);
  }catch(e){if(!c.signal.aborted)setError(String(e));}
  finally{if(!c.signal.aborted){setBusy(false);active.current=null;}}
 }
 useEffect(()=>{void request(false);return()=>active.current?.abort();},[]);
 return {bundle,inventory,busy,error,run:()=>void request(true),load:(id:string)=>{if(id)void request(false,id);},refresh:()=>void request(false)};
}
