import {fields,validDay,windProfile,type Day,type Sky} from '../shared/sky.ts'
import type { Setup } from '../shared/types'
const endpoint = 'http://127.0.0.1:8086/api/v3/'
async function query(path: string, method='GET', data?: unknown) {
  const result=await fetch(endpoint+path,{method,redirect:'error',signal:AbortSignal.timeout(method==='POST'?120000:5000),
    headers:{'Content-Type':'application/json'},body:data===undefined?undefined:JSON.stringify({data})})
  if(!result.ok) throw new Error('X-Plane rejected request (' +result.status+'). Check Log.txt and the aircraft folder.')
  const body=await result.text()
  return body?JSON.parse(body)?.data:undefined
}
const refs=['sim/aircraft/view/acf_relative_path','sim/time/paused','sim/flightmodel/position/indicated_airspeed',
 'sim/flightmodel/position/elevation','sim/cockpit2/gauges/indicators/total_energy_fpm','soaringlab/lift/visible','soaringlab/lift/active','soaringlab/res/deployment','soaringlab/res/status','soaringlab/res/battery_percent','soaringlab/res/kw']
async function resolveRefs(): Promise<(number|undefined)[]> {
  const find=async(names:string[])=>{
    const list:{id:number;name:string}[]=await query('datarefs?'+new URLSearchParams(names.map(name=>['filter[name]',name])))
    return names.map(name=>list.find(item=>item.name===name)?.id)
  }
  const core=await find(refs.slice(0,5))
  const lift=await find(refs.slice(5,7)).catch(()=>[undefined,undefined])
  const mast=await find(refs.slice(7)).catch(()=>[undefined])
  const geo=await find(['sim/flightmodel/position/latitude','sim/flightmodel/position/longitude','sim/flightmodel/position/hpath'])
  const cell=await find(['soaringlab/lift/placed','soaringlab/lift/latitude','soaringlab/lift/longitude']).catch(()=>[undefined])
  return [...core,...lift,...mast, ...Array(4-mast.length).fill(undefined),...geo,...cell,...await find(['sim/time/total_flight_time_sec','sim/flightmodel/position/phi','sim/flightmodel/weight/m_total','sim/aircraft2/metadata/is_glider'])]
}
export async function weather(){
  const names=['aircraft/wind_now_speed_msc','aircraft/wind_now_direction_degt',
    'region/atmosphere_alt_levels_m','region/temperatures_aloft_deg_c','aircraft/wind_now_y_msc'].map(n=>'sim/weather/'+n)
  const list:{name:string;id:number}[]=await query('datarefs?'+new URLSearchParams(names.map(name=>['filter[name]',name])))
  const [speed,from,altitudes,temperatures,vertical]=await Promise.all(names.map(n=>{
    const item=list.find(f=>f.name===n)
    return item?query('datarefs/'+item.id+'/value'):null
  }))
  return Number.isFinite(speed)&&Number.isFinite(from)?{speed,from,altitudes,temperatures,vertical}:null
}
export async function status(){
  const ids=await resolveRefs()
  const [acf,paused,kt,alt,te,shown,applied,mast,dcu,soc,kw,lat,lon,track,placed,cellLat,cellLon,time,bank,mass,flag]=await Promise.all(ids.map(id=>id===undefined?null:query('datarefs/'+id+'/value')))
  const glider=flag===1
  const visible=glider?shown:null,active=glider?applied:null
  if(!acf)throw Error('No aircraft loaded')
  const name=Buffer.from(acf,'base64').toString().split('\0')[0].replaceAll('\\','/').split('/').pop()!
  const cell=placed&&visible?{lat:cellLat,lon:cellLon}:null
  const cells=cell?[cell]:[]
  const field=visible==null?null:await trainingField().catch(()=>null)
  let version=0,ceiling:number|null=null
  if(cell && field?.enabled){
    const names=Array.from({length:6},(_,i)=>['latitude','longitude'].map(d=>'soaringlab/lift/cell'+(i+2)+'/'+d)).flat()
    const list:{name:string;id:number}[]=await query('datarefs?'+new URLSearchParams(names.map(name=>['filter[name]',name])))
    const values=await Promise.all(names.map(n=>query('datarefs/'+list.find(f=>f.name===n)!.id+'/value')))
    for(let i=0;i<12;i+=2) cells.push({lat:values[i],lon:values[i+1]})
    const optional=['soaringlab/lift/region_version','soaringlab/lift/ceiling_m']
    const meta:{name:string;id:number}[]=await query('datarefs?'+new URLSearchParams(optional.map(name=>['filter[name]',name]))).catch(()=>[])
    const [layout,top]=await Promise.all(optional.map(n=>{
      const item=meta.find(f=>f.name===n)
      return item?query('datarefs/'+item.id+'/value').catch(()=>null):null
    }))
    if(layout===1&&Number.isFinite(top)){version=layout;ceiling=top}
  }
  const sky=visible && field?.enabled?await readSky().catch(()=>null):null
  if(sky?.dynamic)ceiling=sky.base
  return {glider,sky,time,bank,mass,name,paused:!!paused,ias:kt*1.852,alt,te:te*.00508,visible,active,mast,dcu,soc,kw,lat,lon,track,cell,cells,version,ceiling,field:field?.enabled??null}
}
async function trainingField(){
  const [item]=await query('datarefs?filter%5Bname%5D=soaringlab/lift/field')
  if(item?.name!=='soaringlab/lift/field')return null
  const path='datarefs/'+item.id+'/value'
  return {path,enabled:!!await query(path)}
}
export async function placeField(){
  const field=await trainingField()
  if(!field)throw Error('Install Global weather in Hangar first.')
  await assist(0)
  await query(field.path,'PATCH',1)
  await assist(1)
}
export async function controls(action:string){
  const live=await status()
  if(!live.glider)throw Error('Load a glider first.')
  const panel=action==='panel'||action==='horizon'
  if(!panel && (!['master','pylon'].includes(action)||live.name!=='JS3_RES.acf'))throw Error('JS3 RES required.')
  const command=panel?'sim/view/3d_cockpit_cmnd_look':'soaringlab/res/'+action
  const [{id}]=await query('commands?filter%5Bname%5D='+command)
  const result=await fetch(endpoint+'command/'+id+'/activate',{method:'POST',body:'{"duration":0}',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(5000),redirect:'error'})
  if(!result.ok)throw Error('Command unavailable')
  if(action==='panel'){
    await new Promise(r=>setTimeout(r,350))
    const [{id}]=await query('datarefs?filter%5Bname%5D=sim/graphics/view/pilots_head_the')
    await query('datarefs/'+id+'/value','PATCH',-18)
  }
}
export async function assist(mode: number){
  if(![0,1,2].includes(mode))throw Error('Invalid lift mode')
  const ids=await resolveRefs()
  if(ids[5]===undefined||ids[6]===undefined)throw Error('Install Global weather in Hangar.')
  if(mode && (ids[20]===undefined || await query('datarefs/'+ids[20]+'/value')!==1))throw Error('Load a glider first.')
  const set=(i:number,n:number)=>query('datarefs/'+ids[i]+'/value','PATCH',n)
  await set(6,0)
  await set(5,Number(mode>0))
  if(mode===2)await set(6,1)
}
const skyKeys=['dynamic','peak','base','period','gust','seed','wind','from','hints','elapsed','updraft','roll_nm','wave','heat','lee_ms','rotor_ms','front_ms','terrain','front','cover','surface']
async function paths(prefix:string,keys:string[]){
  const found:{id:number;name:string}[]=await query('datarefs?'+new URLSearchParams(keys.map(k=>['filter[name]',prefix+k])))
  return Object.fromEntries(keys.map(k=>{
    const entry=found.find(r=>r.name===prefix+k)
    if(!entry)throw Error('Missing '+k+'. Check the weather plugin in Hangar.')
    return [k,'datarefs/'+entry.id+'/value']
  }))
}
const skyPaths=()=>paths('soaringlab/lift/',skyKeys)
async function readSky(){
  const keys=await skyPaths()
  const values=await Promise.all(skyKeys.map(k=>query(keys[k])))
  return Object.fromEntries(skyKeys.map((k,i)=>[k,values[i]])) as Sky
}
let changing=false
export async function setDay(d:Day|null){
  if(changing)throw Error('Weather update in progress')
  if(d!==null&&!validDay(d))throw Error('Invalid weather settings')
  changing=true
  try{
    const live=await status()
    if(!live.glider||live.field==null)throw Error('Load a glider with Global weather or the Soaring Lab JS3.')
    const keys=await skyPaths()
    await assist(0)
    await query(keys.dynamic,'PATCH',0)
    await query(keys.hints,'PATCH',0)
    if(!d)return
    const prefix='sim/weather/region/'
    const wx=await paths(prefix,['wind_altitude_msl_m','change_mode','update_immediately','thermal_rate_ms',
      'wind_speed_msc','wind_direction_degt','turbulence','cloud_type','cloud_coverage_percent','cloud_base_msl_m','cloud_tops_msl_m'])
    const profile=windProfile(d,await query(wx.wind_altitude_msl_m))
    const values:Record<string,number|number[]>={change_mode:3,update_immediately:1,thermal_rate_ms:0,...profile}
    const old=await Promise.all(Object.keys(values).map(k=>query(wx[k])))
    const rollback=Object.fromEntries(Object.keys(values).map((k,i)=>[k,old[i]]))
    try{
      for(const [k,v] of Object.entries(values))await query(wx[k],'PATCH',v)
      for(const k of fields)await query(keys[k],'PATCH',d[k])
      await query(keys.dynamic,'PATCH',1)
      const check=await readSky()
      if(check.dynamic!==1||fields.some(k=>check[k]!==d[k]))throw Error('Plugin did not accept the weather settings.')
      await placeField()
      await query(wx.update_immediately,'PATCH',rollback.update_immediately)
    }catch(error){
      await assist(0).catch(()=>{})
      let failed=false
      for(const [k,v] of Object.entries(rollback).reverse())await query(wx[k],'PATCH',v).catch(()=>{failed=true})
      for(const k of ['dynamic','hints'])await query(keys[k],'PATCH',0).catch(()=>{failed=true})
      throw Error(failed?'Partial update. Check weather in X-Plane.':String(error))
    }
  }finally{changing=false}
}
export async function changeHints(n:number){
  if(!Number.isInteger(n)||n<0||n>2)throw Error('Invalid hints mode')
  const keys=await skyPaths()
  if(!await query(keys.dynamic))throw Error('Apply a soaring day first.')
  await query(keys.hints,'PATCH',n)
}
export async function launch(s: Setup){
  const water=s.water??0
  const ask=s.acf==='ASK21'
  if(!Number.isInteger(water)||water<0||water>(ask?0:s.acf==='JS3'?158:55))throw Error('Invalid ballast mass')
  if(!['runway','air'].includes(s.start)||!['vfr_few_clouds','vfr_scattered'].includes(s.weather)
    ||!['JS3','JS3_RES','ASK21'].includes(s.acf)||!Number.isInteger(s.thermal)||s.thermal<0||s.thermal>800
    ||!['YPAD','LIMW'].includes(s.site)) throw Error('Unsupported flight setup')
  const adelaide=s.site==='YPAD'
  // Keep the initial lift coefficient similar across wing loadings.
  // Stock ASK 21 starts empty when payload is omitted from a REST flight.
  // Reuse the measured 468 kg neutral-trim start in scripts/test-flight.mjs.
  const airspeed=ask?39.1:34*Math.sqrt(((s.acf==='JS3'?398:480)+water)/398)
  const start=s.start==='runway'?{runway_start:{airport_id:s.site,runway:adelaide?'23':'09'}}:
    {lle_air_start:{latitude:adelaide?-34.6:45.738,longitude:adelaide?138.8:7.37,
       elevation_in_meters:adelaide?2100:2850,heading_true:98,speed_in_meters_per_second:airspeed,pitch_in_degrees:ask?-.9:1.5}}
  const path=ask?'Aircraft/Laminar Research/Schleicher ASK 21/ASK21.acf':'Aircraft/Soaring Lab/JS3/'+s.acf+'.acf'
  await query('flight','POST',{...start,aircraft:{path},
    time_enum:'day',engine_status:{all_engines:{running:s.acf==='JS3_RES'}},
    weight:{payload_weight_in_kilograms:[ask?107.394:80,water/2,water/2,0,0,0,0,0,0],fueltank_weight_in_kilograms:Array(9).fill(0),jettisonable_weight_in_kilograms:0},
    weather:{definition:s.weather,vertical_speed_in_thermal_in_feet_per_minute:s.thermal,wave_height_in_meters:0,
      wave_direction_in_degrees:0,terrain_state:'dry',variation_across_region_percentage:0,evolution_over_time_enum:'static'}})
  if(s.start==='air')await prepareGlide(path,ask)
  if(water){
    const ids=await paths('sim/',['flightmodel/weight/m_stations','flightmodel2/misc/cg_offset_z'])
    const weights=await query(ids['flightmodel/weight/m_stations'])
    const cg=await query(ids['flightmodel2/misc/cg_offset_z'])
    if([1,2].some(i=>!Number.isFinite(weights?.[i])||Math.abs(weights[i]-water/2)>.05)||!Number.isFinite(cg)||Math.abs(cg)>.005)
      throw Error('Ballast or balance mismatch. Update the aircraft in Hangar before flying.')
  }
}

