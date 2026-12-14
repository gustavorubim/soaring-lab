import type { Geo } from './task'

export const limits={peak:[5,50],base:[600,5500],period:[360,1800],gust:[0,100],seed:[1,9999],
  wind:[0,40],from:[0,359],hints:[0,2],wave:[0,1],cover:[0,75],terrain:[0,100],front:[0,100]} as const
export type Day={ [K in keyof typeof limits]:number }
export type Sky=Day & {surface?:number[];rotor_ms:number;front_ms:number;heat:number;lee_ms:number;elapsed:number;updraft:number;roll_nm:number;dynamic:number}
export const presets:Record<string,Day>={
  'Club day':{peak:26,base:2700,period:900,gust:25,seed:41,wind:8,from:270,hints:0,wave:0,cover:35,terrain:80,front:0},
  'Blue thermals':{peak:22,base:2550,period:720,gust:15,seed:142,wind:5,from:155,hints:1,wave:0,cover:0,terrain:100,front:0},
  'Cloud streets':{peak:40,base:3200,period:1260,gust:50,seed:18,wind:17,from:315,hints:0,wave:0,cover:50,terrain:65,front:0},
  'Alpine wind':{peak:18,base:3900,period:600,gust:42,seed:71,wind:24,from:285,hints:0,wave:1,cover:24,terrain:100,front:0},
  'Coastal front':{peak:21,base:2800,period:1140,gust:28,seed:34,wind:12,from:245,hints:0,wave:0,cover:28,terrain:100,front:85}
}
export const fields=Object.keys(limits) as (keyof Day)[]
export function validDay(d:Day){
  return !!d && fields.every(k=>Number.isInteger(d[k])&&d[k]>=limits[k][0]&&d[k]<=limits[k][1])
}
export function loadDay(text:string):Day{
  if(text.length>4096)throw Error('Choose a small Soaring Lab weather file.')
  const recipe=JSON.parse(text)
  if(recipe?.format!=='SoaringLab.weather.1'||!validDay(recipe.day))throw Error('Invalid weather settings.')
  return Object.fromEntries(fields.map(k=>[k,recipe.day[k]])) as Day
}
export const saveDay=(day:Day)=>JSON.stringify({format:'SoaringLab.weather.1',day},null,2)
export function windProfile(d:Day,levels:number[]){
  if(!validDay(d)||!Array.isArray(levels)||levels.length!==13||!levels.every(Number.isFinite))throw Error('Invalid weather profile')
  const fraction=levels.map(z=>Math.min(1,Math.max(0,z/d.base)))
  return {
    wind_speed_msc:fraction.map(t=>.514444*d.wind*(.65+.35*t)),
    wind_direction_degt:fraction.map(t=>(d.from-12*(1-t)+360)%360),
    turbulence:fraction.map(t=>d.gust*.009*(1-.68*t)),
    cloud_type:[2,0,0],cloud_coverage_percent:[d.cover/100,0,0],
    cloud_base_msl_m:[d.base,7000,9500], cloud_tops_msl_m:[d.base+250+d.cover*11,7400,9900]
  }
}
export const blind=(s?:Sky|null)=>!!s && (s.hints===2 || (s.hints===1&&s.elapsed>=90))
const smooth=(x:number)=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)}
const round=(x:number)=>Math.sign(x)*Math.round(Math.abs(x))
export function frontLine(origin:Geo|undefined,s?:Sky|null):Geo[]{
  if(!origin||!s?.dynamic||!s.front||blind(s))return []
  const a=s.from*Math.PI/180,sin=Math.sin(a),cos=Math.cos(a)
  const east=111195*Math.max(.001,Math.cos(origin.lat*Math.PI/180))
  return Array.from({length:321},(_,i)=>{
    const cross=(i-160)*500
    const travel=Math.min(4,.145*s.wind)*s.elapsed+210*Math.sin(cross/1500+s.seed)
    return {lat:origin.lat-(travel*cos+cross*sin)/111195,lon:origin.lon+(cross*cos-travel*sin)/east}
  })
}
export type Thermal=Geo & {width:number;peak:number;phase:number;id:number}
// Mirror aircraft/lift/atmosphere.h, including signed rounding and 32-bit wrap.
export function evolve(points:Geo[],s:Sky,alt:number):Thermal[]{
  if(!points.length||blind(s))return []
  const origin=points[0],north=111195,east=north*Math.cos(origin.lat*Math.PI/180)
  const a=-Math.sin(s.from*Math.PI/180),b=-Math.cos(s.from*Math.PI/180)
  const level=Math.max(0,Math.min(1,alt/s.base)),speed=s.wind*.514444
  const vertical=smooth((s.base-alt)/180)*(.7+.3*Math.sin(level*Math.PI))
  const local=new Map<string,number>()
  const surface=s.surface||[]
  for(let i=0;i+2<surface.length;i+=3)local.set(surface[i]+','+surface[i+1],surface[i+2])
  const out:Thermal[]=[]
  points.forEach((p,id)=>{
    const e=(p.lon-origin.lon)*east,n=(p.lat-origin.lat)*north
    let h=Math.imul(round(e),0x9e3779b1)^Math.imul(round(n),0x85ebca77)^s.seed
    h=Math.imul(h^(h>>>16),0x7feb352d)
    h=Math.imul(h^(h>>>15),0x846ca68b)
    h=(h^(h>>>16))>>>0
    const phase=(s.elapsed/(s.period*(.8+.4*((h>>>16)&255)/255))+(id===0?.38:(h&65535)/65536))%1
    const growth=smooth(phase/.23)*smooth((.93-phase)/.32)
    const shift=Math.min(1550,speed*s.period*.25)*(phase-.38)+Math.min(600,speed*55)*(level-.72)
    const band=.5+.5*Math.cos((e*b-n*a)/1450+s.seed)
    const strength=(.80+.44*(h>>>24)/255)*(1-Math.min(.48,speed*.045)*band)
    const width=65+70*((h>>>8)&255)/255+35*level
    const peak=s.peak*.1*strength*growth*vertical*(s.heat??1)*(local.get(round(e)+','+round(n))??1)
    if(peak>=.08)out.push({lat:p.lat+shift*b/north,lon:p.lon+shift*a/east,width,peak,phase,id})
  })
  return out
}
