// Manual lab tool. Only invoke with explicit permission to replace the current flight.
import { setTimeout as wait } from 'node:timers/promises'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
const address = 'http://127.0.0.1:8086/api/v3/'
const ask = ['ask','park'].includes(process.argv[2])
const aircraft = ask?'Aircraft/Laminar Research/Schleicher ASK 21/ASK21.acf':'Aircraft/Soaring Lab/JS3/JS3.acf'
async function api(url, method = 'GET', payload) {
  const response = await fetch(address + url, {
    method,
    signal: AbortSignal.timeout(120000),
    redirect: 'error',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  const txt = await response.text()
  if (!response.ok) throw Error(response.status + ' ' + txt)
  return txt ? JSON.parse(txt)?.data : null
}
async function find(type, name) {
  const results = await api(type + '?' + new URLSearchParams({ 'filter[name]': name }))
  const id = results.find((item) => item.name === name)?.id
  if (id === undefined) throw Error(name + ' unavailable')
  return id
}
async function command(name) {
  const id = await find('commands', 'sim/' + name)
  await api('command/' + id + '/activate', 'POST', { duration: 0 })
}
async function value(name, data) {
  const id = await find('datarefs', 'sim/' + name)
  return data === undefined
    ? api('datarefs/' + id + '/value')
    : api('datarefs/' + id + '/value', 'PATCH', { data })
}
async function check() {
  const acf = Buffer.from(await value('aircraft/view/acf_relative_path'), 'base64')
    .toString()
    .split('\0')[0]
  if (aircraft !== acf.replaceAll('\\', '/')) throw Error('Not the installed JS3')
}
const mode = ask?'load':process.argv[2]
if (!['load', 'glide', 'photos', 'brakes', 'status', 'trial', 'reload'].includes(mode))
  throw Error('Unknown test mode')
if (mode === 'load') {
  await api('flight', 'POST', {
    data: {
      aircraft: { path: aircraft },
      lle_air_start: {
        latitude: -34.6,
        longitude: 138.8,
        elevation_in_meters: 2100,
        heading_true: process.argv[6]==='reverse'?278:98,
        speed_in_meters_per_second: ask?39.1:Number(process.argv[4]||33),
        pitch_in_degrees: ask?-.9:Number(process.argv[5]||1.5),
      },
      time_enum: 'day',
      weight: {
        payload_weight_in_kilograms: [ask?107.394:80, 0, 0, 0, 0, 0, 0, 0, 0],
        fueltank_weight_in_kilograms: Array(9).fill(0),
        jettisonable_weight_in_kilograms: 0,
      },
      weather: {
        definition: 'vfr_few_clouds',
        vertical_speed_in_thermal_in_feet_per_minute: 0,
        wave_height_in_meters: 0,
        wave_direction_in_degrees: 0,
        terrain_state: 'dry',
        variation_across_region_percentage: 0,
        evolution_over_time_enum: 'static',
      },
    },
  })
  await wait(600)
}
await check()
if (mode === 'reload') {
  await command('operation/reload_aircraft_no_art')
  await wait(2500)
  await check()
}
if (mode === 'trial') {
  await command('operation/reset_flight')
  await wait(1700)
  await check()
}
if (mode === 'photos') {
  await command('operation/pause_on')
  for (const view of ['circle', '3d_cockpit_cmnd_look']) {
    await command('view/' + view)
    await wait(1400)
    await command('operation/screenshot')
    await wait(800)
  }
}
if (['brakes', 'load', 'glide', 'trial'].includes(mode)) {
  await command('operation/pause_on')
  await value('cockpit2/controls/speedbrake_ratio', 0)
  if(!ask)await value('cockpit2/controls/flap_handle_request_ratio', 0.4)
  if (process.argv[3]) await value('cockpit2/controls/elevator_trim', +process.argv[3])
  await wait(500)
}
for (const name of [
  'time/paused',
  'cockpit2/controls/speedbrake_ratio',
  'cockpit2/controls/flap_handle_request_ratio',
  'flightmodel/weight/m_total',
  'flightmodel/position/phi',
  'flightmodel/position/theta',
  'flightmodel/position/indicated_airspeed',
])
  console.log(name, await value(name))
if (mode === 'glide' || mode === 'trial'|| process.argv[2]==='ask') {
  const capture = spawn(process.execPath, ['aircraft/flight/record.mjs', ask?'100':'24'], { stdio: 'inherit' })
  const done = once(capture, 'exit')
  try {
    await command('operation/pause_off')
    if(ask){
      for(let i=0;i<3;i++){
        await wait(350)
        await value('cockpit2/controls/wheel_brake_ratio',0)
        await value('cockpit2/controls/speedbrake_ratio',0)
        await command('flight_controls/speed_brakes_up_all')
      }
    }
    await wait(4000)
    await command('view/3d_cockpit_cmnd_look')
    await wait(350)
    await value('graphics/view/pilots_head_the', -18)
    await wait(600)
    await command('operation/screenshot')
    await wait(4500)
    await command('operation/screenshot')
    const [code] = await done
    process.exitCode = code
  } finally {
    await command('operation/pause_on')
  }
}
