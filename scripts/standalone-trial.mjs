// Replaces the flight. The simulator API is only the test driver. No app imports.
import {setTimeout as wait} from 'node:timers/promises'
import assert from 'node:assert/strict'
const base='http://127.0.0.1:8086/api/v3/'
async function api(path,body){
 const response=await fetch(base+path,{method:body?'POST':'GET',redirect:'error',signal:AbortSignal.timeout(120000),
  headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 const text=await response.text()
 if(!response.ok)throw Error(text)
 return text?JSON.parse(text)?.data:null
}
async function command(name){
 const [{id}]=await api('commands?filter%5Bname%5D='+name)
 await api('command/'+id+'/activate',{duration:0})
}
const names=['soaringlab/wing/flex','soaringlab/water/kg','soaringlab/water/draining','sim/flightmodel2/misc/cg_offset_z','sim/flightmodel2/misc/cg_offset_x',
 'sim/flightmodel/weight/m_total','sim/flightmodel/position/theta','sim/flightmodel/position/true_airspeed','sim/cockpit2/controls/speedbrake_ratio',
 'sim/cockpit2/controls/flap_handle_request_ratio','sim/cockpit2/switches/avionics_power_on','sim/flightmodel/position/y_agl']
const mode=process.argv[2]||'glide'
if(mode==='glide'){
 await api('flight',{data:{aircraft:{path:'Aircraft/Soaring Lab/JS3/JS3.acf'},
  lle_air_start:{latitude:-34.6,longitude:138.8,elevation_in_meters:2100,heading_true:98,speed_in_meters_per_second:36,pitch_in_degrees:1.5},
  time_enum:'day',weight:{payload_weight_in_kilograms:[80,25,25,0,0,0,0,0,0],fueltank_weight_in_kilograms:Array(9).fill(0),jettisonable_weight_in_kilograms:0},
  weather:{definition:'vfr_few_clouds',vertical_speed_in_thermal_in_feet_per_minute:0,wave_height_in_meters:0,wave_direction_in_degrees:0,terrain_state:'dry',variation_across_region_percentage:0,evolution_over_time_enum:'static'}}})
 await command('sim/operation/pause_on')
}
const refs=await api('datarefs?'+new URLSearchParams(names.map(k=>['filter[name]',k])))
async function sample(){
 const data=await Promise.all(names.map(k=>api('datarefs/'+refs.find(item=>item.name===k).id+'/value')))
 const row=Object.fromEntries(names.map((k,i)=>[k.split('/').pop(),data[i]]))
 console.log(JSON.stringify(row));return row
}
async function shot(){
 await command('sim/view/3d_cockpit_cmnd_look')
 await wait(600)
 const [{id}]=await api('datarefs?filter%5Bname%5D=sim/graphics/view/pilots_head_the')
 await fetch(base+'datarefs/'+id+'/value',{method:'PATCH',headers:{'Content-Type':'application/json'},body:'{"data":-18}'})
 await wait(750);await command('sim/operation/screenshot')
}
if(mode==='glide'){
 try{
  await command('sim/operation/pause_off');await wait(520)
  await command('soaringlab/glide/prepare');await wait(1200)
  if(!(await sample()).avionics_power_on)await command('sim/systems/avionics_toggle')
  await command('soaringlab/panel/record')
  const start=await sample()
  assert.ok(start.kg>49.9&&start.speedbrake_ratio<.01)
  await shot()
  await command('soaringlab/panel/page');await wait(600)
  await command('soaringlab/panel/drain');await wait(1000)
  await shot();await wait(1700)
  await command('soaringlab/panel/record')
  const end=await sample()
  if(end.draining)await command('soaringlab/water/toggle')
  assert.ok(end.kg<start.kg-1&&end.m_total<start.m_total-1)
  assert.ok(Math.abs(end.cg_offset_x)<.01&&Math.abs(end.cg_offset_z)<.01&&Math.abs(end.theta)<15)
 }finally{await command('sim/operation/pause_on')}
}else if(mode==='stream'){
 // Run with the standalone window waiting at first run and no other client
 // connected. This verifies the aircraft transmitter without clicking any UI.
 const {createConnection}=await import('node:net')
 const {readFile}=await import('node:fs/promises')
 const {join}=await import('node:path')
 const [,port]=(await readFile(join(process.env.LOCALAPPDATA,'SoaringLab','AircraftData','JS3.session'),'utf8')).trim().split(/\s+/).map(Number)
 assert.ok(port>=1024&&port<=65535)
 await command('soaringlab/panel/xcsoar')
 await wait(900)
 const sock=createConnection({host:'127.0.0.1',port})
 let buffer='',error
 sock.on('data',chunk=>{buffer+=chunk.toString('ascii')})
 sock.on('error',e=>{error=e})
 try{
   await command('sim/operation/pause_off')
   for(let i=0;i<35&&!error&&buffer.split('$LXWP0').length<4;i++)await wait(200)
   if(error)throw error
   const lines=buffer.trim().split('\r\n')
   for(const prefix of ['GPGGA','GPRMC','LXWP0']){
     const frames=lines.filter(l=>l.startsWith('$'+prefix+','))
     assert.ok(frames.length>=2&&new Set(frames).size>=2,prefix+' updates')
     console.log(prefix,frames.length,frames.at(-1))
   }
   for(const line of lines){
     const [body,sum]=line.slice(1).split('*')
     assert.equal(parseInt(sum,16),[...body].reduce((a,v)=>a^v.charCodeAt(0),0))
   }
 }finally{
   sock.destroy()
   await command('sim/operation/pause_on')
   await command('soaringlab/panel/page')
 }
}else if(mode==='xc'){
 await command('soaringlab/panel/xcsoar')
 await wait(5000)
 try{await command('sim/operation/pause_off');await wait(3400);await sample();await shot()}
 finally{await command('sim/operation/pause_on')}
}else{await sample();await shot()}
