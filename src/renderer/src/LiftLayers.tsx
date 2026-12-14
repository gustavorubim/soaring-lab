import {useEffect,useState} from 'react'
import {Layers3,X,ArrowDown} from 'lucide-react'
import {windAt,ridgeEnabled,waveEnabled,type Layers,type Wind,type Terrain} from '../../shared/lift'
import type {API,Setup} from '../../shared/types'

export function useLiftLayers(open:boolean,site:Setup['site'],hasMap:boolean,altitude?:number){
  const [layers,setLayers]=useState<Layers>({thermals:true,trail:true,ridge:true,wave:true})
  const [terrain,setTerrain]=useState<Terrain|null>(null)
  const [failure,failed]=useState(false)
  const [weather,read]=useState<Awaited<ReturnType<API['weather']>>>(null)
  const [preview,plan]=useState(false)
  const [manual,edit]=useState<Wind>({from:270,speed:13,stable:true})
  useEffect(()=>{
    let cancelled=false
    setTerrain(null);failed(false)
    if(hasMap)window.lab.terrain(site).then(t=>{
      if(!cancelled){setTerrain(t);failed(!t)}
    }).catch(()=>{if(!cancelled)failed(true)})
    return ()=>{cancelled=true}
  },[site,hasMap])
  useEffect(()=>{
    if(!open)return
    let done=false, timer:ReturnType<typeof setTimeout>
    async function poll(){
      const value=await window.lab.weather().catch(()=>null)
      if(done)return
      read(value)
      timer=setTimeout(poll,7000)
    }
    poll()
    return ()=>{done=true;clearTimeout(timer);read(null)}
  },[open])
  const wind=preview?manual:weather&&altitude!==undefined?
    windAt(weather.speed,weather.from,weather.altitudes,weather.temperatures,altitude):null
  return {terrain,layers,setLayers,wind,preview,plan,manual,edit,hasMap,failure,weather}
}

export function LiftLayers({state,count}:{state:ReturnType<typeof useLiftLayers>;count:number}){
  const [expanded,toggle]=useState(false)
  const {layers,setLayers,terrain,wind,preview,plan,manual,edit,hasMap,failure,weather}=state
  const available=!hasMap?'Get a regional map':failure?'Elevation unavailable':!terrain?'Reading terrain…':!wind?'Waiting for wind':null
  const conditions=wind?(wind.speed<.5?'Calm':Math.round(wind.from)+'° · '+Math.round(wind.speed*1.944)+' kt'):'No wind data'
  const rows:[keyof Layers,string,string][]=[
    ['thermals','Practice thermals',count?count.toLocaleString()+' · 100 m core · 300 m edge':'No active cores'],
    ['ridge','Ridge potential',available||(!ridgeEnabled(wind)?'Light wind':'Windward slopes')],
    ['wave','Wave potential',available||(waveEnabled(wind)?'Lee areas':wind!.speed<10?'Light wind':wind!.stable===false?'Unstable layer':'Stability unknown')],
    ['trail','Energy trail','Measured climb and sink']
  ]
  return <div className="liftLayers">
    <button id="liftLayers" className={preview?'simulated':''} aria-expanded={expanded} onClick={()=>toggle(!expanded)}>
      <Layers3/> {preview?'Wind preview':'Lift layers'} <span>{conditions}</span>
    </button>
    {expanded&&<div className="layerPanel">
      <div className="layerTitle">Map overlays<button title="Close overlays" onClick={()=>toggle(false)}><X/></button></div>
      {rows.map(([key,label,detail])=><label className={'layerRow '+key} key={key}>
        <i/><span>{label}<small>{detail}</small></span>
        <input type="checkbox" aria-label={label} checked={layers[key]} onChange={()=>setLayers({...layers,[key]:!layers[key]})}/>
      </label>)}
      <div className="windSource">
        <button id="liveWind" aria-pressed={!preview} onClick={()=>plan(false)}>Simulator</button>
        <button id="previewWind" aria-pressed={preview} onClick={()=>plan(true)}>Preview</button>
      </div>
      {preview?<div className="windSliders">
        <label>Wind from <b>{manual.from}°</b><ArrowDown style={{transform:'rotate('+manual.from+'deg)'}}/>
          <input aria-label="Preview wind direction" type="range" min="0" max="355" step="5" value={manual.from} onChange={e=>edit({...manual,from:+e.target.value})}/>
        </label>
        <label>Speed <b>{Math.round(manual.speed*1.944)} kt</b>
          <input aria-label="Preview wind speed" type="range" min="0" max="25" value={manual.speed} onChange={e=>edit({...manual,speed:+e.target.value})}/>
        </label>
        <label><input type="checkbox" checked={!!manual.stable} onChange={()=>edit({...manual,stable:!manual.stable})}/> Assume stable air</label>
        <small>Preview leaves simulator weather unchanged.</small>
      </div>:wind&&<p>Wind at aircraft · {conditions}
        {Number.isFinite(weather?.vertical)&&<><br/>Vertical air speed · {weather!.vertical.toFixed(1)} m/s</>}</p>}
      <p>Ridge and wave shading estimates where to look for lift. Click a thermal for its bearing. Click again for its radius.</p>
    </div>}
  </div>
}
