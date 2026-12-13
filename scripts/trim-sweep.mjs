// X-Plane lab only. Adjust cockpit trim, with no direct force or path writes.
import { setTimeout as wait } from 'node:timers/promises'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
const target=Number(process.argv[2])
if(!(target>=100&&target<=160))throw Error('Set an indicated target speed in km/h')
const url='http://127.0.0.1:8086/api/v3/'
async function api(route,method='GET',payload){
 const res=await fetch(url+route,{method,headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(5000),body:JSON.stringify(payload)})
 const txt=await res.text()
 if(!res.ok) throw Error(txt.slice(0,200))
 return txt?JSON.parse(txt)?.data:null
}
const names={path:'sim/aircraft/view/acf_relative_path',clock:'sim/time/total_flight_time_sec',trim:'sim/cockpit2/controls/elevator_trim',roll:'sim/flightmodel/position/phi',pitch:'sim/flightmodel/position/theta',ias:'sim/flightmodel/position/indicated_airspeed',agl:'sim/flightmodel/position/y_agl',assist:'soaringlab/lift/active'}
const list=await api('datarefs?'+new URLSearchParams(Object.values(names).map(n=>['filter[name]',n])))
const ref=k=>'datarefs/'+list.find(i=>i.name===names[k]).id+'/value'
const read=k=>api(ref(k))
const trim=v=>api(ref('trim'),'PATCH',{data:v})
async function pause(on){
 const id=(await api('commands?filter%5Bname%5D=sim/operation/pause_'+(on?'on':'off')))[0].id
 await api('command/'+id+'/activate','POST',{duration:0})
}
async function validate(){
 if(!Buffer.from(await read('path'),'base64').toString().replaceAll('\\','/').includes('Soaring Lab/JS3/JS3.acf')||await read('assist'))throw Error('Load pure Soaring Lab JS3 with practice off')
}
await validate()
const clip=(v,max)=>Math.max(-max,Math.min(max,v))
const duration=Number(process.argv[3]||120)
if(!Number.isInteger(duration)||duration<35||duration>240)throw Error('Set a duration of 35–240 seconds')
const capture=spawn(process.execPath,['aircraft/flight/record.mjs',String(duration)],{stdio:'inherit'})
let finished=false
const done=once(capture,'exit').then(()=>{finished=true})
try {
 const start=await read('clock')
 let last=start,lastIndicated,rate=0,offset=await read('trim'),log=0
 await pause(false)
 while(!finished){
  const [now,kt,roll,pitch,agl,current]=await Promise.all(['clock','ias','roll','pitch','agl','trim'].map(read))
  const speed=kt*1.852
  if(agl<500||Math.abs(roll)>10||Math.abs(pitch)>23||speed>188||(speed<77&&now-start>5))throw Error('Outside test envelope')
  if(now-start>2&&now>last){
   const dt=Math.min(now-last,.5)
   if(lastIndicated!==undefined)rate=.65*rate+.35*(speed-lastIndicated)/dt
   lastIndicated=speed
   const diff=speed-target
   offset=clip(offset+clip(diff,.8)*dt*.0075,.82)
   const next=clip(offset+.008*diff+.039*rate,.89)
   await trim(current+clip(next-current,dt*.09))
   if(now-start>log){
    await validate()
    console.log(...[now-start,speed,pitch,rate,current].map(n=>n.toFixed(2)))
    log+=5
   }
  }
  last=now
  await wait(115)
 }
}finally{
 await pause(true)
 if(!finished)capture.kill()
 await done
}
