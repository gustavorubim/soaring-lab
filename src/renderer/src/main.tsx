import { useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Box,
  ChartNoAxesCombined,
  RotateCcw,
  FolderOpen,
  ArrowDownToLine,
  Play,
  Pause,
  ArrowRight,
  Move3d,
  PanelTop,
  Expand,
  Minimize,
  SkipBack,
  X,
  BookOpen,
  PlaneTakeoff,
  RefreshCw,
} from 'lucide-react'
import { Updates } from './Updates'
import { FlightLab } from './FlightLab'
import { Training } from './Training'
import { Flag } from 'lucide-react'
import { Planner } from './Planner'
import { Map as MapIcon } from 'lucide-react'
import { Model, type View } from './Model'
import type { Flight } from '../../shared/types'
import './style.css'

function Header({
  replay,
  change,
  guide,
  updates,
}: {
  replay: string
  change: (value: string) => void
  guide: () => void
  updates: () => void
}) {
  const [status, update] = useState('Open XCSoar')
  useEffect(() => {
    const timer = setInterval(() => window.lab.xcsoar(false).then(update), 1200)
    return () => clearInterval(timer)
  }, [])
  return (
    <header>
      <div className="brand">
        <svg width="49" height="34" viewBox="0 0 56 36" fill="currentColor">
          <path d="M0 12L22 16L46 1L28 21L19 22Z" />
          <path fill="#ec633d" d="M22 25L55 7L28 28L21 31L13 23Z" />
        </svg>
        Soaring Lab
      </div>
      <nav>
        <button className={replay==='hangar' ? 'active' : ''} onClick={() => change('hangar')}>
          <Box />
          Hangar
        </button>
        <button id="lab" className={replay==='lab' ? 'active' : ''} onClick={() => change('lab')}>
          <PlaneTakeoff /> Flight lab
        </button>
        <button id="planner" className={replay==='planner' ? 'active' : ''} onClick={()=>change('planner')}>
          <MapIcon /> Planner
        </button>
        <button id="training" className={replay==='training'?'active':''} onClick={()=>change('training')}><Flag/>Training</button>
        <button id="replay" className={replay==='replay' ? 'active' : ''} onClick={() => change('replay')}>
          <ChartNoAxesCombined />
          Flight replay
        </button>
      </nav>
      <div className="links">
        <button
          className="computer"
          title="Run the bundled flight computer. Keep its window open and unminimized."
          onClick={() => window.lab.xcsoar(true).then(update)}
        >
          <i className={status === 'Connected' ? 'live' : ''} />
          {['Connected', 'Paused'].includes(status) ? 'XCSoar · ' : ''}
          {status}
        </button>
        <button className="guide" id="updates" onClick={updates} title="Software updates" aria-label="Software updates"><RefreshCw/></button>
        <button className="guide" onClick={guide} title="Quick start">
          <BookOpen />
          <span>Quick start</span>
        </button>
      </div>
    </header>
  )
}
function Hangar() {
  const [view, setView] = useState<View>('exterior')
  const [powered, setPowered] = useState(true)
  const [reset, setReset] = useState(0)
  const [full, setFull] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  async function manageAircraft(exportOnly=false,weather=false) {
    setBusy(true)
    try {
      const result = weather ? await window.lab.manageWeather() : exportOnly ? await window.lab.exportAircraft() : await window.lab.manageAircraft()
      if (result) setNote((exportOnly ? 'Aircraft copied to ' : '') + result)
    } catch (err) {
      setNote(String(err))
    } finally {
      setBusy(false)
    }
  }
  return (
    <main className={'hangar' + (full ? ' full' : '')}>
      <section className={'hero ' + view}>
        <Model view={view} reset={reset} powered={powered} />
        <div className="variant" role="group" aria-label="Aircraft variant">
          <button aria-pressed={powered} onClick={() => setPowered(true)}>RES · Self-launch</button>
          <button aria-pressed={!powered} onClick={() => {
            if (view==='master') setView('cockpit')
            setPowered(false)
          }}>Pure glider</button>
          {powered && (view==='cockpit' || view==='master') &&
            <button id="master-detail" aria-pressed={view==='master'}
              title="Inspect the RES master switch · Drag to pan, scroll to zoom"
              onClick={() => setView(view==='master'?'cockpit':'master')}>Master close-up</button>}
        </div>
        <div className="switch">
          {(['exterior', 'cockpit', 'side', 'plan'] as const).map((v, i) => (
            <button
              id={v}
              key={v}
              aria-pressed={v === view || (v === 'cockpit' && view === 'master')}
              onClick={() => {
                setView(v)
                setReset((n) => n + 1)
              }}
            >
              {i === 0 ? <Box /> : i === 1 ? <PanelTop /> : null}
              {['Exterior', 'Cockpit', 'Side', 'Top'][i]}
            </button>
          ))}
        </div>
        <div className="tools">
          <button title="Reset view" onClick={() => setReset((n) => n + 1)}>
            <RotateCcw />
          </button>
          <button title={full ? 'Exit expanded view' : 'Expand view'} onClick={() => setFull(!full)}>
            {full ? <Minimize /> : <Expand />}
          </button>
        </div>
        {view !== 'cockpit' && view !== 'master' && (
          <div className="hint">
            <Move3d />
            Drag to orbit <b>·</b> Scroll to zoom
          </div>
        )}
      </section>
      <section className="details">
        <div className="identity">
          <div className="kicker">
            <i /> JONKER SAILPLANES
          </div>
          <h1>JS3 Rapture{powered ? ' RES' : ''}</h1>
          <p>
            18 m class <span>·</span> {powered ? '40 kW electric' : 'Unpowered'} <span>·</span> Prototype 01
          </p>
        </div>
        <div className="metrics">
          <Stat label="Wingspan" val="18.00" unit="m" />
          <Stat label="Wing area" val="9.95" unit="m²" />
          <Stat label="Length" val="6.86" unit="m" />
        </div>
        <div className="actions">
          <button className="primary" disabled={busy} onClick={()=>manageAircraft()}>
            <ArrowDownToLine />
            {busy ? 'Checking aircraft…' : 'Install & manage'}
          </button>
          <div className="fileActions">
            <button disabled={busy} onClick={()=>manageAircraft(false,true)}>Global weather</button>
            <button disabled={busy} onClick={()=>manageAircraft(true)}>Export copy</button>
            <button onClick={async () => setNote(await window.lab.reveal())}>
              <FolderOpen /> Files
            </button>
          </div>
        </div>
      </section>
      {note && (
        <button className="notice" onClick={() => setNote('')}>
          {note}
          <X />
        </button>
      )}
    </main>
  )
}
function Stat({ label, val, unit }: { label: string; val: string; unit: string }) {
  return (
    <div className="stat">
      <small>{label}</small>
      <strong>
        {val} <em>{unit}</em>
      </strong>
    </div>
  )
}
const time = (t: number) =>
  [Math.floor(t / 60), Math.floor(t % 60)].map((v) => String(v).padStart(2, '0')).join(':')
