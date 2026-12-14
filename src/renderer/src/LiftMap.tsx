import {useEffect,useState} from 'react'
import type {API} from '../../shared/types'
type Fix=Awaited<ReturnType<API['status']>>
type Point={lat:number;lon:number}
function vector(a:Point,b:Point){
  return [(b.lon-a.lon)*111320*Math.cos(a.lat*Math.PI/180),(a.lat-b.lat)*111320]
}
export function LiftMap({fix}:{fix:Fix}){
  const [trail,save]=useState<Fix[]>([])
  useEffect(()=>{
    save(old=>{
      const last=old.at(-1)
      const dist=last?Math.hypot(...vector(last,fix)):Infinity
      if(!fix.visible)return []
      if(dist>450||last?.name!==fix.name)return [fix]
      return dist>3?[...old.slice(-149),fix]:old
    })
  },[fix])
  if(!fix.visible)return null
  if(fix.sky?.dynamic)return <p>{fix.active?'Lift and sink active':'Forces off'} · {fix.sky.updraft.toFixed(2)} m/s applied. See Planner for the evolving field.</p>
  const cell=fix.cell
  const origin=cell?{lat:(cell.lat+fix.lat)/2,lon:(cell.lon+fix.lon)/2}:fix
  const dist=cell?Math.hypot(...vector(fix,cell)):0
  const scale=148/Math.max(1300,dist+650)
  function xy(p:Point){const [x,y]=vector(origin,p);return [225+x*scale,105+y*scale]}
  const [x,y]=xy(fix),[cx,cy]=xy(origin===fix?fix:cell!)
  return <div className="liftMap">
    <svg viewBox="0 0 450 210" role="img" aria-label="North up local thermal map">
      <defs>
        <pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse" x={x} y={y}>
          <path d="M0 30V0H30" stroke="#31516b" fill="none"/>
        </pattern>
        <radialGradient id="core"><stop stopColor="#24e3cd" stopOpacity=".6"/><stop offset="100%" stopColor="#38c9ea" stopOpacity=".09"/></radialGradient>
      </defs>
      <rect width="450" height="210" fill="url(#grid)"/>
      {cell&&<g>
        <circle cx={cx} cy={cy} r={scale*300} stroke="#61cedd" strokeDasharray="4 4" fill="url(#core)"/>
        <circle cx={cx} cy={cy} r={scale*100} stroke="#8ff6e9" fill="none"/>
        <path d={'M'+x+' '+y+'L'+cx+' '+cy} stroke="#7bd7fd" strokeDasharray="2 4"/>
        <text x={cx+14} y={cy-5}>SIM Thermal</text>
        <text x={cx+14} y={cy+12}>{Math.round(dist)} m</text>
      </g>}
      {trail.map((p,i)=>{const [a,b]=xy(p);return <circle key={i} cx={a} cy={b} r="2.6" fill={p.te>.3?'#6affaf':p.te<-.3?'#ffae48':'#bbcfe1'}/>})}
      <path transform={`translate(${x},${y}) rotate(${fix.track})`} d="M0 -12 L8 8 0 4 -8 8Z" fill="white" stroke="#0c233b"/>
      <text x="14" y="21">N ↑</text>
      <text x="14" y="195">{fix.lat.toFixed(4)}°  {fix.lon.toFixed(4)}°</text>
      <path d={`M435 191v4h-${500*scale}v-4`} stroke="white" fill="none"/>
      <text x="435" y="185" textAnchor="end">500 m</text>
      {!cell&&<text x="20" y="50">Unpause to place the cell</text>}
    </svg>
    <p>Green shows climb and amber shows sink. Reopen XCSoar after placement to load SIM Thermal. Zoom to 10 km or closer.</p>
  </div>
}
