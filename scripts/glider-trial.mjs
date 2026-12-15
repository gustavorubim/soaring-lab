// Windows live test. Start with a paused Adelaide air start in Flight Lab.
import {status,assist,setDay,changeHints,weather} from '../src/main/simulator.ts'
import {presets} from '../src/shared/sky.ts'
import assert from 'node:assert/strict'
import {setTimeout as wait} from 'node:timers/promises'
import {spawn} from 'node:child_process'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {once} from 'node:events'
import {createInterface} from 'node:readline'

const name=process.argv[2]
assert(['ASK21','JS3','JS3_RES'].includes(name)&&process.argv.includes('--fly'),'Pass ASK21, JS3 or JS3_RES and --fly')
const initial=await status()
assert(initial.glider && initial.name===name+'.acf' && initial.paused && initial.alt>1750 && initial.alt<2250)
assert(initial.field!==null)
async function command(name){
  const api='http://127.0.0.1:8086/api/v3/'
  const {data}=await (await fetch(api+'commands?filter%5Bname%5D='+name)).json()
  const cmd=data.find(c=>c.name===name)
  assert(cmd)
  assert((await fetch(api+'command/'+cmd.id+'/activate',{method:'POST',headers:{'Content-Type':'application/json'},body:'{"duration":0}'})).ok)
}
const states=new Set()
const child=spawn('build/runtime-pack/python.exe',['-I','-u','engine/xcsoar.py','build/xcsoar-pack/XCSoar.exe'],{windowsHide:true})
const closed=once(child,'close')
child.stderr.on('data',d=>console.error(String(d)))
createInterface({input:child.stdout}).on('line',s=>{states.add(s);console.log('XCSoar',s)})
let started=false,success=false
try{
  for(let i=0;i<60 && child.exitCode===null && !states.has('Paused');i++)await wait(500)
  assert(states.has('Paused'),'XCSoar did not connect while paused')
  const profile=await readFile(join(process.env.LOCALAPPDATA,'SoaringLab','XCSoarData','profiles','SoaringLab.prf'),'utf8')
  assert(profile.includes(name==='ASK21'?'PolarName="ASK-21"':'PolarName="JS-3 (18m)"'))
  const day={...presets['Club day'],wind:3,from:270,peak:36,gust:10,base:3200}
  await setDay(day)
  started=true
  await command('sim/operation/pause_off')
  await wait(1700)
  const markers=await status()
  console.log('Initial',markers.name,markers.ias,markers.alt,markers.mass,'anchors',markers.cells.length,markers.sky?.heat)
  assert(markers.cells.length===7 && !markers.active && markers.sky?.dynamic && markers.version===1)
  await assist(2)
  let max=0,min=0,roll=0,te=-99,hidden=false,returned=false
  const wx=await weather()
  console.log('Wind',wx?.speed,wx?.from)
  for(let i=0;i<105;i++){
    const s=await status(),w=s.sky
    if(!s.active || !w || s.paused || Math.abs(s.bank)>55)throw Error(JSON.stringify([s.name,s.ias,s.alt,s.active,s.paused,s.bank]))
    max=Math.max(max,w.updraft);min=Math.min(min,w.updraft);roll=Math.max(roll,Math.abs(w.roll_nm))
    if(w.updraft>.2)te=Math.max(te,s.te)
    if(!hidden && w.updraft>.45){await changeHints(2);hidden=true}
    else if(hidden&&!returned&&w.hints===2){returned=w.updraft>.1;await changeHints(0)}
    if(i%7===0)console.log('seconds, km/h, bank, air, TE',...[w.elapsed,s.ias,s.bank,w.updraft,s.te].map(v=>v.toFixed(2)))
    if(w.elapsed>42 || (returned&&w.updraft<.05))break
    await wait(300)
  }
  console.log({name,max,min,roll,te,returned})
  assert(states.has('Connected')&&max>.65&&roll>0&&returned)
  success=true
}finally{
  try{
    if(started){
      await command('sim/operation/pause_on')
      await assist(success?1:0)
      await changeHints(0).catch(()=>{})
    }
  }finally{
    child.stdin.end('quit\n')
    await closed
  }
}
