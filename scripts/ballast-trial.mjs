// Live check. Replaces the current flight, leaves each run paused.
// Requires X-Plane 12.4.4 and both updated aircraft. No control overrides.
import assert from 'node:assert/strict'
import {setTimeout as wait} from 'node:timers/promises'
import {launch} from '../src/main/simulator.ts'
const api='http://127.0.0.1:8086/api/v3/'
async function request(path,init){
  const response=await fetch(api+path,{...init,signal:AbortSignal.timeout(5000),redirect:'error'})
  if(!response.ok)throw Error('Simulator returned '+response.status)
  return response
}
async function pause(on){
  const {data}=await (await request('commands?filter%5Bname%5D=sim/operation/pause_'+(on?'on':'off'))).json()
  await request('command/'+data[0].id+'/activate',{method:'POST',headers:{'Content-Type':'application/json'},body:'{"duration":0}'})
}
const keys={paused:'time/paused',mass:'flightmodel/weight/m_total',stations:'flightmodel/weight/m_stations',
  z:'flightmodel2/misc/cg_offset_z',tas:'flightmodel/position/true_airspeed',
  pitch:'flightmodel/position/theta',bank:'flightmodel/position/phi',agl:'flightmodel/position/y_agl',
  flaps:'cockpit2/controls/flap_handle_request_ratio',brakes:'cockpit2/controls/speedbrake_ratio'}
async function reader(){
  const {data}=await (await request('datarefs?'+new URLSearchParams(Object.values(keys).map(k=>['filter[name]','sim/'+k])))).json()
  const paths=Object.entries(keys).map(([key,name])=>[key,'datarefs/'+data.find(d=>d.name==='sim/'+name).id+'/value'])
  return async()=>Object.fromEntries(await Promise.all(paths.map(async([key,path])=>[key,(await (await request(path)).json()).data])))
}
const site=process.argv[2]||'YPAD'
const acf=process.argv[3]||'JS3'
const cases=process.argv.length>4?process.argv.slice(4).map(Number):[0,50,acf==='JS3'?158:55]
for(const water of cases){
  await launch({site,acf,start:'air',water,thermal:0,weather:'vfr_few_clouds'})
  const read=await reader()
  const before=await read()
  assert.ok(before.paused && Math.abs(before.flaps-.4)<.01 && before.brakes<.01)
  assert.ok([1,2].every(i=>Math.abs(before.stations[i]-water/2)<.05) && Math.abs(before.z)<.005,JSON.stringify(before))
  try{
    await pause(false)
    for(let i=0;i<12;i++){
      await wait(720)
      const s=await read()
      console.log(JSON.stringify({site,acf,water,...s}))
      assert.ok(!s.paused && Math.abs(s.mass-(acf==='JS3'?398:480)-water)<.1)
      assert.ok(s.brakes<.01 && Math.abs(s.flaps-.4)<.01)
      assert.ok(s.agl>500 && s.tas>22 && s.tas<55 && Math.abs(s.pitch)<12 && Math.abs(s.bank)<25)
      assert.ok(Math.abs(s.z)<.005)
    }
  }finally{await pause(true)}
}
