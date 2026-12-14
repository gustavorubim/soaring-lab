import {test} from 'node:test'
import assert from 'node:assert/strict'
import {terrainOverlay,windAt,waveEnabled,ridgeEnabled,pixels,coreM,outerM,gateM} from '../src/shared/lift.ts'
import {readFileSync} from 'node:fs'
import {launch} from '../src/main/simulator.ts'

test('ballast uses the balanced wing stations, scales starting speed and hands over paused',async t=>{
  const setup={site:'YPAD',acf:'JS3',start:'air',thermal:0,water:158,weather:'vfr_few_clouds'}
  let flight
  const refs=new Map([['sim/time/paused',0],['sim/flightmodel2/misc/cg_offset_z',0]])
  const ids=[]
  t.mock.method(globalThis,'fetch',async(url,init)=>{
    const u=new URL(url)
    assert.equal(u.origin,'http://127.0.0.1:8086')
    const [type,id]=u.pathname.split('/').slice(3)
    const name=ids[+id]
    if(type==='flight'){
      flight=JSON.parse(init.body).data
      refs.set('sim/aircraft/view/acf_relative_path',Buffer.from(flight.aircraft.path).toString('base64'))
      refs.set('sim/flightmodel/weight/m_stations',flight.weight.payload_weight_in_kilograms)
    }else if(type==='command'){
      if(name==='sim/operation/pause_off'){
        refs.set('sim/time/paused',0)
        refs.set('sim/cockpit2/controls/speedbrake_ratio',1)
      }else if(name==='sim/operation/pause_on')refs.set('sim/time/paused',1)
      else assert.equal(name,'sim/flight_controls/speed_brakes_up_all')
    }else if(id===undefined){
      return Response.json({data:u.searchParams.getAll('filter[name]').map(name=>({name,id:ids.push(name)-1}))})
    }else if(init.method==='PATCH')refs.set(name,JSON.parse(init.body).data)
    else return Response.json({data:refs.get(name)})
    return new Response(null,{status:204})
  })
  await assert.rejects(launch({...setup,water:159}),/ballast/)
  await assert.rejects(launch({...setup,acf:'JS3_RES',water:56}),/ballast/)
  assert.equal(flight,undefined)
  await launch(setup)
  assert.deepEqual(flight.weight.payload_weight_in_kilograms,[80,79,79,0,0,0,0,0,0])
  assert.equal(flight.weight.jettisonable_weight_in_kilograms,0)
  assert.ok(Math.abs(flight.lle_air_start.speed_in_meters_per_second-40.19)<.05)
  assert.equal(refs.get('sim/time/paused'),1)
  assert.equal(refs.get('sim/cockpit2/controls/speedbrake_ratio'),0)
  assert.equal(refs.get('sim/cockpit2/controls/flap_handle_request_ratio'),.4)
  refs.set('sim/flightmodel2/misc/cg_offset_z',-.27)
  await assert.rejects(launch({...setup,start:'runway'}),/balance mismatch/)
})

