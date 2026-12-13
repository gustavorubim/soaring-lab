import {test} from 'node:test'
import assert from 'node:assert/strict'
import {range, bearing, routeLength, taskXML, validate} from '../src/shared/task.ts'
const start={lat:-34.6,lon:138.8,name:'Adelaide & "East"'}
const turn={...start,lat:-34.55,name:'Turn <1>'}
test('task distances and true bearing include the return leg',()=>{
  assert.ok(Math.abs(range(start,turn)-5.5597)<.001)
  assert.equal(bearing(start,turn),0)
  assert.equal(bearing(turn,start),180)
  assert.equal(routeLength([start,turn,start]),range(start,turn)*2)
})
test('XCSoar racing task contains coordinates, cylinders and escaped names',()=>{
  const xml=taskXML([start,turn,start])
  assert.match(xml,/Adelaide &amp; &quot;East&quot;/)
  assert.match(xml,/Turn &lt;1&gt;/)
  assert.match(xml,/latitude="-34.600000"/)
  assert.equal(xml.match(/radius="500"/g).length,3)
  assert.deepEqual([...xml.matchAll(/Point type="(.*?)"/g)].map(m=>m[1]),['Start','Turn','Finish'])
})
test('reject invalid coordinates, overlapping gates and unsafe XML',()=>{
  for(const route of [[start],[turn,turn],[start,{...turn,lat:NaN}],[start,{...turn,lon:200}],
                      [start,{...turn,name:'\u0001'}],Array(11).fill(start)])assert.throws(()=>validate(route))
})