function Replay() {
  const [data, setData] = useState<Flight>()
  const [error, setError] = useState('')
  const [at, seek] = useState(0)
  const [run, play] = useState(false)
  const [rate, speed] = useState(4)
  useEffect(() => {
    window.lab
      .replay()
      .then(setData)
      .catch((err) => setError(String(err)))
  }, [])
  const end = data?.scenario.end ?? 0
  useEffect(() => {
    if (!run) return
    let last = performance.now()
    const timer = setInterval(() => {
      const now = performance.now(),
        delta = ((now - last) * rate) / 1000
      last = now
      seek((t) => Math.min(end, t + delta))
    }, 100)
    return () => clearInterval(timer)
  }, [run, rate, end])
  useEffect(() => {
    if (at === end) play(false)
  }, [at, end])
  if (!data) return <main className="replay">{error || 'Opening recording…'}</main>
  const rows = data.samples,
    index = Math.floor(at),
    sample = rows[index]
  const alt = rows.map((r) => r[3]),
    min = Math.floor(Math.min(...alt) / 100) * 100,
    max = Math.ceil(Math.max(...alt) / 100) * 100
  const y = (a: number) => 230 - (210 * (a - min)) / (max - min)
  const x = (index * 1000) / end
  const path = rows.map(([t, , , a]) => (t * 1000) / end + ',' + y(a)).join(' ')
  return (
    <main className="replay" data-running={run} data-progress={at > 0}>
      <div className="kicker">
        <i />
        OFFLINE REPLAY
      </div>
      <h1>{data.scenario.name}</h1>
      <p>
        {data.aircraft} <span>·</span> {data.source} simulation <span>·</span> 15 min recording
      </p>
      <div className="metrics">
        <Stat label="Altitude" val={sample[3].toFixed(0)} unit="m" />
        <Stat label="Airspeed" val={(sample[5] * 3.6).toFixed(0)} unit="km/h" />
        <Stat label="Climb" val={sample[6].toFixed(1)} unit="m/s" />
        <Stat label="Bank" val={sample[4].toFixed(1)} unit="°" />
      </div>
      <section className="chart">
        <small>Altitude • m</small>
        <svg viewBox="0 0 1000 250" preserveAspectRatio="none">
          <defs>
            <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
              <stop stopColor="#4f95ca" stopOpacity=".33" />
              <stop offset="1" stopColor="#4f95ca" stopOpacity=".03" />
            </linearGradient>
          </defs>
          {[0, 0.25, 0.5, 0.75, 1].map((f) => (
            <path key={f} d={'M0 ' + (20 + 210 * f) + 'h1000'} stroke="#d9e1e8" />
          ))}
          <polygon points={'0,230 ' + path + ' 1000,230'} fill="url(#fill)" />
          <polyline
            points={path}
            fill="none"
            stroke="#216aa4"
            strokeWidth="2"
            vectorEffect="non-scaling-stroke"
          />
          <path d={'M' + x + ' 0 V245'} stroke="#e95626" strokeWidth="2" />
          <circle cx={x} cy={y(sample[3])} r="5" fill="#e95626" />
        </svg>
        <input
          aria-label="Recording position"
          type="range"
          min="0"
          max={end}
          value={at}
          onChange={(e) => seek(+e.target.value)}
        />
      </section>
      <div className="playback">
        <button
          id="play"
          className="primary"
          onClick={() => {
            if (at === end) seek(0)
            play(!run)
          }}
        >
          {run ? <Pause /> : <Play />}
          {run ? 'Pause' : 'Play'}
        </button>
        <button title="Restart" onClick={() => seek(0)}>
          <SkipBack />
        </button>
        <b>
          {time(at)} / {time(end)}
        </b>
        <select aria-label="Playback speed" value={rate} onChange={(e) => speed(+e.target.value)}>
          {[1, 2, 4, 8, 16, 32].map((s) => (
            <option key={s} value={s}>
              {s}×
            </option>
          ))}
        </select>
      </div>
    </main>
  )
}

