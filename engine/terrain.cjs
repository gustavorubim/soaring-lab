// Decode only checksum-verified, local XCSoar maps off the Electron UI thread.
const { workerData, parentPort } = require('node:worker_threads')
const { join } = require('node:path')
const { execFileSync } = require('node:child_process')

async function decode({site,python,packaged}) {
  const output=execFileSync(python,['-I',join(__dirname,'region.py'),site,'--terrain'],
    {windowsHide:true,timeout:30000,maxBuffer:12*1024*1024})
  if(!output.length)return null
  const end=output.indexOf(10)
  const [dx,rx,ry,dy,west,north,lat,lon]=JSON.parse(output.subarray(0,end).toString())
  if(rx||ry||!(dx>0&&dy<0))throw Error('Unsupported terrain alignment')
  const start=output.indexOf('jp2c',end)
  if(start<0)throw Error('No terrain codestream')
  const data=output.subarray(start+4)
  const init=packaged?require('./openjpegwasm_decode.js'):require('@cornerstonejs/codec-openjpeg/decodewasmjs')
  const codec=await init({print:()=>{},printErr:()=>{}})
  const decoder=new codec.J2KDecoder()
  try {
    decoder.getEncodedBuffer(data.length).set(data)
    decoder.decode()
    const {width,height,bitsPerSample,isSigned,componentCount}=decoder.getFrameInfo()
    if(bitsPerSample!==16 || !isSigned || componentCount!==1)throw Error('Unexpected terrain format')
    const v=decoder.getDecodedBuffer()
    const input=new Int16Array(v.buffer,v.byteOffset,v.byteLength/2)
    const x0=Math.max(0,Math.floor((lon-1.8-west)/dx))
    const y0=Math.max(0,Math.floor((lat+1.25-north)/dy))
    const cols=Math.min(width,Math.ceil((lon+1.8-west)/dx))-x0
    const rows=Math.min(height,Math.ceil((lat-1.25-north)/dy))-y0
    const samples=new Int16Array(cols*rows)
    for(let y=0;y<rows;y++){
      const first=(y+y0)*width+x0
      samples.set(input.subarray(first,first+cols),y*cols)
    }
    return {cols,rows,samples,dx,dy,west:west+x0*dx,north:north+y0*dy}
  } finally {decoder.delete()}
}
if(parentPort)decode(workerData).then(data=>parentPort.postMessage(data,data?[data.samples.buffer]:[]))
module.exports=decode
