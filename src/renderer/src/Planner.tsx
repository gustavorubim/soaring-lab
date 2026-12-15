import { useEffect,useState,useRef,useMemo } from 'react'
import { ArrowDown, ArrowUp, Plus, X, Route, Wind, Monitor, Scan, Radio, Download, Flag, MapPin } from 'lucide-react'
import { RegionalMap, type Fix } from './RegionalMap'
import type { Setup } from '../../shared/types'
import { sites, range, bearing, routeLength, validate, type Geo,type Turn,type Region } from '../../shared/task'
import './planner.css'
import {blind,evolve,type Thermal} from '../../shared/sky'
import {regionalCells} from '../../shared/region'
import {LiftLayers,useLiftLayers} from './LiftLayers'
import {ridgeEnabled,waveEnabled} from '../../shared/lift'

type Site=Setup['site']
const airport=(site:Site):Turn=>({lat:sites[site].lat,lon:sites[site].lon,name:site})
const homes={YPAD:airport('YPAD'),LIMW:airport('LIMW')}
const startingSite=():Site=>{
  try{return JSON.parse(localStorage.getItem('setup')||'{}').site==='LIMW'?'LIMW':'YPAD'}catch{return 'YPAD'}
}
function saved(site:Site):Turn[]{
  try{
    const points=JSON.parse(localStorage.getItem('route.'+site)||'[]')
    if(Array.isArray(points)&&points.length<=10&&points.every(p=>typeof p.name==='string'&&Number.isFinite(p.lat)&&Number.isFinite(p.lon)))return points
  }catch{ /* start a clean draft */ }
  return []
}
function Mirror(){
  const [url,frame]=useState('')
  const [supported,allow]=useState(true)
  useEffect(()=>{
    let stop=false,timer:ReturnType<typeof setTimeout>
    async function poll(){
      const image=await window.lab.mirror(true).catch(()=>'')
      if(stop)return
      frame(image)
      timer=setTimeout(poll,image?350:850)
    }
    window.lab.versions('config').then(v=>{if(!stop){allow(v.windows);if(v.windows)poll()}})
    return ()=>{stop=true;clearTimeout(timer);void window.lab.mirror(false)}
  },[])
  return <section className="mirrorBox">
    {url?<img alt="Live read-only XCSoar display" src={url}/>:<div><Monitor/>
      <h3>XCSoar mirror</h3>{supported?<><p>Open the managed XCSoar window and leave it unminimized. It can stay behind the simulator.</p>
        <button className="primary" onClick={()=>window.lab.xcsoar(true)}>Open XCSoar</button></>:<p>The cockpit mirror currently requires Windows.</p>}</div>}
    <small>{url?'Live mirror · Use XCSoar for input':'No frame received'}</small>
  </section>
}