function App() {
  const [replay, change] = useState('hangar')
  const [guide, show] = useState(false)
  const [updates, software] = useState(false)
  return (
    <>
      <Header replay={replay} change={change} guide={() => show(true)} updates={()=>software(true)} />
      {updates&&<Updates close={()=>software(false)}/>}
      {replay==='lab' ? <FlightLab /> : replay==='replay' ? <Replay /> : replay==='planner'||replay==='training'?null:<Hangar />}
      <Training open={replay==='training'} />
      <Planner open={replay==='planner'} />
      {guide && (
        <div className="shade" onClick={() => show(false)}>
          <article role="dialog" aria-label="Quick start" onClick={(e) => e.stopPropagation()}>
            <button className="close" aria-label="Close" onClick={() => show(false)}>
              <X />
            </button>
            <div className="kicker">QUICK START</div>
            <h2>Fly a glider in X-Plane 12</h2>
            <p><b>Stock ASK 21 and other gliders on Windows.</b> Close X-Plane and select Global weather in Hangar. Load a glider, then open XCSoar from the toolbar. In Flight lab apply a soaring day and select Practice lift in a glide. View the field in Planner → Free flight.</p>
            <p>
              <b>1. Install both variants.</b> Close X-Plane. Choose Install &amp; manage in Hangar,
              select your X-Plane 12 folder and confirm. Use the same button to verify or restore an installation.
            </p>
            <p>
              <b>2. Choose your launch.</b> For the JS3 RES select a runway with engines running.
              Set idle, unpause and click the red master guard. To use the panel knob, click AXIS
              beside it after self-test. Confirm DIAL and 0%. At STANDBY click the orange EXT / RET
              switch above the power display. At READY scroll over the knob to adjust motor power.
              Return to 0% before retracting. Use the unpowered JS3 for a tow.
            </p>
            <p>
              <b>3. Choose your instruments.</b> Fly with the desktop closed. The lower left screen button cycles flight and systems pages. The lower right opens XCSoar. Review the first-run notice in XCSoar and keep its window open, even
              behind X-Plane. Use that window to control the cockpit display. Minimized windows cannot be
              displayed. Choose terrain files in XCSoar for your region.
            </p>
            <p>Choose Training to record or review a glider flight. Flight replay contains a separate ASK 21 example.</p>
            <button
              className="primary"
              onClick={() => {
                change('hangar')
                show(false)
              }}
            >
              Go to Hangar
              <ArrowRight />
            </button>
          </article>
        </div>
      )}
    </>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
