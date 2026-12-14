// Live X-Plane integration check. Replaces weather and briefly flies the JS3.
// Start paused, airborne at 2100 m with a clean wing and neutral trim.
import assert from 'node:assert/strict'
import {setTimeout as wait} from 'node:timers/promises'
import {status,setDay,assist,changeHints,weather} from '../src/main/simulator.ts'
import {presets,blind,evolve} from '../src/shared/sky.ts'
const api='http://127.0.0.1:8086/api/v3/'
async function pause(on){
  const {data}=await (await fetch(api+'commands?filter%5Bname%5D=sim/operation/pause_'+(on?'on':'off'))).json()
  const result=await fetch(api+'command/'+data[0].id+'/activate',{method:'POST',headers:{'Content-Type':'application/json'},body:'{"duration":0}'})
  assert.ok(result.ok)
}
const coastal=process.argv.includes('--coastal')
const live=await status()
assert.ok(live.paused&&live.name==='JS3.acf'&&live.alt>=1800&&live.alt<=2200)
let success=false
try{
  await setDay(coastal?presets['Coastal front']:{...presets['Club day'],wind:4,from:190,peak:32})
  await pause(false)
  await wait(1800)
  await assist(2)
  let front=0,surface=0,max=0,min=0,roll=0,pass=false,hide=false
  for(let i=0;i<70;i++){
    let frame=await status()
    const {sky,cells,alt}=frame
    assert.ok(frame.active&&sky?.dynamic&&cells.length===7)
    if(!i){const {speed,from}=await weather();console.log('Sim wind m/s, from',speed,from)}
    front=Math.max(front,sky.front_ms)
    surface=Math.max(surface,sky.surface?.length??0)
    const origin=evolve(cells,sky,alt).find(c=>c.id===0)
    const dist=origin?Math.hypot((frame.lat-origin.lat)*111195,(frame.lon-origin.lon)*91600):null
    max=Math.max(max,sky.updraft);min=Math.min(min,sky.updraft);roll=Math.max(roll,Math.abs(sky.roll_nm))
    if(!(i%4))console.log('Time, distance, lift, moment',sky.elapsed.toFixed(2),dist?.toFixed(1),sky.updraft.toFixed(3),sky.roll_nm.toFixed(1))
    if(!coastal&&sky.updraft>.45&&!hide){assert.ok(dist<350);await changeHints(2);hide=true}
    else if(blind(sky)){assert.equal(origin,undefined);pass=sky.updraft>.2;await changeHints(0)}
    if(sky.elapsed>42)break
    await wait(350)
  }
  console.log({max,min,roll,blindCheck:coastal?'skipped':pass,front,surface})
  assert.ok(surface>0&&surface%3===0)
  if(coastal)assert.ok(front>.25)
  else assert.ok(max>1&&min<-.04&&roll>0&&pass)
  success=true
} finally {
  await pause(true)
  await assist(success?1:0)
  await changeHints(0).catch(()=>{})
}
