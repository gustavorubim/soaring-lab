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
  return [...core,...lift,...mast, ...Array(4-mast.length).fill(undefined),...geo,...cell]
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
  const [acf,paused,kt,alt,te,visible,active,mast,dcu,soc,kw,lat,lon,track,placed,cellLat,cellLon]=await Promise.all(ids.map(id=>id===undefined?null:query('datarefs/'+id+'/value')))
  if(!acf)throw Error('No aircraft loaded')
  const name=Buffer.from(acf,'base64').toString().split('\\0')[0].replaceAll('\\','/').split('/').pop()!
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
  return {name,paused:!!paused,ias:kt*1.852,alt,te:te*.00508,visible,active,mast,dcu,soc,kw,lat,lon,track,cell,cells,version,ceiling,field:field?.enabled??null}
}
async function trainingField(){
  const [item]=await query('datarefs?filter%5Bname%5D=soaringlab/lift/field')
  if(item?.name!=='soaringlab/lift/field')return null
  const path='datarefs/'+item.id+'/value'
  return {path,enabled:!!await query(path)}
}
export async function placeField(){
  const field=await trainingField()
  if(!field)throw Error('Update the JS3 from Hangar first.')
  await assist(0)
  await query(field.path,'PATCH',1)
  await assist(1)
}
export async function controls(action:string){
  const live=await status()
  if(!/^JS3(_RES)?\.acf$/i.test(live.name))throw Error('Load a JS3 first.')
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
  if(ids[5]===undefined||ids[6]===undefined)throw Error('Load a JS3 with SoaringLift installed.')
  const set=(i:number,n:number)=>query('datarefs/'+ids[i]+'/value','PATCH',n)
  await set(6,0)
  await set(5,Number(mode>0))
  if(mode===2)await set(6,1)
}
export async function launch(s: Setup){
  if(!['runway','air'].includes(s.start)||!['vfr_few_clouds','vfr_scattered'].includes(s.weather)
    ||!['JS3','JS3_RES'].includes(s.acf)||!Number.isInteger(s.thermal)||s.thermal<0||s.thermal>800
    ||!['YPAD','LIMW'].includes(s.site)) throw Error('Unsupported flight setup')
  const adelaide=s.site==='YPAD'
  const start=s.start==='runway'?{runway_start:{airport_id:s.site,runway:adelaide?'23':'09'}}:
    {lle_air_start:{latitude:adelaide?-34.6:45.738,longitude:adelaide?138.8:7.37,
       elevation_in_meters:adelaide?2100:2850,heading_true:98,speed_in_meters_per_second:34,pitch_in_degrees:1.5}}
  await query('flight','POST',{...start,aircraft:{path:'Aircraft/Soaring Lab/JS3/'+s.acf+'.acf'},
    time_enum:'day',engine_status:{all_engines:{running:s.acf==='JS3_RES'}},
    weight:{payload_weight_in_kilograms:[80,0,0,0,0,0,0,0,0],fueltank_weight_in_kilograms:Array(9).fill(0),jettisonable_weight_in_kilograms:0},
    weather:{definition:s.weather,vertical_speed_in_thermal_in_feet_per_minute:s.thermal,wave_height_in_meters:0,
      wave_direction_in_degrees:0,terrain_state:'dry',variation_across_region_percentage:0,evolution_over_time_enum:'static'}})
}
