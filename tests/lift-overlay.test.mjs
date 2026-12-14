import {test} from 'node:test'
import assert from 'node:assert/strict'
import {terrainOverlay,windAt,waveEnabled,ridgeEnabled,pixels,coreM,outerM,gateM} from '../src/shared/lift.ts'
import {readFileSync} from 'node:fs'

import {regionalCells} from '../src/shared/region.ts'
import {range} from '../src/shared/task.ts'
test('regional field follows the plugin version, independent of turnpoints',()=>{
  const anchors=Array(7).fill({lat:0,lon:0})
  assert.deepEqual(regionalCells(anchors,0),[])
  assert.deepEqual(regionalCells(anchors,2),[])
  assert.deepEqual(regionalCells(anchors.slice(1),1),[])
  const cells=regionalCells(anchors,1)
  assert.equal(cells.length,8044)
  // Same negative tile indices as the native diversion flight test.
  for(const [east,north] of [[-2735,-2128],[-30,-2251]]){
    assert.ok(cells.some(c=>Math.abs(c.lon*111195-east)<.001&&Math.abs(c.lat*111195-north)<.001))
  }
  assert.ok(cells.every(p=>range(p,anchors[0])>1.09&&range(p,anchors[0])<=160.01))
  const extra=cells[3000]
  const moved=regionalCells([...anchors.slice(0,6),extra],1)
  assert.ok(moved.every(p=>range(p,extra)>1.09))
  assert.ok(moved.length<cells.length)
})
test('practice lift covers all quadrants around a runway without an active task',()=>{
  for(const home of [{lat:-34.945,lon:138.531},{lat:45.738,lon:7.37}]){
    const cells=regionalCells(Array(7).fill(home),1).filter(p=>range(p,home)<10)
    assert.ok(cells.length>20)
    for(const dx of [-1,1])for(const dy of [-1,1]){
      assert.ok(cells.some(p=>(p.lon-home.lon)*dx>0&&(p.lat-home.lat)*dy>0))
    }
  }
})
const layers={ridge:true,wave:true,thermals:true,trail:true}
const wind={speed:14,from:270,stable:true}
const grid={west:0,north:.1,dx:.0025,dy:-.0025,cols:161,rows:80,samples:new Int16Array(161*80)}
for(let i=0;i<grid.samples.length;i++)grid.samples[i]=Math.max(0,1200-120*Math.abs(i%161-80))
function shade(flow,options=layers) {
  const image=terrainOverlay(grid,flow,options)
  return x=>Array.from(image.subarray((161*40+x)*4,(161*40+x)*4+4))
}
test('radii use the field geometry without a minimum pixel size',()=>{
  const source=readFileSync('aircraft/lift/cell.h','utf8')
  assert.match(source,/center.x\)\/100/)
  assert.match(source,/x\*x\+z\*z >= 9/)
  assert.equal(coreM,100);assert.equal(outerM,300);assert.equal(gateM,500)
  for(const scale of [2.5,5,12,100,720]){
    assert.equal(pixels(coreM,scale),scale/10)
    assert.equal(pixels(outerM,scale),scale*3/10)
    assert.equal(pixels(gateM,scale),scale/2)
  }
})
test('calm, absent and invalid winds cannot produce potential',()=>{
  for(const w of [null,{...wind,speed:0},windAt(-1,270,[],[],1500),windAt(9,NaN,[],[],1500)]){
    assert.equal(ridgeEnabled(w),false);assert.equal(waveEnabled(w),false)
    assert.deepEqual(shade(w)(98),[0,0,0,0])
  }
})
test('slope shading follows the wind, lee areas reverse when flow reverses',()=>{
  const west=shade(wind),east=shade({...wind,from:90})
  assert.deepEqual(west(75).slice(0,3),[21,118,219])
  assert.deepEqual(east(85).slice(0,3),[21,118,219])
  assert.deepEqual(west(98).slice(0,3),[139,69,205])
  assert.deepEqual(east(62).slice(0,3),[139,69,205])
  assert.equal(west(62)[3],0);assert.equal(east(98)[3],0)
  assert.deepEqual(shade(wind,{...layers,wave:false})(98),[0,0,0,0])
  assert.notDeepEqual(shade(wind,{...layers,ridge:false})(75),west(75))
})
test('unknown or unstable profiles suppress wave shading',()=>{
  assert.equal(waveEnabled(windAt(14,270,[0,1000],[20,14],650)),true)
  for(const profile of [[],[20,9],[20,NaN]]){
    const w=windAt(14,270,[0,1000],profile,650)
    assert.equal(waveEnabled(w),false)
    assert.equal(shade(w)(98)[3],0)
  }
  assert.equal(waveEnabled(windAt(4,270,[0,1000],[20,16],650)),false)
  assert.equal(waveEnabled(windAt(14,270,[0,1000],[20,16],1800)),false)
})
