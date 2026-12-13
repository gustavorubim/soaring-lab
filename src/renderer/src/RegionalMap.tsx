import {useEffect,useRef,useState} from 'react'
import type {Region,Geo,Turn} from '../../shared/task'
import type {API} from '../../shared/types'
import {range} from '../../shared/task'
import {Plus,Minus,LocateFixed,Scan} from 'lucide-react'
export type Fix=Awaited<ReturnType<API['status']>>
type Props={base:Region|null;home:Turn;live?:Fix;trail:Fix[];points:Turn[];editing:boolean;add:(p:Geo)=>void;focus:Geo[];next:number}

function projection(center:Geo,w:number,h:number,scale:number){
  const north=111.195*scale,east=north*Math.cos(center.lat*Math.PI/180)
  return {
    xy:(p:Geo)=>[w/2+(p.lon-center.lon)*east,h/2+(center.lat-p.lat)*north],
    geo:(x:number,y:number)=>({lat:center.lat-(y-h/2)/north,lon:center.lon+(x-w/2)/east})
  }
}
const clamp=(v:number)=>Math.max(2.5,Math.min(720,v))
export function RegionalMap({base,home,live,trail,points,editing,add,focus,next}:Props){
  const host=useRef<HTMLDivElement>(null)
  const paper=useRef<HTMLCanvasElement>(null)
  const [[w,h],size]=useState([800,600])
  const [center,pan]=useState<Geo>(home)
  const [scale,zoom]=useState(10)
  const [lock,follow]=useState(false)
  const drag=useRef<{x:number;y:number;start:Geo;moving:boolean}|null>(null)
  const {xy,geo}=projection(center,w,h,scale)
  useEffect(()=>{
    const obs=new ResizeObserver(([r])=>size([r.contentRect.width,r.contentRect.height]))
    obs.observe(host.current!)
    return ()=>obs.disconnect()
  },[])
  function fit(list:Geo[]){
    if(!list.length)return
    follow(false)
    const ys=list.map(p=>p.lat),xs=list.map(p=>p.lon)
    const mid={lat:(Math.min(...ys)+Math.max(...ys))/2,lon:(Math.min(...xs)+Math.max(...xs))/2}
    const extents=list.map(p=>projection(mid,0,0,1).xy(p))
    pan(mid)
    zoom(clamp(Math.min((w-135)/(2*Math.max(1,...extents.map(p=>Math.abs(p[0])))),
      (h-155)/(2*Math.max(1,...extents.map(p=>Math.abs(p[1])))),list.length===1?105:145)))
  }
  useEffect(()=>{fit(focus)},[focus,w,h])
  useEffect(()=>{if(lock&&live)pan({lat:live.lat,lon:live.lon})},[lock,live])
  useEffect(()=>{
    const el=host.current!
    function wheel(e:WheelEvent){
      e.preventDefault()
      const rect=el.getBoundingClientRect()
      const dx=e.clientX-rect.left-w/2,dy=e.clientY-rect.top-h/2
      const z=clamp(scale*Math.exp(-Math.max(-250,Math.min(250,e.deltaY))*.0025))
      follow(false);pan(geo(w/2+dx*(1-scale/z),h/2+dy*(1-scale/z)));zoom(z)
    }
    el.addEventListener('wheel',wheel,{passive:false})
    return ()=>el.removeEventListener('wheel',wheel)
  },[center,scale,w,h])

  useEffect(()=>{
    const canvas=paper.current!,ratio=Math.min(devicePixelRatio,2)
    canvas.width=w*ratio;canvas.height=h*ratio
    const ctx=canvas.getContext('2d')!
    ctx.scale(ratio,ratio)
    ctx.fillStyle=base?'#eff1e8':'#e9f1f2';ctx.fillRect(0,0,w,h)
    const grid=scale<9?10:scale<35?5:scale<100?1:.25
    const [gx,gy]=xy(home)
    ctx.fillStyle='#678a9622'
    for(let x=gx%(scale*grid);x<w;x+=scale*grid)ctx.fillRect(x,0,1,h)
    for(let y=gy%(scale*grid);y<h;y+=scale*grid)ctx.fillRect(0,y,w,1)
    if(!base)return
    const colors=['#deded3','#add5e7','#9ccddf','#d7cab0','#c3b49a']
    for(const [layer,data] of base.shapes){
      if(layer===3 && scale<7)continue
      ctx.beginPath()
      for(let i=0;i<data.length;i+=2){
        const [x,y]=xy({lon:data[i],lat:data[i+1]})
        if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y)
      }
      if(layer<2){ctx.fillStyle=colors[layer];ctx.fill()}
      else{ctx.lineWidth=layer===4?1.7:1;ctx.strokeStyle=colors[layer];ctx.stroke()}
    }
    const used:number[][]=[]
    for(const [level,lat,lon,name] of base.places){
      if((level>=7 && scale<14)||(level===8 && scale<35))continue
      const [x,y]=xy({lat,lon})
      if(x<0||x>w||y<0||y>h||!name)continue
      const length=name.length*6+22
      if(used.some(([a,b,c])=>Math.abs(y-b)<21 && a<x+length && x<a+c))continue
      used.push([x,y,length])
      ctx.font=(level===5?'bold 16':level===6?'600 13':'500 11')+'px Inter, sans-serif'
      ctx.fillStyle=level===5?'#223f4a':'#607576'
      ctx.fillRect(x-2,y-2,4,4)
      ctx.lineWidth=3;ctx.strokeStyle='#f7f7efd0'
      ctx.strokeText(name,x+6,y+4);ctx.fillText(name,x+6,y+4)
    }
  },[base,center,scale,w,h,home])

  const cells=live?.cells||[]
  const scaleBar=[.05,.1,.2,.5,1,2,5,10,20,50].filter(n=>n*scale<130).at(-1)||.05
  const all=[home,...points,...cells,...(live?[live]:[])]
  const [hx,hy]=xy(home)
  return <div className={'mapSurface'+(editing?' drawing':'')} ref={host} data-map={base?'regional':'grid'}
    onPointerDown={e=>{
      if(e.button!==0||(e.target as Element).closest('button'))return
      e.currentTarget.setPointerCapture(e.pointerId)
      drag.current={x:e.clientX,y:e.clientY,start:center,moving:false}
    }}
    onPointerMove={e=>{
      const d=drag.current;if(!d)return
      const dx=e.clientX-d.x,dy=e.clientY-d.y
      if(Math.hypot(dx,dy)>4)d.moving=true
      if(d.moving){follow(false);pan(projection(d.start,w,h,scale).geo(w/2-dx,h/2-dy))}
    }}
    onPointerCancel={()=>drag.current=null}
    onPointerUp={e=>{
      const d=drag.current;drag.current=null
      if(!d||d.moving||!editing)return
      const r=e.currentTarget.getBoundingClientRect(),p=geo(e.clientX-r.left,e.clientY-r.top)
      const near=[...cells,home,...points].sort((a,b)=>range(p,a)-range(p,b))[0]
      add(range(p,near)*scale<14?near:p)
    }}>
    <canvas ref={paper}/>
    <svg className="overflight" role="img" aria-label="Regional task map with simulator thermal positions">
      <defs><radialGradient id="bubble"><stop stopColor="#02e5c3" stopOpacity=".55"/><stop offset="1" stopColor="#04ceb4" stopOpacity=".05"/></radialGradient></defs>
      <g transform={'translate('+hx+','+hy+')'}><circle r="9" fill="white" stroke="#4a6482" strokeWidth="2"/><path d="M-4 5L4 -5" stroke="#4a6482" strokeWidth="4"/><text x="15" y="-7">{home.name}</text></g>
      {cells.map((c,i)=>{
        const [x,y]=xy(c)
        return <g key={i} transform={'translate('+x+','+y+')'}><circle r={Math.max(13,.3*scale)} fill="url(#bubble)" stroke="#01968c" strokeDasharray="4 3"/>
          <circle r={Math.max(7,.1*scale)} fill="#058e82" fillOpacity=".88" stroke="white"/>
          <path d="M-3 1L0 -3L3 1M0 -3V4" fill="none" stroke="white" strokeWidth="1.5"/>
          {scale>18&&<text x="13" y="-9">T{i+1}</text>}</g>
      })}
      {trail.map((p,i)=>{
        if(!i||range(p,trail[i-1])>.6)return null
        const [x,y]=xy(p),[a,b]=xy(trail[i-1])
        return <line key={i} x1={a} y1={b} x2={x} y2={y} stroke={p.te>.3?'#009564':p.te<-.3?'#dd8d13':'#687d95'} strokeWidth="3" strokeLinecap="round"/>
      })}
      {points.length>1&&<polyline points={points.map(p=>xy(p).join(',')).join(' ')} stroke="#dc552b" strokeDasharray="8 4" strokeWidth="2.5" fill="none"/>}
      {points.map((p,i)=>{
        const [x,y]=xy(p)
        return <g key={i} transform={'translate('+x+','+y+')'}><circle r={Math.max(13,.5*scale)} fill="#e4552410" stroke={next===i?'#ae3113':'#e86234'} strokeWidth={next===i?3:1.2}/>
          <g transform={cells.some(c=>range(c,p)<.05)?'translate(-13,12)':''}><circle r="10" fill={next===i?'#132e44':'#dc552b'}/><text className="turnNum" y="4" textAnchor="middle">{i+1}</text></g></g>
      })}
      {live&&<g transform={'translate('+xy(live).join(',')+') rotate('+live.track+')'}><path d="M0 -17L-12 12L0 7L12 12Z" fill="#0d2e50" stroke="white" strokeWidth="2.5"/></g>}
    </svg>
    <div className="mapTools">
      <button title="Zoom in" onClick={()=>zoom(clamp(scale*1.6))}><Plus/></button>
      <button title="Zoom out" onClick={()=>zoom(clamp(scale/1.6))}><Minus/></button>
      <button title="Fit region and route" onClick={()=>fit(all)}><Scan/></button>
      <button title="Follow aircraft" disabled={!live} aria-pressed={lock} onClick={()=>{follow(!lock);if(!lock)zoom(Math.max(48,scale))}}><LocateFixed/></button>
    </div>
    <div className="mapScale"><b style={{width:scaleBar*scale}}/>{scaleBar<1?scaleBar*1000+' m':scaleBar+' km'}</div>
    <div className="mapCredit">{base?'XCSoar · © OpenStreetMap contributors':'Local grid'} · N ↑</div>
  </div>
}
