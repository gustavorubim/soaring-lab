import type {Geo} from './task'

// Match the versioned SoaringLift field in aircraft/lift/region.h.
// Every location depends only on simulator placement, never on a task or zoom.
export const pitch=2850
export function regionalCells(cells:Geo[],version:number):Geo[]{
  const origin=cells[0]
  if(version!==1||cells.length!==7||!cells.every(c=>Number.isFinite(c.lat)&&Number.isFinite(c.lon))||
      Math.abs(origin.lat)>80)return []
  const north=111195,east=north*Math.cos(origin.lat*Math.PI/180)
  const anchors=cells.map(p=>[(p.lon-origin.lon)*east,(p.lat-origin.lat)*north])
  const result:Geo[]=[]
  for(let y=-56;y<=56;y++)for(let x=-56;x<=56;x++){
    let code=Math.imul(x,0x9e3779b1)^Math.imul(y,0x85ebca77)^0x64d28c35
    code=Math.imul(code^(code>>>16),0x7feb352d)
    code=Math.imul(code^(code>>>15),0x846ca68b)
    code=(code^(code>>>16))>>>0
    if((code>>>28)<3)continue
    const e=x*pitch+code%1801-900,n=y*pitch+(code>>>12)%1801-900
    if(Math.hypot(e,n)>160000||anchors.some(([a,b])=>Math.hypot(e-a,n-b)<1100))continue
    const lon=origin.lon+e/east
    if(Math.abs(lon)<=180)result.push({lat:origin.lat+n/north,lon})
  }
  // Number diversion points from the centre outward. Their IDs stay fixed
  // while the aircraft moves or the pilot changes the route.
  const radius=(p:Geo)=>((p.lon-origin.lon)*east)**2+((p.lat-origin.lat)*north)**2
  return result.sort((a,b)=>radius(a)-radius(b))
}
