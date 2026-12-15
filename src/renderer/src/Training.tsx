import {useEffect,useMemo,useState,useRef} from 'react'
import {Activity,Download,Upload,Play,Pause,Radio,Flag} from 'lucide-react'
import {analyze,csv,parseFlight,pointAt,speedToFly,validFix,type Fix,type Trace} from '../../shared/debrief'
import example from '../../shared/coastal.csv?raw'
import './training.css'

export function saveFile(data:string,name:string){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([data],{type:'text/plain'}))
  a.download=name;a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),6000)
}
function saved():Trace{
  try{const value=JSON.parse(localStorage.getItem('training.last')||'null')
    if(value&&typeof value.name==='string')return {name:value.name,rows:parseFlight(value.csv)}
  }catch{}
  return {name:'New flight',rows:[]}
}
function stamp(s:number){return Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0')}
function shape(rows:Fix[],ghost:Fix[]){
  const origin=rows[0]
  function project(r:Fix){
    return [(r.lon-origin.lon)*111195*Math.cos(origin.lat*Math.PI/180),(origin.lat-r.lat)*111195]
  }
  let minX=-80,maxX=80,minY=-80,maxY=80
  for(const r of [...rows,...ghost]){
    const [x,y]=project(r)
    minX=Math.min(x,minX);maxX=Math.max(x,maxX);minY=Math.min(y,minY);maxY=Math.max(y,maxY)
  }
  const scale=Math.min(642/(maxX-minX),276/(maxY-minY))
  function place(r:Fix){
    const [x,y]=project(r)
    return [(x-(maxX+minX)/2)*scale+350,(y-(maxY+minY)/2)*scale+160]
  }
  const segments:string[]=['','','']
  for(let i=1;i<rows.length;i++){
    const r=rows[i];if(r.time-rows[i-1].time>8)continue
    segments[r.kw>.3?2:r.te>0?1:0]+='M'+place(rows[i-1]).join(' ')+'L'+place(r).join(' ')
  }
  return {place,segments,ghost:ghost.map(p=>place(p).join(',')).join(' ')}
}
const challenges=[['Core finder','Hold +1.0 m/s total energy for 20 seconds on average.'],['Three turns','Complete three circles and gain 50 metres in turns.'],['Distance','Cover 10 km along your ground track.']] as const
export function Training({open}:{open:boolean}){
  const [flight,set]=useState<Trace>(saved),[ghost,compare]=useState<Trace>({name:'',rows:[]})
  const [demo,showDemo]=useState(false)
  const [running,record]=useState(false),[playing,play]=useState(false),[at,seek]=useState(0)
  const [message,tell]=useState(''),[mc,climb]=useState(1.5),[goal,choose]=useState(0)
  const file=useRef<HTMLInputElement>(null),second=useRef(false)
  const rows=flight.rows
  const end=rows.length?rows.at(-1)!.time-rows[0].time:0
  const stats=useMemo(()=>analyze(rows),[rows])
  const plot=useMemo(()=>rows.length?shape(rows,ghost.rows):null,[rows,ghost.rows])
  const current=running?end:at
  const fix=rows[pointAt(rows,current)]
  const rival=ghost.rows[pointAt(ghost.rows,current)]
  const completed=[(stats.best20??0)>=1,stats.turns.length>=3&&stats.gain>=50,stats.distance>=10][goal]
  useEffect(()=>{
    if(!running)return
    let alive=true,timer=0
    let next:Trace|undefined
    async function tick(){
      try{
        const s=await window.lab.status()
        if(!alive)return
        if(!s.glider)throw Error('Load a glider to start recording.')
        if(next&&!next.name.startsWith(s.name.replace('.acf','')+'  /  ')){record(false);tell('Glider changed. Recording stopped.');return}
        if(s.paused){tell('Paused in X-Plane. Recording will resume with the simulator.');return}
        const {time,lat,lon,alt,ias,te,bank,mass,track}=s
        const q={time,lat,lon,alt,ias,te,bank,mass,track,kw:s.kw??0}
        if(!validFix(q))throw Error('Waiting for valid telemetry.')
        const previous=next?.rows.at(-1)
        if(previous&&(time<previous.time||time-previous.time>15||Math.abs(lat-previous.lat)>.025||Math.abs(lon-previous.lon)>.04)){
          record(false);tell('Flight changed. Saved the previous recording.');return
        }
        if(previous&&time===previous.time)return
        if(!next)next={name:s.name.replace('.acf','')+'  /  '+new Date().toLocaleString(),rows:[]}
        next={...next,rows:[...next.rows,q]}
        showDemo(false);set(next);tell('')
        if(next.rows.length>=30000){record(false);tell('Recording limit reached. Export the CSV.')}
      }catch(e){if(alive)tell(String(e))}
      finally{if(alive)timer=window.setTimeout(tick,800)}
    }
    tick()
    return ()=>{alive=false;clearTimeout(timer)}
  },[running])
  useEffect(()=>{
    if(demo||!rows.length||(running&&rows.length%15))return
    try{localStorage.setItem('training.last',JSON.stringify({name:flight.name,csv:csv(rows)}))}
    catch{tell('Local storage full. Export your flight to keep it.')}
  },[flight,running,demo])
  useEffect(()=>{
    if(!playing||!open)return
    const timer=setInterval(()=>seek(t=>Math.min(end,t+.4)),100)
    return ()=>clearInterval(timer)
  },[playing,open,end])
  useEffect(()=>{if(at>=end)play(false)},[at,end])
  function load(b:boolean){second.current=b;file.current?.click()}
  if(!open)return running?<button className="recording" onClick={()=>record(false)}>● Recording · {stamp(end)} · Stop</button>:null
  const last=stats.turns.at(-1)
  return <main className="training" data-advanced={at>0}>
    <div className="topline"><div><div className="kicker"><i/>FLIGHT TRAINING</div>
      <h1>{running?'Recording flight':'Track & debrief'}</h1></div>
      <div className="actions">
        <input ref={file} type="file" accept=".csv" hidden onChange={async e=>{
          const f=e.target.files?.[0];e.target.value=''
          if(!f)return
          try{
            if(f.size>5000000)throw Error('Choose a CSV under 5 MB.')
            const data={name:f.name,rows:parseFlight(await f.text())}
            if(second.current)compare(data)
            else{showDemo(false);set(data);play(false);seek(0)}
            tell('')
          }catch(err){tell(String(err))}
        }}/>
        {!rows.length&&<button id="exampleFlight" disabled={running} onClick={()=>{
          showDemo(true);set({name:'Coastal front · Example pass',rows:parseFlight(example)});seek(0);tell('')
        }}>Try example</button>}
        <button id="importTrace" disabled={running} onClick={()=>load(false)}><Upload/>Open CSV</button>
        <button disabled={!rows.length} onClick={()=>saveFile(csv(rows),'JS3-flight.csv')}><Download/>Export</button>
        <button className="primary" id="recordFlight" onClick={()=>{play(false);seek(0);record(!running)}}><Radio/>{running?'Stop & save':'Record flight'}</button>
      </div>
    </div>
    {message&&<p role="status">{message}</p>}
    <div className="trainingGrid">
      <section>
        <div className="topline"><b>{flight.name}</b><button disabled={!rows.length} onClick={()=>ghost.rows.length?compare({rows:[],name:''}):load(true)}>{ghost.rows.length?'Remove ghost':'Compare a flight'}</button></div>
        <div className="traceBox">
        {fix&&plot?<svg viewBox="0 0 700 320" aria-label="Ground track, north up">
          <polyline points={plot.ghost} fill="none" stroke="#bdacf5" strokeDasharray="5 5" strokeWidth="2"/>
          {plot.segments.map((d,i)=><path d={d} fill="none" stroke={['#ffa35f','#4ad5ad','#95b8e6'][i]} strokeWidth="3" key={i}/>)}
          {rival&&<circle cx={plot.place(rival)[0]} cy={plot.place(rival)[1]} r="7" fill="#b8a7fa"/>}
          <g transform={'translate('+plot.place(fix).join(' ')+') rotate('+fix.track+')'}><path d="M0 -12L-8 9L0 5L8 9Z" fill="white"/></g>
        </svg>:<div className="empty"><Activity/><h2>Start a flight or open a recording</h2>
          <p>Record here and switch to Planner while you fly. Or choose Start / stop flight recording in X-Plane’s JS3 flight computer menu and open the CSV from %LOCALAPPDATA%&#92;SoaringLab&#92;Flights.</p></div>}
        </div>
        <div className="legend"><span>● Climb</span><span>● Sink</span><span>● Motor</span>{rival&&<span>● {ghost.name} · {Math.round(fix.alt-rival.alt)} m relative</span>}</div>
        <div className="actions"><button id="playFlight" disabled={running||!end} onClick={()=>{if(at>=end)seek(0);play(!playing)}}>{playing?<Pause/>:<Play/>}4×</button>
          <input aria-label="Flight time" type="range" disabled={running||!end} min={0} max={end||1} step=".1" value={current} onChange={e=>seek(+e.target.value)}/>
          <b>{stamp(current)} / {stamp(end)}</b></div>
        <div className="readings">
          <span>Altitude<b>{fix?Math.round(fix.alt)+' m':'—'}</b></span><span>IAS<b>{fix?Math.round(fix.ias)+' km/h':'—'}</b></span>
          <span>Total energy<b>{fix?fix.te.toFixed(1)+' m/s':'—'}</b></span><span>Bank<b>{fix?Math.round(fix.bank)+'°':'—'}</b></span>
        </div>
      </section>
      <aside>
        <section><h3><Flag/> Challenge</h3>
          <select aria-label="Training challenge" value={goal} onChange={e=>choose(+e.target.value)}>{challenges.map(([name],i)=><option key={name} value={i}>{completed&&goal===i?'✓ ':''}{name}</option>)}</select>
          <p>{challenges[goal][1]}</p>
          <div className="summary"><span>Ground track</span><b>{stats.distance.toFixed(1)} km</b>
          <span>Best 20 s TE</span><b>{stats.best20?.toFixed(2)??'—'} m/s</b>
          <span>Circles / gain</span><b>{stats.turns.length} / {Math.round(stats.gain)} m</b>
          <span>Mean in circles</span><b>{stats.mean.toFixed(2)} m/s</b></div>
          <p>{last?'Last circle · '+last.ms.toFixed(2)+' m/s. Strongest samples were '+Math.round(last.offset)+' m toward '+Math.round(last.toward)+'° true from the centre.':'Complete a steady circle above 13° bank to see where the strongest samples were.'}</p>
        </section>
        {/^JS3(_RES)?\b/i.test(flight.name)&&<section><h3>Speed to fly</h3>
          <div className="topline"><b>MacCready</b><b>{mc.toFixed(1)} m/s</b></div>
          <input aria-label="MacCready" type="range" min="0" max="4" step=".1" value={mc} onChange={e=>climb(+e.target.value)}/>
          <strong>{speedToFly(fix?.mass||398,mc)} km/h</strong>
          <p>JS3 still-air estimate at {Math.round(fix?.mass||398)} kg. Limited to the reference polar. Simulation only.</p>
        </section>}
      </aside>
    </div>
    <p>The latest recording is kept on this computer. Export it before replacing it. Ghost flights share geographic coordinates and elapsed time.</p>
  </main>
}
