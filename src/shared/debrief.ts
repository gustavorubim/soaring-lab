import {range,bearing} from './task.ts'
export type Fix={time:number;lat:number;lon:number;alt:number;ias:number;te:number;bank:number;mass:number;track:number;kw:number}
export type Trace={name:string;rows:Fix[]}
export const keys=['time','lat','lon','alt','ias','te','bank','mass','track','kw'] as const
export function validFix(row:Fix){
  return !!row&&keys.every(k=>Number.isFinite(row[k]))&&Math.abs(row.lat)<=90&&Math.abs(row.lon)<=180&&
    row.ias>=0&&row.ias<600&&Math.abs(row.bank)<=180&&Math.abs(row.alt)<30000&&Math.abs(row.te)<150&&
    row.mass>=200&&row.mass<1000&&row.time>=0&&Math.abs(row.track)<=360&&row.kw>=0&&row.kw<200
}
export function parseFlight(input:string){
  if(input.length>5000000)throw Error('Choose a flight under 5 MB.')
  const [header,...lines]=input.trim().split(/\r?\n/)
  if(header!==keys.join(',')||!lines.length||lines.length>30000)throw Error('Choose a JS3 flight CSV with up to 30,000 points.')
  const rows:Fix[]=[]
  for(const line of lines){
    const items=line.split(',')
    const row=Object.fromEntries(keys.map((k,i)=>[k,Number(items[i])])) as Fix
    if(items.length!==keys.length||items.some(x=>!x.trim())||!validFix(row)||rows.length&&row.time<=rows.at(-1)!.time)
      throw Error('Invalid or out-of-order sample at row '+(rows.length+2))
    rows.push(row)
  }
  return rows
}
export function csv(rows:Fix[]){
  return [keys.join(','),...rows.map(row=>keys.map(k=>row[k]).join(','))].join('\n')+'\n'
}
export function speedToFly(mass:number,mc:number){
  // Optimize still-air cruise time plus the time needed to regain lost height
  // over the supported 100-160 km/h range of the XCSoar 398 kg reference.
  const scale=Math.sqrt(mass/398)
  let best=0,cost=Infinity
  for(let v=100;v<=160;v++){
    const d=(v-130)/30
    const sink=.72+.285*d+.115*d*d
    const time=(mc+sink*scale)/(v*scale)
    if(time<cost){cost=time;best=v}
  }
  return Math.round(best*scale)
}
export function analyze(rows:Fix[]){
  let distance=0,climb=0,seconds=0,circling=0,thermalGain=0,thermalTime=0,best20=-Infinity
  let first=0,avgSum=0,avgSec=0
  const turns:{start:number;end:number;duration:number;gain:number;ms:number;offset:number;toward:number}[]=[]
  let start=-1,angle=0
  for(let i=1;i<rows.length;i++){
    const p=rows[i-1],q=rows[i],dt=q.time-p.time,km=range(p,q)
    if(dt>8||km>dt*.17+.05){start=-1;angle=0;first=i;avgSum=avgSec=0;continue}
    distance+=km;seconds+=dt
    if(q.kw>.3||p.kw>.3||q.ias<50){start=-1;angle=0;first=i;avgSum=avgSec=0;continue}
    climb+=Math.max(0,q.alt-p.alt)
    avgSum+=q.te*dt;avgSec+=dt
    while(first<i-1&&q.time-rows[first+1].time>=20){
      const removed=rows[first+1].time-rows[first].time
      avgSum-=rows[first+1].te*removed;avgSec-=removed;first++
    }
    if(avgSec>=20)best20=Math.max(best20,(avgSum-rows[first+1].te*(avgSec-20))/20)
    if(Math.abs(q.bank)<13||p.bank*q.bank<0){start=-1;angle=0;continue}
    if(start<0)start=i-1
    circling+=dt;angle+=((q.track-p.track+540)%360)-180
    if(Math.abs(angle)<345)continue
    const lap=rows.slice(start,i+1),duration=q.time-rows[start].time
    if(duration>=9&&duration<=115){
      const gain=q.alt-rows[start].alt
      const avg=lap.reduce((n,r)=>n+r.te,0)/lap.length
      const centre=(weighted:boolean)=>{
        let lat=0,lon=0,total=0
        for(const r of lap){
          const weight=weighted?Math.max(.05,r.te-avg+.08):1
          lat+=r.lat*weight;lon+=r.lon*weight;total+=weight
        }
        return {lat:lat/total,lon:lon/total}
      }
      const middle=centre(false),strong=centre(true)
      turns.push({start,end:i,duration,gain,ms:gain/duration,offset:range(middle,strong)*1000,toward:bearing(middle,strong)})
      thermalGain+=gain;thermalTime+=duration
    }
    start=i;angle=0
  }
  return {distance,climb,seconds,circling,turns,mean:thermalTime?thermalGain/thermalTime:0,
    gain:thermalGain,best20:Number.isFinite(best20)?best20:null}
}
export function pointAt(rows:Fix[],t:number){
  if(!rows.length)return 0
  let low=0,high=rows.length-1
  while(low<high){
    const mid=Math.ceil((low+high)/2)
    if(rows[mid].time-rows[0].time<=t)low=mid
    else high=mid-1
  }
  return low
}
