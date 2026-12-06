// Presentation-only geometry. No simulation state or experiment-specific calculations.
export type Vec=[number,number,number];
export type Face={vertices:Vec[];color:string;stroke?:string};
export type Camera={yaw:number;pitch:number;cx:number;cy:number;scale:number;centerY?:number};
export function project(v:Vec,c:Camera){
 const a=c.yaw*Math.PI/180,b=c.pitch*Math.PI/180;
 const x=Math.cos(a)*v[0]-Math.sin(a)*v[2],z=Math.sin(a)*v[0]+Math.cos(a)*v[2],y=v[1]-(c.centerY??0);
 return {x:c.cx+c.scale*x,y:c.cy-c.scale*(Math.cos(b)*y-Math.sin(b)*z),depth:Math.cos(b)*z+Math.sin(b)*y};
}
export function projectedLine(a:Vec,b:Vec,c:Camera){const p=project(a,c),q=project(b,c);return {x1:p.x,y1:p.y,x2:q.x,y2:q.y};}
export function projectFaces(faces:Face[],camera:Camera){
 return faces.map((face,i)=>{
  const points=face.vertices.map(v=>project(v,camera));
  return {i,face,points:points.map(p=>p.x.toFixed(2)+","+p.y.toFixed(2)).join(" "),depth:points.reduce((s,p)=>s+p.depth,0)/points.length};
 }).sort((a,b)=>a.depth-b.depth||a.i-b.i);
}
export function mix(hex:string,factor:number){
 const v=parseInt(hex.slice(1),16);
 const part=(n:number)=>Math.max(0,Math.min(255,Math.round(n*factor))).toString(16).padStart(2,"0");
 return "#"+part((v>>16)&255)+part((v>>8)&255)+part(v&255);
}
export function box(faces:Face[],center:Vec,size:Vec,color:string){
 const [x,y,z]=center,[a,b,c]=size.map(v=>v/2);
 const v:Vec[]=[[x-a,y-b,z-c],[x+a,y-b,z-c],[x+a,y+b,z-c],[x-a,y+b,z-c],[x-a,y-b,z+c],[x+a,y-b,z+c],[x+a,y+b,z+c],[x-a,y+b,z+c]];
 const sides=[[0,1,2,3],[1,5,6,2],[5,4,7,6],[4,0,3,7],[3,2,6,7],[0,4,5,1]];
 sides.forEach((indices,i)=>faces.push({vertices:indices.map(j=>v[j]),color:mix(color,[.70,.84,1,.78,1.15,.52][i]),stroke:mix(color,.59)}));
}
export function cylinder(faces:Face[],center:Vec,r:number,length:number,axis:"x"|"y"|"z",color:string){
 const n=20;
 const rings:Vec[][]=[-1,1].map(sign=>Array.from({length:n},(_,i)=>{
  const a=i*2*Math.PI/n,u=Math.cos(a)*r,v=Math.sin(a)*r,w=sign*length/2;
  const p:Vec=axis==="x"?[w,u,v]:axis==="y"?[u,w,v]:[u,v,w];
  return [center[0]+p[0],center[1]+p[1],center[2]+p[2]];
 }));
 for(let i=0;i<n;i++){const j=(i+1)%n;faces.push({vertices:[rings[0][i],rings[0][j],rings[1][j],rings[1][i]],color:mix(color,.68+.32*(1+Math.sin(i*2*Math.PI/n))/2)});}
 for(const ring of rings)faces.push({vertices:ring,color:mix(color,.86),stroke:mix(color,.60)});
}
