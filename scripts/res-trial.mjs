// Simulator-only RES verification. 'load' replaces the current flight.
import { setTimeout as wait } from 'node:timers/promises'
import { writeFile } from 'node:fs/promises'
import assert from 'node:assert/strict'
const mode=process.argv[2]
const aircraft='Aircraft/Soaring Lab/JS3/JS3_RES.acf'
async function api(route, payload, method=payload?'POST':'GET'){
  const response=await fetch('http://127.0.0.1:8086/api/v3/'+route,{
    method, signal:AbortSignal.timeout(100000), redirect:'error',
    headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)
  })
  const txt=await response.text()
  if(!response.ok) throw Error(route+' '+response.status+' '+txt.slice(0,250))
  return txt?JSON.parse(txt)?.data:null
}
const names={
  path:'aircraft/view/acf_relative_path', time:'time/total_flight_time_sec',paused:'time/paused',
  mass:'flightmodel/weight/m_total', h:'flightmodel/position/y_agl',phi:'flightmodel/position/phi',
  theta:'flightmodel/position/theta',psi:'flightmodel/position/psi',ias:'flightmodel/position/indicated_airspeed',
  vz:'flightmodel/position/local_vy', thrust:'cockpit2/engine/indicators/thrust_n',
  power:'cockpit2/engine/indicators/power_watts',rpm:'flightmodel2/engines/prop_rotation_speed_rad_sec',
  running:'flightmodel/engine/ENGN_running', lever:'cockpit2/engine/actuators/throttle_ratio_all',
  torque:'flightmodel/engine/ENGN_TRQ',wh:'cockpit/electrical/battery_charge_watt_hr',
  dcu:'/soaringlab/res/status',soc:'/soaringlab/res/battery_percent',
  setting:'/soaringlab/res/power_setting',dial:'/soaringlab/res/dial_mode',mastSwitch:'/soaringlab/res/mast_switch',
  motorKw:'/soaringlab/res/kw',motorRpm:'/soaringlab/res/rpm',
  throttle:'flightmodel/engine/ENGN_thro_use',brake:'cockpit2/controls/parking_brake_ratio',
  drag:'cockpit2/controls/speedbrake_ratio',flap:'cockpit2/controls/flap_handle_request_ratio',
  trim:'cockpit2/controls/elevator_trim',mast:'/soaringlab/res/deployment',ground:'flightmodel/failures/onground_any',
  gear:'cockpit2/controls/gear_handle_down',pitch:'joystick/yoke_pitch_ratio',roll:'joystick/yoke_roll_ratio',
  yaw:'joystick/yoke_heading_ratio',stick:'operation/override/override_joystick'
}
if(mode==='load'){
  await api('flight',{data:{aircraft:{path:aircraft},runway_start:{airport_id:'YPAD',runway:'23'},
    time_enum:'day',engine_status:{all_engines:{running:true}},
    weight:{payload_weight_in_kilograms:[80,0,0,0,0,0,0,0,0],fueltank_weight_in_kilograms:Array(9).fill(0),jettisonable_weight_in_kilograms:0},
    weather:{definition:'vfr_few_clouds',vertical_speed_in_thermal_in_feet_per_minute:0,wave_height_in_meters:0,wave_direction_in_degrees:0,terrain_state:'dry',variation_across_region_percentage:0,evolution_over_time_enum:'static'}}})
  await wait(1200)
}
const ids={}
async function command(name,duration=0){
 const id=(await api('commands?filter%5Bname%5D='+(name.startsWith('soaringlab')?'':'sim/')+name))[0].id
 await api('command/'+id+'/activate',{duration})
}
for(const [key,ref] of Object.entries(names))names[key]=ref.startsWith('/')?ref.slice(1):'sim/'+ref
for(const entry of await api('datarefs?'+new URLSearchParams(Object.values(names).map(name=>['filter[name]',name])))){
 ids[Object.keys(names).find(k=>names[k]===entry.name)]=entry.id
}
async function get(k){
 if(!ids[k])return null
 const val=await api('datarefs/'+ids[k]+'/value')
 if(k==='path')return Buffer.from(val,'base64').toString().split('\\0')[0].replaceAll('\\','/')
 return Array.isArray(val)?val[0]:val
}
async function set(k,data){
 if(!ids[k])throw Error(k+' missing')
 await api('datarefs/'+ids[k]+'/value',{data},'PATCH')
}
async function read(keys=Object.keys(names)){
 return Object.fromEntries(await Promise.all(keys.map(async k=>[k,await get(k)])))
}
if(await get('path')!==aircraft)throw Error('Load JS3_RES first')
if(mode==='load'||mode==='ready'){
 await command('operation/pause_on')
 await set('lever',0)
 await set('drag',0)
 await set('flap',0.8)
 await set('trim',0)
}
console.log(await read())
if(mode==='screen'||mode==='arm'){
 await command('view/3d_cockpit_cmnd_look')
 await wait(350)
 const id=(await api('datarefs?filter%5Bname%5D=sim/graphics/view/pilots_head_the'))[0].id
 await api('datarefs/'+id+'/value',{data:-18},'PATCH')
 if(mode==='arm'){
   try{
    await set('lever',0)
    await command('operation/pause_off')
    await wait(400)
    if(await get('dcu')===0)await command('soaringlab/res/master')
    for(let i=0;i<50 && await get('dcu')!==2;i++)await wait(200)
    if(await get('dcu')!==2)throw Error('No standby')
    await command('soaringlab/res/pylon')
    for(let i=0;i<90 && await get('dcu')!==4;i++)await wait(200)
    console.log(await read())
   }finally{await command('operation/pause_on')}
 }
 await wait(600)
 await command('operation/screenshot')
}
// Run after load on the ground only. No flight control override.
if(mode==='dial'){
 const state=await read()
 assert.ok(state.paused && state.ground && state.dcu===0 && state.mast===0 && state.setting===0 && state.dial===0)
 const press=name=>command('soaringlab/res/'+name)
 const waitFor=async(key,value)=>{
  for(let i=0;i<130;i++){
   if(await get(key)===value)return
   await wait(200)
  }
  throw Error('Timed out waiting for '+key+' = '+value)
 }
 const show=async()=>{
  const row=await read(['dcu','mast','mastSwitch','dial','setting','lever','motorRpm','motorKw','brake','ground'])
  console.log(JSON.stringify(row))
  assert.ok(row.ground && row.brake>.9)
  return row
 }
 try {
  await set('brake',1)
  await command('operation/pause_off')
  await press('master')
  for(let i=0;i<100 && ![2,7].includes(await get('dcu'));i++)await wait(150)
  assert.ok([2,7].includes(await get('dcu')))
  await press('source')
  await waitFor('dial',1)
  await press('pylon')
  await waitFor('dcu',4)
  const ready=await show()
  assert.ok(ready.mastSwitch && ready.mast===1 && !ready.setting && !ready.motorKw)
  for(let i=0;i<5;i++)await press('power_up')
  await waitFor('dcu',5)
  await wait(2500)
  const drive=await show()
  assert.ok(drive.setting===.25 && drive.motorRpm>0 && drive.motorKw>0)
  await press('pylon')
  assert.equal(await get('mastSwitch'),1)
  for(let i=0;i<5;i++)await press('power_down')
  await waitFor('dcu',4)
  await press('pylon')
  await waitFor('dcu',2)
  const stowed=await show()
  assert.ok(!stowed.mastSwitch && !stowed.mast && !stowed.setting && !stowed.motorRpm)
 } finally {
  await command('operation/pause_on')
  if(await get('dial'))for(let i=0;i<20 && await get('setting')>0;i++)await press('power_down')
 }
}
if(mode==='run'||mode==='stow'){
 const stow=mode==='stow'
 const rows=[]
 let shot=false
 const end=+(process.argv[3]||25)
 const initial=await read()
 if(initial.mast===null||initial.stick||(!stow&&initial.dcu<4)) throw Error('Check flight controls')
 try {
  await set('stick',1)
  await set('brake',0)
  await set('lever',stow?0:1)
  await command('operation/pause_off')
  if(stow){await wait(600);await command('soaringlab/res/pylon')}
  for(let i=0;i<650;i++){
   const row=await read(['time','h','phi','theta','psi','ias','vz','thrust','power','rpm','lever','throttle','mast','ground','pitch','roll','yaw','torque','wh','mass','dcu','soc'])
   rows.push(row)
   if(i%12===0)console.log(...['time','h','phi','theta','ias','thrust','power','mast'].map(k=>row[k]?.toFixed(2)))
   const elapsed=row.time-initial.time
   if(!shot && elapsed>24){shot=true;await command('operation/screenshot')}
   const heading=d=>((d+540)%360)-180
   if(elapsed>=end||Math.abs(row.phi)>17||Math.abs(row.theta)>24||Math.abs(heading(row.psi-initial.psi))>28)break
   const clip=(x,m=1)=>Math.min(m,Math.max(-m,x))
   const prev=rows.at(-2)||row
   const dt=Math.max(.03,row.time-prev.time)
   let target=stow?0:row.ias<40?4.5:clip(5+(row.ias-54)*.38,10)
   let pitch=clip((target-row.theta)*.1-(row.theta-prev.theta)/dt*.024+(stow?0:.3))
   if(row.ias<32&&!stow)pitch=.95
   await Promise.all([set('pitch',pitch),set('roll',clip(-row.phi*.1-(row.phi-prev.phi)/dt*.035)),set('yaw',clip(heading(initial.psi-row.psi)*.10-heading(row.psi-prev.psi)/dt*.02))])
   await wait(70)
  }
 }finally{
  await command('operation/pause_on').finally(()=>set('stick',0))
  await writeFile('.sandbox/res-'+Date.now()+'.json',JSON.stringify({initial,rows}))
  console.log(rows.at(-1))
 }
}
