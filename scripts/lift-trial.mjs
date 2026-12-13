// Manual X-Plane test. Replaces the current JS3 flight twice. Node 24.
import { execFileSync } from 'node:child_process'
import { writeFile, mkdir } from 'node:fs/promises'
import { setTimeout as wait } from 'node:timers/promises'
import { assist, status } from '../src/main/simulator.ts'
import { frameReader, pollFrame, fields } from '../aircraft/flight/record.mjs'

const base = 'http://127.0.0.1:8086/api/v3/'
async function api(path, body) {
  const response = await fetch(base+path,{redirect:'error',signal:AbortSignal.timeout(5000),
    ...(body && {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})})
  if (!response.ok) throw Error('X-Plane returned '+response.status)
  if (!body) return (await response.json()).data
}
async function pause(on) {
  const name='sim/operation/pause_'+(on?'on':'off')
  const commands=await api('commands?'+new URLSearchParams({'filter[name]':name}))
  await api('command/'+commands.find(c=>c.name===name).id+'/activate',{duration:0})
}
async function run(mode) {
  await assist(0)
  execFileSync(process.execPath,['scripts/test-flight.mjs','load','0'],{stdio:'inherit',timeout:145000})
  const keys=['aircraft','time_s','paused','on_ground','latitude_deg','longitude_deg','msl_m',
    'tas_mps','roll_deg','wind_vertical_mps','mass_kg','airbrakes','gear','flap_deg']
  const names={...Object.fromEntries(keys.map(key=>[key,fields[key]])),
    frame_s:'sim/operation/misc/frame_rate_period', assisted:'soaringlab/lift/active'}
  const catalog=await api('datarefs?'+new URLSearchParams(Object.values(names).map(v=>['filter[name]',v])))
  const ids={}, refs=[]
  for (const [key,name] of Object.entries(names)) {
    const ref=catalog.find(c=>c.name===name)
    if(!ref)throw Error('Unavailable '+name)
    ids[key]=ref.id
    refs.push({id:ref.id,index:ref.value_type.endsWith('_array')?0:undefined})
  }
  const read=frameReader(ids)
  const samples=[]
  let cell
  try {
    await pause(false)
    await wait(1800)
    await assist(mode)
    await wait(450)
    const live=await status()
    if(!live.cell || live.active!==mode-1) throw Error('Cell failed to arm')
    cell=live.cell
    const deadline=Date.now()+95000
    while(Date.now()<deadline) {
      const r=await pollFrame(refs,read)
      if (r.paused || r.on_ground || !r.aircraft.endsWith('JS3.acf') || r.assisted!==mode-1 ||
          Math.abs(r.roll_deg)>12 || r.tas_mps<20 || r.tas_mps>50) throw Error('Invalid pass '+JSON.stringify(r))
      samples.push(r)
      if (r.time_s-samples[0].time_s>=42) break
      await wait(180)
    }
  } finally {
    try { await pause(true) } finally { await assist(0) }
  }
  const off=await status()
  if(off.active || off.visible || off.cell || !off.paused) throw Error('Failed to pause and hide')
  const report={mode,cell,samples}
  await mkdir('.sandbox',{recursive:true})
  await writeFile('.sandbox/lift-'+mode+'.json',JSON.stringify(report)+'\n')
  const duration=samples.at(-1).time_s-samples[0].time_s
  if(duration<42) throw Error('Incomplete flight')
  const height=r=>r.msl_m+r.tas_mps**2/19.6133
  const change=height(samples.at(-1))-height(samples[0])
  console.log({mode,cell,duration,change,meanFrameMs:samples.reduce((s,r)=>s+r.frame_s,0)*1000/samples.length})
  return change
}

if(process.argv[2]!=='--replace-flight') throw Error('Requires --replace-flight')
const start=await status()
if(start.name!=='JS3.acf'||!start.paused) throw Error('Start paused in JS3.acf')
const baseline=await run(1)
const assisted=await run(2)
console.log('Paired energy difference in metres',assisted-baseline)
