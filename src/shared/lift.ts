export type Terrain = {
  cols:number; rows:number; samples:Int16Array; west:number; north:number; dx:number; dy:number
}
export type Wind = {speed:number; from:number; stable:boolean|null}
export type Layers = {thermals:boolean; ridge:boolean; wave:boolean; trail:boolean}
export const coreM=100, outerM=300, gateM=500
export const pixels=(metres:number,scale:number)=>metres*scale/1000
export function windAt(speed:number,from:number,z:number[],temps:number[],alt:number):Wind|null{
  if(!Number.isFinite(speed)||speed<0||speed>150||!Number.isFinite(from)||from<0||from>360)return null
  const i=Array.isArray(z)?z.findIndex((v,j)=>j>0 && z[j-1]<=alt && v>=alt):-1
  let stable=null
  if(i>0 && Array.isArray(temps) && z[i]-z[i-1]>100 &&
     [temps[i-1],temps[i]].every(t=>Number.isFinite(t)&&Math.abs(t)<100)){
    // A coarse dry stability screen for a training overlay, not a forecast.
    stable=(temps[i-1]-temps[i])*1000/(z[i]-z[i-1])<8
  }
  return {speed,from:from%360,stable}
}
export const ridgeEnabled=(wind?:Wind|null)=>!!wind&&wind.speed>=3
export const waveEnabled=(wind?:Wind|null)=>!!wind&&wind.speed>=10&&wind.stable===true

// One pixel per elevation sample. No estimate is a simulator force or an
// assertion that lift exists at the current height. Screen for exposed slopes
// and broad zones downwind of prominent crests with a stable flow.
export function terrainOverlay(t:Terrain,wind:Wind|null,layers:Layers){
  const {cols,rows,samples}=t
  const rgba=new Uint8ClampedArray(samples.length*4)
  const east=111195*t.dx*Math.cos((t.north+t.dy*rows/2)*Math.PI/180), south=-111195*t.dy
  const direction=(wind?.from||0)*Math.PI/180
  const dx=-Math.sin(direction)/east, dy=Math.cos(direction)/south
  const step=(m:number)=>Math.round(dx*m)+cols*Math.round(dy*m)
  const up=step(-700),down=step(700),before=step(-2400),after=step(2400)
  const ridge=layers.ridge&&ridgeEnabled(wind),wave=layers.wave&&waveEnabled(wind)
  const speed=wind?.speed||0
  const margin=Math.ceil(2500/Math.min(east,south))+1
  const lee=new Uint8Array(samples.length)
  const edges=new Uint8Array(samples.length)
  if(ridge||wave){
    for(let y=margin;y<rows-margin;y++)for(let x=margin;x<cols-margin;x++){
      const i=y*cols+x,z=samples[i]
      if(z<0)continue
      const rise=samples[i+down]-samples[i+up]
      if(ridge && samples[i+down]>=0 && samples[i+up]>=0 && rise>50)
        edges[i]=Math.min(175,(rise-50)*speed*.068)
      if(!wave||samples[i+before]<0||samples[i+after]<0||
         z<samples[i+up]||z<samples[i+down])continue
      const relief=z-Math.max(samples[i+before],samples[i+after])
      if(relief<240)continue
      // A shaded lee search area, not a claim about individual wave phase.
      for(let m=2000;m<=8000;m+=175){
        const xx=x+Math.round(dx*m),yy=y+Math.round(dy*m)
        if(xx<0||xx>=cols||yy<0||yy>=rows)break
        const j=yy*cols+xx
        if(samples[j]>z)break
        const alpha=Math.min(135,relief*.19)*(1-Math.abs(m-5000)/3600)
        lee[j]=Math.max(lee[j],alpha)
      }
    }
  }
  for(let i=cols+1;i<samples.length-cols-1;i++){
    if(i%cols===0||i%cols===cols-1||samples[i]<0)continue
    const k=i*4
    if(edges[i]>0){
      rgba.set([21,118,219,edges[i]],k)
    }else if(lee[i]){
      rgba.set([139,69,205,lee[i]],k)
    }else{
      const shadow=(Math.max(0,samples[i-1])-Math.max(0,samples[i+1]))/east+
        (Math.max(0,samples[i-cols])-Math.max(0,samples[i+cols]))/south
      if(shadow>0){
        rgba[k]=55;rgba[k+1]=81;rgba[k+2]=80;rgba[k+3]=Math.min(83,shadow*72)
      }else if(shadow<0){
        rgba[k]=rgba[k+1]=rgba[k+2]=255;rgba[k+3]=Math.min(145,-shadow*110)
      }
    }
  }
  return rgba
}