export function Planner({open}:{open:boolean}){
  const [site,choose]=useState<Site>(startingSite)
  const [points,update]=useState<Turn[]>(()=>saved(site))
  const [free,fly]=useState(true)
  const [inspect,aim]=useState<Geo|null>(null)
  const [focus,fit]=useState<Geo[]>([homes[site],sites[site].air])
  const [editing,draw]=useState(false)
  const [next,advance]=useState(-1)
  const [mirror,show]=useState(false)
  const [live,setLive]=useState<Fix>()
  const [trail,setTrail]=useState<Fix[]>([])
  const [note,tell]=useState('')
  const [map,load]=useState<Region|null>(null)
  const [busy,wait]=useState(false)
  const [started,start]=useState(false)
  const [undo,remember]=useState<Turn[]>()
  const request=useRef(0)
  const target=free?undefined:points[next]
  // Free flight follows the aircraft's map without switching the task draft.
  const mapSite=free&&live?(['YPAD','LIMW'] as Site[]).find(s=>range(live,homes[s])<160)??site:site
  const home=homes[mapSite]
  const nearby=live&&range(live,home)<160
  const aircraft=free||nearby?live:undefined
  const sky=aircraft?.sky?.dynamic?aircraft.sky:null
  const cells=blind(sky)?[]:aircraft?.cells||[]
  const key=JSON.stringify([aircraft?.version,cells])
  const layout=useMemo(()=>[...cells,...regionalCells(cells,aircraft?.version??0)],[key])
  const sources=useMemo(()=>sky?evolve(layout,sky,aircraft!.alt):layout,[layout,sky])
  const selected=sky&&inspect?sources.find(p=>(p as Thermal).id===(inspect as Thermal).id)??null:inspect
  useEffect(()=>{aim(null)},[key,free])
  const autoFit=useRef(true)
  useEffect(()=>{
    autoFit.current=true
  },[site])
  useEffect(()=>{
    if(free||!autoFit.current||!nearby||points.length)return
    autoFit.current=false
    fit([home,sites[site].air,live,...cells,...points])
  },[site,nearby,live,free])
  const visibleMap=free&&live&&!nearby?null:map
  const overlay=useLiftLayers(open,mapSite,!!visibleMap,aircraft?.alt)
  const {layers,wind,terrain}=overlay
  const local=useMemo(()=>aircraft?sources.flatMap((p,i)=>{
    if(Math.abs(p.lat-aircraft.lat)>.1)return []
    const distance=range(p,aircraft)
    return distance<=10?[{p,i,distance,course:Math.round(bearing(aircraft,p))%360}]:[]
  }).sort((a,b)=>a.distance-b.distance):[],[aircraft,sources])
  const [startAlt,alt]=useState<number>()
  const [gain,setGain]=useState<number>()
  const [active,activate]=useState(false)
  useEffect(()=>{if(open)activate(true)},[open])
  useEffect(()=>{localStorage.setItem('route.'+site,JSON.stringify(points))},[points,site])
  useEffect(()=>{
    if(!active)return
    let stop=false,timer:ReturnType<typeof setTimeout>
    async function poll(){
      const fix=await window.lab.status().catch(()=>undefined)
      if(stop)return
      setLive(fix)
      if(fix && !fix.paused)setTrail(old=>{
        const last=old.at(-1)
        if(!last||last.name!==fix.name||range(last,fix)>.6)return [fix]
        return range(last,fix)>.004?[...old.slice(-1499),fix]:old
      })
      timer=setTimeout(poll,850)
    }
    poll()
    return ()=>{stop=true;clearTimeout(timer)}
  },[active])
  useEffect(()=>{
    if(!live||live.paused||!target)return
    if(next===0){
      if(!started&&range(target,live)<=.5){start(true);alt(live.alt)}
      if(started&&range(target,live)>.5)advance(1)
    }else if(range(target,live)<=.5){
      if(next===points.length-1&&startAlt!==undefined)setGain(live.alt-startAlt)
      advance(next+1)
    }
  },[live,target,started,next,points.length,startAlt])
  async function getMap(s:Site,download=false){
    const id=++request.current
    wait(true)
    try{
      const data=await window.lab.region(s,download)
      if(id===request.current)load(data)
    }catch(e){if(id===request.current)tell(String(e).split('Error: ').pop()!.slice(0,185))}
    finally{if(id===request.current)wait(false)}
  }
  useEffect(()=>{if(active){load(null);void getMap(mapSite)}},[mapSite,active])
  if(!open)return null
  function reset(){advance(-1);start(false);alt(undefined);setGain(undefined)}
  function change(p:Turn[],keep=true){
    aim(null)
    if(keep)remember(points)
    update(p);reset();tell('')
  }
  function add(p:Geo){
    if(points.length>=10){tell('A task holds up to 10 points.');return}
    const thermal=sources.findIndex(c=>range(c,p)<.05)
    const name=thermal>=0?'Lift '+(thermal+1):range(home,p)<.05?site:'Point '+(points.length+1)
    change([...points,{lat:p.lat,lon:p.lon,name}])
  }
  function move(i:number,n:number){
    const list=[...points]
    list.splice(i+n,0,...list.splice(i,1))
    change(list)
  }
  async function action(fn:()=>Promise<void>){
    tell('')
    try{await fn()}catch(e){tell(String(e).split('Error: ').pop()!.slice(0,180))}
  }
  function circuit(){
    const route=cells.map((c,i)=>({...c,name:'Lift '+(i+1)}))
    change([...route,route[0]]);fit(route);draw(false)
  }
  function starter(){
    const p=sites[site].air
    const first={...p,name:'Air start'}
    const route=[first,{lat:p.lat-.005,lon:p.lon+.046,name:'East gate'},
      {lat:p.lat+.029,lon:p.lon+.022,name:'North gate'},first]
    change(route);fit(route);draw(false)
  }
  function mode(value:boolean){
    aim(null);draw(false);fly(value);tell('');show(false)
    if(!value){
      autoFit.current=false
      fit(points.length?[...points]:live&&range(live,homes[site])<160?[live,...cells]:[homes[site],sites[site].air])
    }else if(free&&aircraft)fit([aircraft,...local.map(t=>t.p)])
  }
  return <main className={'planner'+(mirror?' watching':'')}>
    <div className="planningHead">
      <div className="flightMode">
        <button id="freeFlight" aria-pressed={free} onClick={()=>mode(true)}>Free flight</button>
        <button id="taskMode" aria-pressed={!free} onClick={()=>mode(false)}>Task</button>
      </div>
      {free&&live?<span className="fix">{nearby?sites[mapSite].name+' · '+mapSite:'Local grid'}</span>:<select aria-label="Map region" value={site} onChange={e=>{
        const s=e.target.value as Site
        mode(false)
        choose(s);change(saved(s),false);remember(undefined);fit([homes[s],sites[s].air]);draw(false)
      }}>
        <option value="YPAD">Adelaide · YPAD</option><option value="LIMW">Aosta · LIMW</option>
      </select>}
      <span className="fix"><Radio/>{live?(live.paused?'Paused':'Live'):'Offline'}</span>
      {live&&<><b>{Math.round(live.alt)} m <small>MSL</small></b><b>{Math.round(live.ias)} km/h</b>
        <b className={live.te>0?'rising':''}>{live.te>0?'+':''}{live.te.toFixed(1)} m/s <small>TE</small></b></>}
      <button id="mirror" aria-pressed={mirror} onClick={()=>show(!mirror)}><Monitor/> {mirror?'Show controls':'XCSoar mirror'}</button>
    </div>
    <div className="planBody">
      <div className="regionChart">
        <RegionalMap base={visibleMap} home={home} live={aircraft} trail={aircraft?trail:[]} points={free?[]:points}
          editing={editing&&!mirror} add={add} focus={focus} next={free?-1:next} layers={layers} wind={wind}
          labels={local.slice(0,5).map(t=>t.i)} terrain={visibleMap?terrain:null} free={free} sources={sources} inspect={selected} aim={aim}/>
        <LiftLayers state={overlay} count={sources.length}/>
        <div className="mapBadges">
          {!!sources.length&&layers.thermals&&<button id="nearLift" onClick={()=>{aim(null);fit([aircraft!,...local.map(t=>t.p)])}}><Wind/>{local.length} within 10 km</button>}
          {!free&&points.length>0&&<button onClick={()=>fit(points)}><Scan/>Fit task</button>}
          {!map&&(!free||!live||nearby)&&<button disabled={busy} onClick={()=>getMap(mapSite,true)}><Download/>{busy?'Reading map…':'Get map · '+(mapSite==='LIMW'?'40':'2')+' MB'}</button>}
        </div>
        {target&&live&&<div className="nextLeg"><Flag/><div><strong>{target.name} · {range(live,target).toFixed(1)} km · {Math.round(bearing(live,target))%360}°T</strong>
          <small>{next===0?(started?'Exit the start cylinder':'Enter the start cylinder'):'Enter the 500 m cylinder'} · Leg {next+1} of {points.length}</small></div></div>}
        {editing&&!mirror&&<div className="tapHint">Click to add a point · Drag to pan</div>}
        <div className="mapKey">
          {layers.trail&&trail.length>1&&<><span>Climb</span><span className="sink">Sink</span></>}
          {layers.thermals&&!!cells.length&&<span className="thermals">{sky?'Dynamic cores · outer sink':'Core 100 m · Edge 300 m'}</span>}
          {!free&&!!points.length&&<span className="gate">Task · 500 m</span>}
          {layers.ridge&&terrain&&ridgeEnabled(wind)&&<span className="ridge">Ridge potential</span>}
          {layers.wave&&terrain&&waveEnabled(wind)&&<span className="wave">Wave potential</span>}
        </div>
      </div>
      {mirror?<Mirror/>:<aside>
        <div className="practice">
          <h3><Wind/> Training lift</h3>
          <div className="liftOptions">
            <button disabled={live?.visible==null} aria-pressed={!live?.visible} onClick={()=>action(()=>window.lab.assist(0))}>Off</button>
            <button disabled={live?.visible==null} aria-pressed={!!live?.visible&&!live.active} onClick={()=>action(()=>live?.field===false?window.lab.field():window.lab.assist(1))}>Markers</button>
            <button disabled={!live?.visible} aria-pressed={!!live?.active} onClick={()=>action(()=>window.lab.assist(2))}>Assist</button>
          </div>
          <button id="field" disabled={live?.field==null||(!nearby&&!free)} onClick={()=>action(async()=>{
            await window.lab.field();tell('Unpause briefly to place the field. Assistance is off.')
          })}><MapPin/>{live?.field?'Recenter':'Place'} regional field</button>
          <p>{live&&!nearby&&!free?'Choose the region containing your flight.':live?.field==null?'Load a glider with Global weather installed.':
            !live.visible?'Choose Markers and unpause to see practice thermals around you.':
            blind(sky)?'Hints hidden · '+(live.active?'lift and sink active':'forces off'):
            sky&&cells.length?'Evolving field · '+sky.base+' m MSL · '+(live.active?'lift and sink active':'forces off'):
            !cells.length?'Unpause briefly to place the field.':live.field&&!live.version?'Check Global weather for regional coverage.':
            live.active?'Practice lift is active. Turn it off for glide tests.':'Markers only. Choose Assist in gliding flight for simulated lift.'}</p>
          {aircraft?.ceiling!=null&&<p className="topHeight">Thermal top · {Math.round(aircraft.ceiling)} m MSL</p>}
        </div>
        {free?<section className="nearList">
          <div className="taskHead"><h3>Nearby thermals</h3><strong>10 km</strong></div>
          {!layers.thermals?<p>Enable practice thermals in Lift layers.</p>:!local.length?<p>{aircraft?.visible?'No cores nearby. Recenter the field to place new ones.':'Turn on regional markers to see distance and bearing.'}</p>:
            local.slice(0,5).map(({p,i,distance,course})=><button key={i} aria-pressed={selected===p} onClick={()=>aim(selected===p?null:p)}>
              <ArrowUp style={{transform:'rotate('+course+'deg)'}}/><span>{sky?(p as Thermal).peak.toFixed(1)+' m/s':'T'+(i+1)}</span>
              <small>{String(course).padStart(3,'0')}°T</small><strong>{distance.toFixed(1)} km</strong>
            </button>)}
          <p>Choose a core to see the bearing from your glider. {points.length?'Your task is saved.':'No task required.'}</p>
        </section>:<>
        <div className="taskHead"><h3><Route/> Task</h3><strong>{routeLength(points).toFixed(1)} km</strong></div>
        <div className="planActions">
          <button id="addTurn" className="primary" aria-pressed={editing} onClick={()=>{draw(!editing);reset()}}><Plus/>{editing?'Done':'Add points'}</button>
          {!sky&&cells.length===7&&nearby?<button id="circuit" onClick={circuit}>Practice loop</button>:<button onClick={()=>add(home)}>Add {site}</button>}
        </div>
        {points.length===0&&<><p className="help">Build a route on the map. Start and finish at the same point for a closed circuit. Your draft saves automatically for this region.</p>
          <button id="starter" onClick={starter}>Try a triangle from air start</button></>}
        {points.map((p,i)=><div className={'pointRow'+(i===next?' current':'')} key={i}>
          <b>{i+1}</b><div><input aria-label={'Point '+(i+1)+' name'} maxLength={36} value={p.name} onChange={e=>change(points.map((pt,j)=>i===j?{...pt,name:e.target.value}:pt))}/>
          <small>{i===0?'Start':(i===points.length-1?'Finish':'Turn')+' · '+range(points[i-1],p).toFixed(1)+' km'}</small></div>
          <button title="Move up" disabled={!i} onClick={()=>move(i,-1)}><ArrowUp/></button>
          <button title="Move down" disabled={i===points.length-1} onClick={()=>move(i,1)}><ArrowDown/></button>
          <button title="Remove point" onClick={()=>change(points.filter((_,j)=>j!==i))}><X/></button>
        </div>)}
        <div className="draftBar">
          {undo&&<button onClick={()=>{change(undo,false);remember(undefined)}}>Undo</button>}
          {!!points.length&&<button onClick={()=>change([])}>Clear</button>}
          {points.length>=2&&points.length<10&&range(points[0],points.at(-1)!)>1.01&&<button onClick={()=>change([...points,points[0]])}>Close circuit</button>}
        </div>
        {points.length>=2&&<>
          <button className="trackTask" disabled={!live||!nearby} onClick={()=>action(async()=>{
            validate(points);draw(false);reset();if(!target)advance(0)
          })}><Flag/>{target?'Stop tracking':'Track task'}</button>
          <button id="sendTask" onClick={()=>action(async()=>{
            validate(points);const file=await window.lab.task(points)
            if(file)tell('Saved '+file+'. Load it in XCSoar’s task manager.')
          })}>Save to XCSoar</button>
        </>}
        {gain!==undefined&&<p>Task complete · {gain>=0?'+':''}{Math.round(gain)} m altitude change</p>}
        </>}
      </aside>}
      {note&&<button className="planNote" onClick={()=>tell('')}>{note}<X/></button>}
    </div>
  </main>
}
