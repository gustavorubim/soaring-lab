import {frontLine} from '../../shared/sky'
import {pixels,outerM,gateM,terrainOverlay,type Terrain,type Wind,type Layers} from '../../shared/lift'
import {useEffect,useRef,useState,useMemo} from 'react'
import type {Region,Geo,Turn} from '../../shared/task'
import type {API} from '../../shared/types'
import {range,bearing} from '../../shared/task'
import {Plus,Minus,LocateFixed,Scan} from 'lucide-react'
export type Fix=Awaited<ReturnType<API['status']>>
type Props={base:Region|null;home:Turn;live?:Fix;trail:Fix[];points:Turn[];editing:boolean;add:(p:Geo)=>void;focus:Geo[];next:number
  labels:number[];sources:Geo[];free:boolean;inspect:Geo|null;aim:(p:Geo|null)=>void
  terrain:Terrain|null;wind:Wind|null;layers:Layers}

function projection(center:Geo,w:number,h:number,scale:number){
  const north=111.195*scale,east=north*Math.cos(center.lat*Math.PI/180)
  return {
    xy:(p:Geo)=>[w/2+(p.lon-center.lon)*east,h/2+(center.lat-p.lat)*north],
    geo:(x:number,y:number)=>({lat:center.lat-(y-h/2)/north,lon:center.lon+(x-w/2)/east})
  }
}
const clamp=(v:number)=>Math.max(2.5,Math.min(720,v))
export function RegionalMap({base,home,live,trail,points,editing,add,focus,next,terrain,wind,layers,free,sources,inspect,aim,labels}:Props){
  const host=useRef<HTMLDivElement>(null)
  const paper=useRef<HTMLCanvasElement>(null)
  const [[w,h],size]=useState([800,600])
  const [center,pan]=useState<Geo>(home)
  const [scale,zoom]=useState(10)
  const [lock,follow]=useState(false)
  const drag=useRef<{x:number;y:number;start:Geo;moving:boolean}|null>(null)
  const {xy,geo}=projection(center,w,h,scale)
  const raster=useMemo(()=>{
    if(!terrain)return null
    const image=document.createElement('canvas')
    image.width=terrain.cols;image.height=terrain.rows
    const ctx=image.getContext('2d')!
    const data=ctx.createImageData(image.width,image.height)
    data.data.set(terrainOverlay(terrain,wind,layers))
    ctx.putImageData(data,0,0)
    return image
  },[terrain,wind?.speed,wind?.from,wind?.stable,layers.ridge,layers.wave])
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
      (h-192)/(2*Math.max(1,...extents.map(p=>Math.abs(p[1])))),list.length===1?105:145)))
  }
  const priorFocus=useRef(focus)
  useEffect(()=>{
    if(free&&live){
      follow(true);zoom(clamp((Math.min(w,h)-120)/20))
    }else fit(focus)
  },[free,!!live])
  useEffect(()=>{
    if(priorFocus.current!==focus)fit(focus)
    priorFocus.current=focus
  },[focus])
  useEffect(()=>{
    if(inspect&&live&&layers.thermals)fit([live,inspect])
  },[(inspect as {id?:number}|null)?.id??inspect])
  useEffect(()=>{
    if(lock&&live)pan(prev=>prev.lat===live.lat&&prev.lon===live.lon?prev:{lat:live.lat,lon:live.lon})
  },[lock,live])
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
    if(base){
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
      if(terrain&&raster){
        const {west,north,dx,dy,cols,rows}=terrain
        const [x,y]=xy({lat:north-dy/2,lon:west-dx/2})
        const [right,bottom]=xy({lat:north+(rows-.5)*dy,lon:west+(cols-.5)*dx})
        ctx.drawImage(raster,x,y,right-x,bottom-y)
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
    }
    // At small scales thousands of centres may be in view. Batch the dots
    // on the base canvas and switch to individually scaled rings up close.
    if(layers.thermals&&scale<18){
      ctx.beginPath()
      const radius=Math.max(1.2,Math.min(3.2,scale*.36))
      for(const p of sources){
        const [x,y]=xy(p)
        if(x<-4||x>w+4||y<-4||y>h+4)continue
        ctx.moveTo(x+radius,y);ctx.arc(x,y,radius,0,2*Math.PI)
      }
      ctx.fillStyle='#007d70';ctx.fill()
      ctx.strokeStyle='#ffffffdb';ctx.lineWidth=scale<6?.4:1;ctx.stroke()
    }
  },[base,center,scale,w,h,home,raster,terrain,sources,layers.thermals])

  const front=layers.thermals?frontLine(live?.cells[0],live?.sky).map(p=>xy(p).join(',')).join(' '):''
  const cells=layers.thermals?sources:[]
  const chosen=inspect&&cells.includes(inspect)?inspect:null
  const visible=useMemo(()=>{
    if(!layers.thermals||scale<18)return []
    const margin=pixels(680,scale)+10
    const list:{c:Geo;i:number;x:number;y:number}[]=[]
    sources.forEach((c,i)=>{
      const [x,y]=xy(c)
      if(x>=-margin&&x<w+margin&&y>=-margin&&y<h+margin)list.push({c,i,x,y})
    })
    return list
  },[sources,layers.thermals,center,scale,w,h])
  const closed=points.length>2&&range(points[0],points.at(-1)!)<.01
  const scaleBar=[.05,.1,.2,.5,1,2,5,10,20,50].filter(n=>n*scale<130).at(-1)||.05
  const all=free&&live?[live,...live.cells]:[home,...points,...(live?[live,...live.cells]:[])]
  const [hx,hy]=xy(home)
  return <div className={'mapSurface'+(editing?' drawing':'')} ref={host} data-terrain={!!raster} data-scale={scale} data-dynamic={!!live?.sky?.dynamic} data-sources={cells.length} data-map={base?'regional':'grid'}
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
      if(!d||d.moving)return
      const r=e.currentTarget.getBoundingClientRect(),p=geo(e.clientX-r.left,e.clientY-r.top)
      const nearest=(list:Geo[])=>{
        let best:Geo|null=null,dist=Infinity
        for(const c of list){
          const [x,y]=xy(c),d=Math.hypot(x-e.clientX+r.left,y-e.clientY+r.top)
          if(d<dist){dist=d;best=c}
        }
        return {best,dist}
      }
      if(!editing){
        const {best,dist}=nearest(cells)
        if(best&&dist<=Math.max(12,pixels(outerM,scale))){
          if(inspect===best){follow(false);pan(best);zoom(Math.max(360,scale))}
          else aim(best)
        }else aim(null)
        return
      }
      const {best,dist}=nearest([...cells,home,...points])
      add(best&&dist<14?best:p)
    }}>
    <canvas ref={paper}/>
    <svg className="overflight" role="img" aria-label="Regional task map with simulator thermal positions">
      <defs><radialGradient id="bubble"><stop stopColor="#02e5c3" stopOpacity=".55"/><stop offset="1" stopColor="#04ceb4" stopOpacity=".05"/></radialGradient></defs>
      <g transform={'translate('+hx+','+hy+')'}><circle r="9" fill="white" stroke="#4a6482" strokeWidth="2"/><path d="M-4 5L4 -5" stroke="#4a6482" strokeWidth="4"/><text x="15" y="-7">{home.name}</text></g>
      {front&&<g fill="none" stroke="#087d7b"><title>Moving convergence band</title>
        <polyline points={front} strokeWidth={pixels(860+840*Math.max(0,Math.min(1,live!.alt/live!.sky!.base)),scale)} opacity=".16"/>
        <polyline points={front} strokeDasharray="9 5" strokeWidth="2"/>
      </g>}
      {points.length>1&&<polyline points={points.map(p=>xy(p).join(',')).join(' ')} stroke="#dc552b" strokeDasharray="8 4" strokeWidth="2.5" fill="none"/>}
      {points.map((p,i)=>{
        if(closed&&i===points.length-1)return null
        const [x,y]=xy(p)
        const active=i===next || (i===0&&closed&&next===points.length-1)
        return <circle key={i} cx={x} cy={y} className="taskGate" r={pixels(gateM,scale)} fill="#e4552408" stroke={active?'#ae3113':'#ed794e'} strokeWidth={active?3:1.1}/>
      })}
      {chosen&&live&&<g>
        <line x1={xy(live)[0]} y1={xy(live)[1]} x2={xy(chosen)[0]} y2={xy(chosen)[1]} stroke="#005d55" strokeWidth="2" strokeDasharray="6 4"/>
        <circle cx={xy(chosen)[0]} cy={xy(chosen)[1]} r={Math.max(10,pixels(outerM,scale)+4)} fill="none" stroke="#003632" strokeWidth="2"/>
      </g>}
      {visible.map(({i,x,y,c})=>{
        const state=c as Partial<import('../../shared/sky').Thermal>
        const coreM=state.width??100,outerM=state.width?4*coreM:300
        return <g key={i} className="thermal" transform={'translate('+x+','+y+')'}>
          <title>Thermal {(state.id??i)+1} · {Math.round(coreM)} m core {state.peak?'· '+state.peak.toFixed(1)+' m/s · '+(state.phase!<.23?'Growing':state.phase!>.61?'Fading':'Mature'):''}</title>
          <circle className="thermalEdge" r={pixels(outerM,scale)} fill={state.peak?'#f6b55825':'url(#bubble)'} stroke={state.peak?'#aa651b':'#008a7e'} strokeWidth="1.6" strokeDasharray="4 3"/>
          <circle className="thermalCore" r={pixels(coreM,scale)} fill="#00ac95" fillOpacity={state.peak?Math.min(.92,.18+state.peak*.19):.55} stroke="#007f71" strokeWidth="1.5"/>
          {scale>240&&<g className="radiusLabels">
            <text x="6" y={-pixels(coreM,scale)-5}>{Math.round(coreM)} m</text>
            <text x="6" y={-pixels(outerM,scale)-5}>{Math.round(outerM)} m</text>
          </g>}
          <circle r="6.2" fill="#006d63" stroke="white" strokeWidth="1.4"/>
          <path d="M-3 1L0 -3L3 1M0 -3V4" fill="none" stroke="white" strokeWidth="1.5"/>
          {(scale>44||(free?labels.includes(i):i<7)||sources[i]===chosen)&&<text x="10" y="-9">{state.peak?state.peak.toFixed(1)+' m/s':'T'+(i+1)}</text>}</g>
      })}
      {layers.trail&&trail.map((p,i)=>{
        if(!i||range(p,trail[i-1])>.6)return null
        const [x,y]=xy(p),[a,b]=xy(trail[i-1])
        return <line key={i} x1={a} y1={b} x2={x} y2={y} stroke={p.te>.3?'#009564':p.te<-.3?'#dd8d13':'#687d95'} strokeWidth="3" strokeLinecap="round"/>
      })}
      {points.map((p,i)=>{
        if(closed&&i===points.length-1)return null
        const [x,y]=xy(p)
        const pair=closed&&i===0, offset=visible.some(({c})=>range(c,p)<.05)
        return <g key={i} transform={'translate('+x+','+y+')'}>
          <g transform={offset?'translate(-19,17)':''}><rect x={pair?-16:-10} y="-10" width={pair?32:20} height="20" rx="10" fill={next===i||(pair&&next===points.length-1)?'#132e44':'#dc552b'}/>
            <text className="turnNum" y="4" textAnchor="middle">{pair?'1/'+points.length:i+1}</text></g></g>
      })}
      {live&&<g transform={'translate('+xy(live).join(',')+') rotate('+live.track+')'}><path d="M0 -17L-12 12L0 7L12 12Z" fill="#0d2e50" stroke="white" strokeWidth="2.5"/></g>}
    </svg>
    {chosen&&live&&!editing&&<button className={'thermalReadout'+(next>=0?' aboveLeg':'')} onClick={()=>aim(null)}>
      T{((chosen as {id?:number}).id??cells.indexOf(chosen))+1} · {Math.round(range(live,chosen)*1000)} m · {Math.round(bearing(live,chosen))%360}°T · {live.active?'Assist on':'Markers only'} ×
    </button>}
    <div className="mapTools">
      <button title="Zoom in" onClick={()=>zoom(clamp(scale*1.6))}><Plus/></button>
      <button title="Zoom out" onClick={()=>zoom(clamp(scale/1.6))}><Minus/></button>
      <button title={free?"Fit practice area":"Fit region and route"} onClick={()=>{aim(null);fit(all)}}><Scan/></button>
      <button title="Follow aircraft" disabled={!live} aria-pressed={lock} onClick={()=>{follow(!lock);if(!lock)zoom(clamp((Math.min(w,h)-120)/20))}}><LocateFixed/></button>
    </div>
    <div className="mapScale"><b style={{width:scaleBar*scale}}/>{scaleBar<1?scaleBar*1000+' m':scaleBar+' km'}</div>
    <div className="mapCredit">{base?'XCSoar · © OpenStreetMap contributors':'Local grid'} · N ↑</div>
  </div>
}
