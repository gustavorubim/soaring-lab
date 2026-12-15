import { useEffect, useState } from 'react'
import { PlaneTakeoff, Code2, Wind, Radio } from 'lucide-react'
import type { API, Setup } from '../../shared/types'
import './flight.css'
import {SoaringDay} from './SoaringDay'
import {LiftMap} from './LiftMap'

const initial: Setup={acf:'JS3_RES',site:'YPAD',start:'runway',thermal:0,weather:'vfr_few_clouds'}
export function FlightLab() {
  const [setup,edit]=useState<Setup>(()=>{try{return JSON.parse(localStorage.getItem('setup')||'null')||initial}catch{return initial}})
  const [live,setLive]=useState<Awaited<ReturnType<API['status']>>>()
  const [note,report]=useState('')
  const [busy,setBusy]=useState(false)
  useEffect(()=>{localStorage.setItem('setup',JSON.stringify(setup))},[setup])
  useEffect(()=>{
    let stop=false
    let timer:ReturnType<typeof setTimeout>
    async function poll(){
      try{const s=await window.lab.status();if(!stop)setLive(s)}
      catch{if(!stop)setLive(undefined)}
      if(!stop)timer=setTimeout(poll,900)
    }
    poll()
    return ()=>{stop=true;clearTimeout(timer)}
  },[])
  async function action(fn:()=>Promise<string>){
    report('');setBusy(true)
    try{report(await fn())}catch(e){report(String(e).replace(/^.*Error: /,'').slice(0,180))}
    finally{setBusy(false)}
  }
  const select=(key:keyof Setup,label:string,options:string[][])=>(
    <label>{label}<select value={setup[key]??0} onChange={e=>edit({...setup,[key]:key==='thermal'||key==='water'?+e.target.value:e.target.value,...(key==='acf'?{water:0}:{})})}>
      {options.map(([value,title])=><option key={value} value={value}>{title}</option>)}
    </select></label>)
  const level=live?.active?2:live?.visible?1:0
  return <main className="lab">
    <div className="kicker"><i/>X-PLANE 12</div>
    <h1>Flight lab</h1>
    <section className="telemetry">
      <span><Radio/> {live?live.name+' · '+(live.paused?'Paused':'Live'):'Waiting for X-Plane'}</span>
      <span>{live?live.ias.toFixed(0):'—'} km/h</span>
      <span>{live?live.alt.toFixed(0):'—'} m MSL</span>
      <span>{live?live.te.toFixed(2):'—'} m/s TE</span>
      {live?.name==='JS3_RES.acf'&&live.mast!==null&&<span>Mast {(100*live.mast).toFixed(0)}%</span>}
    </section>
    {live?.glider&&<div className="flightbar">
      {live.field==null&&<b>Install Global weather in Hangar, then restart X-Plane.</b>}
      {live.name==='JS3_RES.acf'&&live.mast!==null&&
        <b>{['RES off','Self test','Standby','Extending','Ready','Running','Retracting','Set idle'][live.dcu]} · {live.soc.toFixed(0)}% · {live.kw.toFixed(1)} kW</b>}
      {Object.entries({panel:'Panel view',horizon:'Forward view',master:'RES master',pylon:'Extend / retract'}).map(([k,label],i)=>
        (i<2||live.name==='JS3_RES.acf')&&<button key={k} disabled={busy} onClick={()=>action(async()=>{await window.lab.controls(k);return ''})}>{label}</button>)}
    </div>}
    <SoaringDay sky={live?.sky} alt={live?.alt} ready={live?.field!=null} busy={busy} run={action}/>
    <div className="columns">
      <section><h3><PlaneTakeoff/>New flight</h3>
        {select('acf','Aircraft',[['JS3_RES','JS3 RES · Electric'],['JS3','JS3 · Unpowered'],['ASK21','ASK 21 · Laminar Research']])}
        {select('site','Location',[['YPAD','Adelaide · YPAD'],['LIMW','Aosta · LIMW']])}
        {select('start','Start',[['runway','Runway'],['air',setup.site==='YPAD'?'Airborne · 2,100 m':'Airborne · 2,850 m']])}
        {setup.acf!=='ASK21'&&select('water','Water ballast',(setup.acf==='JS3'?[0,25,50,75,100,125,158]:[0,25,50,55]).map(n=>[String(n),n+' kg']))}
        {select('weather','Sky',[['vfr_few_clouds','Few clouds'],['vfr_scattered','Scattered clouds']])}
        {select('thermal','Native thermals',[['0','Off'],['200','200 ft/min'],['400','400 ft/min'],['600','600 ft/min'],['800','800 ft/min']])}
        <p>{setup.acf==='ASK21'?'Stock ASK 21 · 468 kg. Start airborne for thermal practice. For an aerotow or winch, launch from X-Plane.':'Install the JS3 in Hangar.'} Starting a flight replaces the current simulator session.</p>
        <button className="primary" disabled={busy} onClick={()=>action(async()=>await window.lab.launch(setup)?(setup.start==='air'?'Paused · neutral trim, spoilers stowed. Resume in X-Plane.':'Flight sent to X-Plane.'):'')}>Start flight</button>
      </section>
      <section>
        <h3><Wind/>Lift display</h3>
        <div className="modes">{['Off','Markers','Practice lift'].map((title,i)=>
          <button key={title} aria-pressed={level===i} disabled={busy||live?.visible==null} onClick={()=>action(async()=>{
            if(i>0&&live?.field===false){
              await window.lab.field()
              if(i===1)return ''
            }
            await window.lab.assist(i)
            return ''
          })}>{title}</button>)}</div>
        {live&&<LiftMap fix={live}/>}
        {!live?.visible&&<p>Markers trace total-energy climb and sink. Open Planner → Free flight for all practice thermals. Native thermal locations are unknown.</p>}
        <p>Soaring weather adds lift, sink and roll cues. Glide above 75 m AGL with the motor off to enable it. Select Off for performance testing.</p>
        <h3><Code2/>XCSoar</h3>
        <p>Load the glider before opening XCSoar. Close and reopen XCSoar when changing aircraft. {live?.name==='ASK21.acf'?'The ASK 21 uses the external XCSoar window or Planner mirror.':live?.glider&&!live.name.startsWith('JS3')?'Select the matching polar in XCSoar.':'The JS3 can also display XCSoar in the cockpit.'}</p>
        <p>Close XCSoar, then select a trusted local build. It receives the same GPS and variometer feed.</p>
        <button className="local" disabled={busy} onClick={()=>action(window.lab.custom)}>Run local build…</button>
      </section>
    </div>
    {note&&<button className="notice" onClick={()=>report('')}>{note} ×</button>}
  </main>
}
