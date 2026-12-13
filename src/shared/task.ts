export type Geo={lat:number;lon:number}
export type Turn=Geo & {name:string}
export type Region={places:[number,number,number,string][];shapes:[number,number[]][]}
export const sites={
  YPAD:{name:'Adelaide',lat:-34.945,lon:138.531,air:{lat:-34.6,lon:138.8}},
  LIMW:{name:'Aosta',lat:45.738,lon:7.37,air:{lat:45.738,lon:7.37}}
}
const rad=Math.PI/180
export function range(a:Geo,b:Geo){
  const dlat=(b.lat-a.lat)*rad,dlon=(b.lon-a.lon)*rad
  const h=Math.sin(dlat/2)**2+Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin(dlon/2)**2
  return 12742*Math.asin(Math.sqrt(Math.min(1,h)))
}
export function bearing(a:Geo,b:Geo){
  const d=(b.lon-a.lon)*rad
  return (360+Math.atan2(Math.sin(d)*Math.cos(b.lat*rad),
    Math.cos(a.lat*rad)*Math.sin(b.lat*rad)-Math.sin(a.lat*rad)*Math.cos(b.lat*rad)*Math.cos(d))/rad)%360
}
export function routeLength(points:Geo[]){
  return points.slice(1).reduce((sum,p,i)=>sum+range(points[i],p),0)
}
export function validate(points:Turn[]){
  if(!Array.isArray(points)||points.length<2||points.length>10)throw Error('Choose 2–10 points.')
  for(const [i,p] of points.entries()){
    if(!Number.isFinite(p?.lat)||!Number.isFinite(p?.lon)||Math.abs(p.lat)>90||Math.abs(p.lon)>180||
       typeof p.name!=='string'||!p.name.trim()||p.name.length>36||/[\x00-\x1f]/.test(p.name))
      throw Error('Check the name and location of point '+(i+1)+'.')
    if(i && range(points[i-1],p)<1.01)throw Error('Separate consecutive points by more than 1 km.')
  }
}
export function taskXML(points:Turn[]){
  validate(points)
  const safe=(s:string)=>s.trim().replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;')
  return '<Task type="RT" task_scored="0">\n'+points.map((p,i)=>
    '  <Point type="'+(i===0?'Start':i===points.length-1?'Finish':'Turn')+'">\n'+
    '    <Waypoint name="'+safe(p.name)+'"><Location longitude="'+p.lon.toFixed(6)+'" latitude="'+p.lat.toFixed(6)+'"/></Waypoint>\n'+
    '    <ObservationZone type="Cylinder" radius="500"/>\n  </Point>').join('\n')+'\n</Task>\n'
}
