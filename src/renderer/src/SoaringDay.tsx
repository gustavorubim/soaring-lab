import {saveFile} from './Training'
import {useRef,useState} from 'react'
import {CloudSun} from 'lucide-react'
import {loadDay,saveDay,blind,limits,presets,validDay,type Day,type Sky} from '../../shared/sky'
const labels={wind:'Wind aloft · kt',from:'From · ° true',base:'Cloud base · m MSL',cover:'Cloud cover · %',peak:'Core strength · m/s',period:'Cycle · min',gust:'Turbulence · %',seed:'Pattern seed',terrain:'Slope heating · %',front:'Convergence · %'}
export function SoaringDay({sky,alt,ready,busy,run}:{sky?:Sky|null;alt?:number;ready:boolean;busy:boolean;run:(work:()=>Promise<string>)=>void}){
  const [d,set]=useState<Day>(()=>{
    try{const saved=JSON.parse(localStorage.getItem('day')||'null');if(validDay(saved))return saved}catch{}
    return presets['Club day']
  })
  const file=useRef<HTMLInputElement>(null)
  const [note,notify]=useState('')
  const [open,toggle]=useState(false)
  const change=(day:Day)=>{set(day);localStorage.setItem('day',JSON.stringify(day))}
  const live=!!sky?.dynamic
  return <section className="day">
    <button className="dayHeader" aria-expanded={open} onClick={()=>toggle(!open)}>
      <CloudSun/><strong>Soaring weather</strong><span>{live?sky!.wind+' kt · '+sky!.base+' m MSL · '+(blind(sky)?'Hidden':'Visible'):'Set wind, clouds and thermal cycles'}</span>
      <b>{open?'Close':'Configure'}</b>
    </button>
    {open&&<>
      <div className="dayPresets">{Object.entries(presets).map(([k,v])=><button key={k} aria-pressed={Object.keys(v).every(key=>v[key as keyof Day]===d[key as keyof Day])} onClick={()=>change({...v})}>{k}</button>)}</div>
      <div className="dayGrid">{(Object.keys(labels) as (keyof typeof labels)[]).map(k=>{
        const scale=k==='peak'?10:k==='period'?60:1
        return <label key={k}><span>{labels[k]}</span><b>{d[k]/scale}</b>
          <input type={k==='seed'?'number':'range'} min={limits[k][0]} max={limits[k][1]} step={k==='period'?60:k==='base'?50:1}
            value={d[k]} aria-label={labels[k]} onChange={e=>change({...d,[k]:+e.target.value})}/></label>
      })}</div>
      <label className="waveSetting"><input type="checkbox" checked={!!d.wave} onChange={e=>change({...d,wave:+e.target.checked})}/> Lee wave · requires stable air and at least 10 m/s wind over a crest</label>
      <div className="dayPresets"><strong>Hints</strong>{['Explore','Coach · 90 s','Blind'].map((name,i)=>
        <button key={name} disabled={busy} aria-pressed={(live?sky!.hints:d.hints)===i} onClick={()=>{
          change({...d,hints:i})
          if(live)run(async()=>{await window.lab.changeHints(i);return ''})
        }}>{name}</button>)}</div>
      <div className="dayPresets">
        <input ref={file} type="file" accept=".json" hidden onChange={async e=>{
          const f=e.target.files?.[0];e.target.value=''
          if(!f)return
          try{
            if(f.size>4096)throw Error()
            change(loadDay(await f.text()));notify('Loaded '+f.name+'. Apply to send the settings to X-Plane.')
          }catch{notify('Choose a valid Soaring Lab weather JSON file.')}
        }}/>
        <button onClick={()=>file.current?.click()}>Load weather</button>
        <button disabled={!validDay(d)} onClick={()=>saveFile(saveDay(d),'soaring-weather-'+d.seed+'.json')}>Save weather</button>
      </div>
      {note&&<p role="status">{note}</p>}
      <p>Slope heating uses terrain, water and sun exposure near each core. Convergence adds a moving band across the wind through the first anchor. The coastal exercise places that band manually.</p>
      <p>Apply after starting a flight. This replaces regional wind, turbulence and cloud layers, disables native thermals and places a new field. X-Plane clouds can take a minute to settle and do not identify individual cores.</p>
      <p>Unpause to place the field. Choose <b>Practice lift</b> below to feel it. Hints change immediately on an active day. Coach hides cores after 90 seconds of field time. Restart XCSoar to clear old waypoints.</p>
      {alt!==undefined&&alt>=d.base&&<p><b>Above the selected ceiling.</b> Descend below it or raise the base to encounter lift.</p>}
      {live&&<p>Live · {sky!.from}° at {sky!.wind} kt · {sky!.peak/10} m/s peak · {Math.floor(sky!.elapsed)} s · heating {(100*sky!.heat).toFixed(0)}% · wave {sky!.lee_ms.toFixed(2)} m/s · rotor {sky!.rotor_ms.toFixed(2)} m/s · front {sky!.front_ms.toFixed(2)} m/s · applied {sky!.updraft.toFixed(2)} m/s · roll {sky!.roll_nm.toFixed(0)} N·m</p>}
      <div className="dayPresets">
        <button className="primary" disabled={!ready||busy||!validDay(d)} onClick={()=>run(async()=>{await window.lab.setDay(d);return 'Weather sent. Practice lift is off.'})}>Apply to X-Plane</button>
        <button disabled={!ready||busy} onClick={()=>run(async()=>{await window.lab.setDay(null);return 'Field stopped. Regional weather stays in place.'})}>Stop field · keep weather</button>
      </div>
    </>}
  </section>
}