import {presets,evolve,windProfile,validDay,blind,loadDay,saveDay,frontLine} from '../src/shared/sky.ts'
import {analyze,parseFlight,csv,pointAt,speedToFly} from '../src/shared/debrief.ts'
test('portable day settings only load known controls and reject invalid days',()=>{
  const day=presets['Coastal front']
  assert.deepEqual(loadDay(saveDay({...day,extra:1})),day)
  assert.throws(()=>loadDay(saveDay({...day,front:500})))
  assert.throws(()=>loadDay('{}'))
})
test('surface sample gain, convergence advection and blind mode match the aircraft field',()=>{
  const s={...presets['Coastal front'],from:270,dynamic:1,elapsed:0}
  const o={lat:0,lon:0}
  const first=evolve([o],s,1500)[0]
  assert.equal(evolve([o],{...s,surface:[0,0,.5]},1500)[0].peak,first.peak/2)
  assert.deepEqual(evolve([o],{...s,surface:[0,0,0]},1500),[])
  const dx=frontLine(o,{...s,elapsed:100})[160].lon-frontLine(o,s)[160].lon
  assert.ok(Math.abs(dx*111195-174)<.001)
  assert.deepEqual(frontLine(o,{...s,hints:2}),[])
})
const orbit=Array.from({length:73},(_,i)=>{
  const a=i*Math.PI/12
  return {time:20+i,lat:.001*Math.sin(a),lon:-.001*Math.cos(a),alt:900+i,te:1.2+Math.sin(a),
    bank:32,mass:398,kw:0,track:i*15%360,ias:105}
})
test('aircraft CSV round trips, detects completed climbs and excludes powered circles',()=>{
  assert.deepEqual(parseFlight(csv(orbit)),orbit)
  const result=analyze(orbit)
  assert.equal(result.turns.length,3)
  assert.ok(result.gain>=69&&result.turns[0].offset>25&&result.mean===1)
  assert.equal(pointAt(orbit,8.2),8)
  assert.equal(analyze(orbit.slice(0,20)).best20,null)
  assert.ok(result.best20>1)
  assert.equal(analyze(orbit.map(r=>({...r,kw:23}))).turns.length,0)
  assert.ok(speedToFly(398,1)>speedToFly(398,0))
  assert.ok(speedToFly(448,0)>speedToFly(398,0))
})
test('malformed or reversed logs fail and simulator relocations do not score distance',()=>{
  assert.throws(()=>parseFlight(csv([...orbit].reverse())))
  assert.throws(()=>parseFlight(csv([{...orbit[0],lat:91}])))
  assert.throws(()=>parseFlight(csv([{...orbit[0],ias:NaN}])))
  assert.equal(analyze([orbit[0],{...orbit[1],lat:2}]).distance,0)
})
test('thermal age, advection, altitude and visibility are separate from layout',()=>{
  const points=[{lat:0,lon:0},{lat:.03,lon:-.04}]
  const day={...presets['Club day'],elapsed:50}
  const [core,other]=evolve(points,day,1700)
  assert.ok(Math.abs(core.lon-.00023498477958)<1e-10&&Math.abs(core.peak-2.380645)<.00001)
  assert.ok(Math.abs(other.width-111.46841)<.0001)
  assert.deepEqual(evolve(points,{...day,hints:1},1700),[core,other])
  assert.deepEqual(evolve(points,{...day,hints:2},1700),[])
  assert.equal(blind({...day,elapsed:90,hints:1}),true)
  assert.equal(evolve(points,day,2700).length,0)
  assert.equal(evolve(points,{...day,heat:0},1700).length,0)
  assert.equal(evolve(points,{...day,heat:.5},1700)[0].peak,core.peak*.5)
  assert.ok(evolve(points,{...day,elapsed:100},1700)[0].lon>core.lon)
  assert.ok(evolve(points,{...day,from:90},1700)[0].lon<0)
  assert.ok(!evolve(points,{...day,elapsed:580},1700).some(c=>c.id===0))
})
test('weather settings validate every field and write complete X-Plane layer arrays',()=>{
  for(const d of Object.values(presets)){
    assert.ok(validDay(d))
    const p=windProfile(d,Array.from({length:13},(_,i)=>i*500))
    assert.equal(p.cloud_coverage_percent.length,3)
    assert.equal(p.wind_speed_msc.length,13)
    assert.ok(p.wind_speed_msc[12]>p.wind_speed_msc[0])
    assert.ok(p.wind_direction_degt.every(z=>z>=0&&z<360))
    for(const k of Object.keys(d))assert.equal(validDay({...d,[k]:NaN}),false)
    assert.throws(()=>windProfile({...d,wind:41},Array(13).fill(0)))
    assert.throws(()=>windProfile(d,[0]))
  }
})
import {regionalCells} from '../src/shared/region.ts'
import {range} from '../src/shared/task.ts'
test('regional field follows the plugin version, independent of turnpoints',()=>{
  const anchors=Array(7).fill({lat:0,lon:0})
  assert.deepEqual(regionalCells(anchors,0),[])
  assert.deepEqual(regionalCells(anchors,2),[])
  assert.deepEqual(regionalCells(anchors.slice(1),1),[])
  const cells=regionalCells(anchors,1)
  assert.equal(cells.length,8044)
  // Same negative tile indices as the native diversion flight test.
  for(const [east,north] of [[-2735,-2128],[-30,-2251]]){
    assert.ok(cells.some(c=>Math.abs(c.lon*111195-east)<.001&&Math.abs(c.lat*111195-north)<.001))
  }
  assert.ok(cells.every(p=>range(p,anchors[0])>1.09&&range(p,anchors[0])<=160.01))
  const extra=cells[3000]
  const moved=regionalCells([...anchors.slice(0,6),extra],1)
  assert.ok(moved.every(p=>range(p,extra)>1.09))
  assert.ok(moved.length<cells.length)
})
test('practice lift covers all quadrants around a runway without an active task',()=>{
  for(const home of [{lat:-34.945,lon:138.531},{lat:45.738,lon:7.37}]){
    const cells=regionalCells(Array(7).fill(home),1).filter(p=>range(p,home)<10)
    assert.ok(cells.length>20)
    for(const dx of [-1,1])for(const dy of [-1,1]){
      assert.ok(cells.some(p=>(p.lon-home.lon)*dx>0&&(p.lat-home.lat)*dy>0))
    }
  }
})
const layers={ridge:true,wave:true,thermals:true,trail:true}
const wind={speed:14,from:270,stable:true}
const grid={west:0,north:.1,dx:.0025,dy:-.0025,cols:161,rows:80,samples:new Int16Array(161*80)}
for(let i=0;i<grid.samples.length;i++)grid.samples[i]=Math.max(0,1200-120*Math.abs(i%161-80))
function shade(flow,options=layers) {
  const image=terrainOverlay(grid,flow,options)
  return x=>Array.from(image.subarray((161*40+x)*4,(161*40+x)*4+4))
}
test('radii use the field geometry without a minimum pixel size',()=>{
  const source=readFileSync('aircraft/lift/cell.h','utf8')
  assert.match(source,/center.x\)\/100/)
  assert.match(source,/x\*x\+z\*z >= 9/)
  assert.equal(coreM,100);assert.equal(outerM,300);assert.equal(gateM,500)
  for(const scale of [2.5,5,12,100,720]){
    assert.equal(pixels(coreM,scale),scale/10)
    assert.equal(pixels(outerM,scale),scale*3/10)
    assert.equal(pixels(gateM,scale),scale/2)
  }
})
test('calm, absent and invalid winds cannot produce potential',()=>{
  for(const w of [null,{...wind,speed:0},windAt(-1,270,[],[],1500),windAt(9,NaN,[],[],1500)]){
    assert.equal(ridgeEnabled(w),false);assert.equal(waveEnabled(w),false)
    assert.deepEqual(shade(w)(98),[0,0,0,0])
  }
})
test('slope shading follows the wind, lee areas reverse when flow reverses',()=>{
  const west=shade(wind),east=shade({...wind,from:90})
  assert.deepEqual(west(75).slice(0,3),[21,118,219])
  assert.deepEqual(east(85).slice(0,3),[21,118,219])
  assert.deepEqual(west(98).slice(0,3),[139,69,205])
  assert.deepEqual(east(62).slice(0,3),[139,69,205])
  assert.equal(west(62)[3],0);assert.equal(east(98)[3],0)
  assert.deepEqual(shade(wind,{...layers,wave:false})(98),[0,0,0,0])
  assert.notDeepEqual(shade(wind,{...layers,ridge:false})(75),west(75))
})
test('unknown or unstable profiles suppress wave shading',()=>{
  assert.equal(waveEnabled(windAt(14,270,[0,1000],[20,14],650)),true)
  for(const profile of [[],[20,9],[20,NaN]]){
    const w=windAt(14,270,[0,1000],profile,650)
    assert.equal(waveEnabled(w),false)
    assert.equal(shade(w)(98)[3],0)
  }
  assert.equal(waveEnabled(windAt(4,270,[0,1000],[20,16],650)),false)
  assert.equal(waveEnabled(windAt(14,270,[0,1000],[20,16],1800)),false)
})
