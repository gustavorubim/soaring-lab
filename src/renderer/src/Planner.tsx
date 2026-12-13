import { useEffect,useState,useRef } from 'react'
import { ArrowDown, ArrowUp, Plus, X, Route, Wind, Monitor, Scan, Radio, Download, Flag, MapPin } from 'lucide-react'
import { RegionalMap, type Fix } from './RegionalMap'
import type { Setup } from '../../shared/types'
import { sites, range, bearing, routeLength, validate, type Geo,type Turn,type Region } from '../../shared/task'
import './planner.css'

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
  const cells=live?.cells||[]
  const target=points[next]
  const home=homes[site]
  const closest=live&&cells.length?cells.map((p,i)=>({distance:range(p,live),i})).sort((a,b)=>a.distance-b.distance)[0]:null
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
  useEffect(()=>{if(active){load(null);void getMap(site)}},[site,active])
  if(!open)return null
  function reset(){advance(-1);start(false);alt(undefined);setGain(undefined)}
  function change(p:Turn[],keep=true){
    if(keep)remember(points)
    update(p);reset();tell('')
  }
  function add(p:Geo){
    if(points.length>=10){tell('A task holds up to 10 points.');return}
    const thermal=cells.findIndex(c=>range(c,p)<.05)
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
  const nearby=live&&range(live,home)<160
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
  return <main className={'planner'+(mirror?' watching':'')}>
    <div className="planningHead">
      <select aria-label="Map region" value={site} onChange={e=>{
        const s=e.target.value as Site
        choose(s);change(saved(s),false);remember(undefined);fit([homes[s],sites[s].air]);draw(false)
      }}>
        <option value="YPAD">Adelaide · YPAD</option><option value="LIMW">Aosta · LIMW</option>
      </select>
      <span className="fix"><Radio/>{live?(live.paused?'Paused':'Live'):'Offline'}</span>
      {live&&<><b>{Math.round(live.alt)} m <small>MSL</small></b><b>{Math.round(live.ias)} km/h</b>
        <b className={live.te>0?'rising':''}>{live.te>0?'+':''}{live.te.toFixed(1)} m/s <small>TE</small></b></>}
      <button id="mirror" aria-pressed={mirror} onClick={()=>show(!mirror)}><Monitor/> {mirror?'Task planner':'XCSoar mirror'}</button>
    </div>
    <div className="planBody">
      <div className="regionChart">
        <RegionalMap base={map} home={home} live={live} trail={trail} points={points} editing={editing&&!mirror} add={add} focus={focus} next={next}/>
        <div className="mapBadges">
          {!!cells.length&&<button onClick={()=>fit(cells)}><Wind/>{cells.length} {cells.length===1?'core':'cores'} · {closest!.distance.toFixed(1)} km nearest</button>}
          {points.length>0&&<button onClick={()=>fit(points)}><Scan/>Fit task</button>}
          {!map&&<button disabled={busy} onClick={()=>getMap(site,true)}><Download/>{busy?'Reading map…':'Get map · '+(site==='LIMW'?'40':'2')+' MB'}</button>}
        </div>
        {target&&live&&<div className="nextLeg"><Flag/><div><strong>{target.name} · {range(live,target).toFixed(1)} km · {Math.round(bearing(live,target))%360}°T</strong>
          <small>{next===0?(started?'Exit the start cylinder':'Enter the start cylinder'):'Enter the 500 m cylinder'} · Leg {next+1} of {points.length}</small></div></div>}
        {editing&&!mirror&&<div className="tapHint">Click to add a point · Drag to pan</div>}
        <div className="mapKey"><span>Climb</span><span>Sink</span><span>Practice core</span><span>Task</span></div>
      </div>
      {mirror?<Mirror/>:<aside>
        <div className="practice">
          <h3><Wind/> Training lift</h3>
          <div className="liftOptions">
            <button disabled={live?.visible==null} aria-pressed={!live?.visible} onClick={()=>action(()=>window.lab.assist(0))}>Off</button>
            <button disabled={live?.visible==null} aria-pressed={!!live?.visible&&!live.active} onClick={()=>action(()=>window.lab.assist(1))}>Markers</button>
            <button disabled={!live?.visible} aria-pressed={!!live?.active} onClick={()=>action(()=>window.lab.assist(2))}>Assist</button>
          </div>
          <button id="field" disabled={live?.field==null||!nearby} onClick={()=>action(async()=>{
            await window.lab.field();tell('Unpause briefly to place seven cores ahead. Assistance is off.')
          })}><MapPin/>{live?.field?'Recenter':'Place'} seven cores</button>
          <p>{live&&!nearby?'Choose the region containing your flight.':live?.field==null?'Connect a JS3 with the latest lift plugin.':live.active?'Energy assistance enabled. Turn off to measure your glide.':'Markers show practice positions. The trail shows measured climb and sink.'}</p>
        </div>
        <div className="taskHead"><h3><Route/> Task</h3><strong>{routeLength(points).toFixed(1)} km</strong></div>
        <div className="planActions">
          <button id="addTurn" className="primary" aria-pressed={editing} onClick={()=>{draw(!editing);reset()}}><Plus/>{editing?'Done':'Add points'}</button>
          {cells.length===7&&nearby?<button id="circuit" onClick={circuit}>Use cores</button>:<button onClick={()=>add(home)}>Add {site}</button>}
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
      </aside>}
      {note&&<button className="planNote" onClick={()=>tell('')}>{note}<X/></button>}
    </div>
  </main>
}
