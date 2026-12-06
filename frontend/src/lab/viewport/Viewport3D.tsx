import {useMemo,useState} from "react";
import {projectFaces,type Camera,type Face} from "./geometry";
export function MeshFaces({faces,camera,testId}:{faces:Face[];camera:Camera;testId?:string}){
 const projected=useMemo(()=>projectFaces(faces,camera),[faces,camera]);
 return <g data-testid={testId}>{projected.map(p=><polygon key={p.i} points={p.points} fill={p.face.color} stroke={p.face.stroke||p.face.color} strokeWidth=".55" strokeLinejoin="round"/>)}</g>;
}
export function useOrbit(initialYaw=-18,initialPitch=24){
 const [yaw,setYaw]=useState(initialYaw),[pitch,setPitch]=useState(initialPitch);
 return {yaw,pitch,setYaw,setPitch,reset:()=>{setYaw(initialYaw);setPitch(initialPitch);}};
}
export function CameraControls({orbit}:{orbit:ReturnType<typeof useOrbit>}){
 return <div className="robot-camera" data-testid="shared-camera-controls"><label>Camera orbit <input aria-label="Camera orbit" type="range" min="-60" max="60" step="1" value={orbit.yaw} onChange={e=>orbit.setYaw(Number(e.target.value))}/><output>{orbit.yaw}°</output></label><label>Elevation <input aria-label="Camera elevation" type="range" min="12" max="48" step="1" value={orbit.pitch} onChange={e=>orbit.setPitch(Number(e.target.value))}/><output>{orbit.pitch}°</output></label><button className="secondary" type="button" onClick={orbit.reset}>Reset camera</button></div>;
}