// X-Plane defaults to the first (-4°) detent and can load with spoilers out.
// Set the same neutral configuration used in the reciprocal glide tests once,
// before handoff. Leave the yoke and hardware assignments alone.
async function startCommand(name:string){
  const [cmd]=await query('commands?filter%5Bname%5D=sim/'+name)
  if(!cmd)throw Error('Pause the flight and check flaps and spoilers.')
  const result=await fetch(endpoint+'command/'+cmd.id+'/activate',{method:'POST',body:'{"duration":0}',
    headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(5000),redirect:'error'})
  if(!result.ok)throw Error('Pause the flight and check flaps and spoilers.')
}

async function prepareGlide(path:string,ask:boolean){
  await startCommand('operation/pause_on')
  const desired={speedbrake_ratio:0,...(!ask&&{flap_handle_request_ratio:.4}),elevator_trim:0}
  const control=await paths('sim/cockpit2/controls/',Object.keys(desired))
  const ids=await paths('sim/',['aircraft/view/acf_relative_path','time/paused'])
  const loaded=async()=>Buffer.from(await query(ids['aircraft/view/acf_relative_path']),'base64')
    .toString().split('\0')[0].replaceAll('\\','/')
  for(let i=0;i<10;i++){
    await new Promise(resolve=>setTimeout(resolve,100))
    if(await loaded()!==path || !(await query(ids['time/paused'])))continue
    for(const [key,value] of Object.entries(desired))await query(control[key],'PATCH',value)
    // X-Plane reapplies the glider spoiler default on the first live frames
    // of a same-aircraft reload, even if the paused handle read back zero.
    try{
      await startCommand('operation/pause_off')
      await new Promise(resolve=>setTimeout(resolve,420))
      if(await loaded()!==path)throw Error('Aircraft changed during air start.')
      await startCommand('flight_controls/speed_brakes_up_all')
      await query(control.speedbrake_ratio,'PATCH',0)
      await new Promise(resolve=>setTimeout(resolve,200))
    }finally{await startCommand('operation/pause_on')}
    if(!await query(ids['time/paused']))throw Error('Pause X-Plane and check the flight controls.')
    for(const [key,value] of Object.entries(desired)){
      const current=await query(control[key])
      if(!Number.isFinite(current)||Math.abs(current-value)>.01)
        throw Error(ask?'Check stowed spoilers and neutral trim before resuming.':'Check flap position 3, stowed spoilers and neutral trim before resuming.')
    }
    return
  }
  throw Error('Air start unconfirmed. Check the loaded aircraft, pause, flaps and spoilers.')
}
