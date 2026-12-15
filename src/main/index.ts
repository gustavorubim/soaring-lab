import { app, BrowserWindow, ipcMain, shell, dialog } from 'electron'
import { readFile, mkdir, writeFile, cp, stat } from 'node:fs/promises'
import { join } from 'node:path'
import { startEngine,defaultXCSoar,localXCSoar,pythonExecutable } from './engine'
import * as sim from './simulator'
import { selected, registerUpdates } from './updates'
import { registerHangar } from './hangar'
import { registerPlanner } from './planner'
import { spawn, type ChildProcessWithoutNullStreams } from 'node:child_process'
import { createInterface } from 'node:readline'

const smoke = process.argv.includes('--check-replay')
const report = join(app.getPath('temp'), 'SoaringLab-review-' + process.pid)
if (smoke) {
  app.setPath('userData', join(report, 'profile'))
  app.commandLine.appendSwitch('enable-unsafe-swiftshader')
}
const root = app.isPackaged ? process.resourcesPath : app.getAppPath()
if (!smoke && !app.requestSingleInstanceLock()) app.exit(0)
const aircraft = join(root, 'aircraft', 'JS3')
let engine: ReturnType<typeof startEngine> | undefined
let computer: ChildProcessWithoutNullStreams | undefined
let status = 'Open XCSoar'
function openComputer(executable?:string) {
  if (computer) return
  const xcsoar = executable ?? selected() ?? defaultXCSoar(root,app.isPackaged)
  if(!xcsoar){status='Select XCSoar in Flight lab';return}
  const child = spawn(
    pythonExecutable(root,app.isPackaged),
    [
      '-I',
      '-u',
      join(root, 'engine', 'xcsoar.py'),
      xcsoar,
    ],
    { windowsHide: true },
  )
  computer = child
  child.stdin.on('error', () => {})
  status = 'Starting…'
  createInterface({ input: child.stdout }).on('line', (line) => {
    status = line
  })
  child.on('error', (err) => console.error(err.message))
  child.stderr.on('data', (chunk) => console.error(String(chunk)))
  child.on('close', (code) => {
    computer = undefined
    status = code ? 'Retry XCSoar' : 'Open XCSoar'
  })
}
app.on('window-all-closed', () => app.quit())
app.on('before-quit', (event) => {
  if (!engine) return
  event.preventDefault()
  const server = engine
  engine = undefined
  const stopped = computer
    ? new Promise<void>((resolve) => {
        computer?.once('close', () => resolve())
        computer?.stdin.end('quit\n')
      })
    : Promise.resolve()
  void Promise.all([server.stop(), stopped]).finally(() => app.quit())
})

async function review(win: BrowserWindow) {
  await mkdir(report, { recursive: true })
  console.log('Review folder:', report)
  const wait = (ms: number) => new Promise((done) => setTimeout(done, ms))
  async function check(selector: string, click = false) {
    for (let i = 0; i < 150; i++) {
      const el = JSON.stringify(selector)
      if (await win.webContents.executeJavaScript('!!document.querySelector(' + el + ')')) {
        if (click) await win.webContents.executeJavaScript('document.querySelector(' + el + ').click()')
        await wait(350)
        return
      }
      await wait(150)
    }
    throw new Error('Timeout waiting for ' + selector)
  }
  async function shot(view: string) {
    // A hidden window can finish React work before the compositor presents it.
    await win.webContents.executeJavaScript(
      'new Promise(done => { setTimeout(()=>done(false),1000);requestAnimationFrame(() => requestAnimationFrame(() => done(true))) })'
    )
    await wait(view === 'hangar' ? 1800 : 450)
    const frame = await win.webContents.capturePage()
    await writeFile(join(report, view + '.png'), frame.toPNG())
  }
  try {
    await check('[data-rendered="true"]')
    console.log('Hangar renderer:', await win.webContents.executeJavaScript("document.querySelector('.model').dataset.renderer"))
    await shot('hangar')
    await check('#updates',true)
    await check('.updateActions')
    const accessible=await win.webContents.executeJavaScript(`[...document.querySelectorAll('.updateActions button, .shade .close')].every(b=>{
      const r=b.getBoundingClientRect()
      return b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
    })`)
    if(!accessible)throw Error('An overlay is blocking the update controls')
    await shot('updates')
    await check('.close',true)
    await check('#cockpit', true)
    await check('[data-view="cockpit"]')
    await shot('cockpit')
    await check('#master-detail',true)
    await check('[data-view="master"]')
    await shot('master-detail')
    await check('#cockpit',true)
    await check('#lab',true)
    await check('.telemetry')
    await wait(2000)
    await shot('lab')
    await check('.dayHeader',true)
    await check('.dayGrid input[aria-label="Wind aloft · kt"]')
    await check('.dayPresets button:nth-child(3)',true)
    await shot('soaring-weather')
    await check('.dayHeader',true)
    await check('#planner',true)
    await check('#freeFlight',true)
    await wait(3200)
    const localMap=await win.webContents.executeJavaScript("!!document.querySelector('[data-map=regional]')")
    if(localMap)await check('[data-terrain=true]')
    const regional=await win.webContents.executeJavaScript("Number(document.querySelector('.mapSurface').dataset.sources)>7")
    if(regional){
      await check('.nearList button')
      if(await win.webContents.executeJavaScript("!!document.querySelector('.taskGate')||document.querySelectorAll('.thermalEdge').length<=7"))
        throw Error('Free flight must show regional thermals without a task')
      await shot('free-flight')
      await check('.nearList button:nth-of-type(2)',true)
      await check('.thermalReadout')
      await shot('inspect-lift')
      await check('.thermalReadout',true)
    }
    await check('#taskMode',true)
    await check('#addTurn')
    await check('#liftLayers',true)
    await check('#previewWind',true)
    await check('#liftLayers',true)
    if(localMap) {
      await wait(900)
      await shot('wind-preview')
      if(process.argv.includes('--check-terrain')){
        const setRegion=async(site:string)=>{
          await win.webContents.executeJavaScript(`{
            const selector=document.querySelector('select[aria-label="Map region"]')
            selector.value=${JSON.stringify(site)}
            selector.dispatchEvent(new Event('change',{bubbles:true}))
          }`)
          await wait(500)
          await check('[data-terrain=true]')
        }
        await setRegion('LIMW')
        await check('#starter',true)
        for(let i=0;i<4;i++)await check('button[title="Zoom out"]',true)
        await wait(1000)
        await shot('wave-preview')
        await setRegion('YPAD')
      }
    }
    await check('#liftLayers',true)
    await check('#liveWind',true)
    await check('#liftLayers',true)
    const circuit=await win.webContents.executeJavaScript("!!document.querySelector('#circuit')")
    await check(circuit?'#circuit':'#starter',true)
    await check('#sendTask')
    const turns=await win.webContents.executeJavaScript("document.querySelectorAll('.pointRow').length")
    if(turns!==(circuit?8:4))throw Error('Incomplete practice task')
    const mapReady=await win.webContents.executeJavaScript(`{
      const svg=document.querySelector('.overflight'),r=svg.getBoundingClientRect()
      r.height>200 && [...svg.querySelectorAll('.turnNum')].every(p=>{
        const b=p.getBoundingClientRect()
        return b.width>0 && b.left>=r.left && b.right<=r.right && b.top>=r.top && b.bottom<=r.bottom
      })
    }`)
    if(!mapReady)throw Error('Planner failed to display the full task')
    const radial=await win.webContents.executeJavaScript(`{
      const scale=Number(document.querySelector('.mapSurface').dataset.scale)
      const radii=(selector,r)=>[...document.querySelectorAll(selector)].every(c=>Math.abs(c.r.baseVal.value-scale*r)<0.001)
      const dynamic=!!document.querySelector('.mapSurface[data-dynamic=true]')
      const thermalRadii=dynamic?[...document.querySelectorAll('.overflight .thermal')].every(g=>{
        const core=g.querySelector('.thermalCore').r.baseVal.value/scale
        return core>=.064&&core<=.171&&Math.abs(g.querySelector('.thermalEdge').r.baseVal.value-4*core*scale)<.001
      }):radii('.thermalCore',.1)&&radii('.thermalEdge',.3)
      thermalRadii&&radii('.taskGate',.5)
    }`)
    if(!radial)throw Error('Planner radius mismatch')
    await wait(900)
    await shot('planner')
    if(regional){
      const before=await win.webContents.executeJavaScript("localStorage.getItem('route.YPAD')")
      await check('#freeFlight',true)
      await check('.nearList button')
      if(await win.webContents.executeJavaScript("!!document.querySelector('.taskGate')||document.querySelectorAll('.thermalEdge').length<=7"))
        throw Error('Free flight depends on task')
      await check('#taskMode',true)
      await check('#sendTask')
      if(before!==await win.webContents.executeJavaScript("localStorage.getItem('route.YPAD')"))throw Error('Task changed in free flight')
    }
    if(circuit){
      await check('#liftLayers',true)
      await check('input[aria-label="Practice thermals"]',true)
      if(await win.webContents.executeJavaScript("!!document.querySelector('.thermalEdge') || !document.querySelector('#circuit')"))
        throw Error('Thermal visibility changed the field or failed to hide the overlay')
      await check('input[aria-label="Practice thermals"]',true)
      await check('#liftLayers',true)
      await check('.thermalEdge')
    }
    if(process.argv.includes('--check-mirror')){
      await check('#mirror',true)
      await check('.mirrorBox img')
      await shot('mirror')
    }
    await check('#training', true)
    await check('#recordFlight')
    await check('#exampleFlight',true)
    await check('#playFlight',true)
    await check('.training[data-advanced="true"]')
    await check('#playFlight',true)
    await shot('training')
    await check('#replay', true)
    await check('#play', true)
    await check('[data-running="true"]')
    await wait(2300)
    await check('[data-progress="true"]')
    await shot('replay')
    await writeFile(join(report, 'result.json'), JSON.stringify({ status: 'ok', engine: engine?.pid }))
    console.log('PASS', report)
  } catch (error) {
    await shot('failure')
    console.error(error)
    await writeFile(join(report, 'failure.txt'), String(error))
  } finally {
    win.close()
  }
}

app.whenReady().then(async () => {
  engine = startEngine(root, app.isPackaged)
  registerUpdates(root,()=>!!computer)
  registerHangar(root)
  registerPlanner(root,()=>!!computer || (smoke && process.argv.includes('--check-mirror')))
  ipcMain.handle('field',()=>sim.placeField())
  ipcMain.handle('setDay',(_,d)=>sim.setDay(d))
  ipcMain.handle('changeHints',(_,n)=>sim.changeHints(n))
  ipcMain.handle('weather',()=>sim.weather())
  ipcMain.handle('status',()=>sim.status())
  ipcMain.handle('controls',(_,action)=>sim.controls(action))
  ipcMain.handle('assist',(_,mode)=>sim.assist(mode))
  ipcMain.handle('launch',async (_,settings)=>{
    const {response}=await dialog.showMessageBox({type:'question',message:'Replace the current X-Plane flight?',
      detail:settings.start==='air'?'The simulator will load the selected aircraft and weather, run briefly to set flaps, trim and spoilers, then pause.':'The selected aircraft, start location and weather will load immediately.',buttons:['Cancel','Start flight'],defaultId:0,cancelId:0})
    if(response!==1)return false
    await sim.launch(settings)
    return true
  })
  ipcMain.handle('custom',async ()=>{
    if(computer) return 'Close XCSoar before switching builds.'
    const choice=await dialog.showOpenDialog({title:'Run a trusted local XCSoar build',properties:['openFile'],filters:process.platform==='win32'?[{name:'XCSoar.exe',extensions:['exe']}]:undefined})
    if(choice.canceled)return ''
    const path=localXCSoar(choice.filePaths[0])
    if(!path)return 'Select the local XCSoar executable or application.'
    if(computer)return 'Close XCSoar first.'
    openComputer(path)
    return 'Launching '+path
  })
  ipcMain.handle('xcsoar', (_, launch) => {
    if (launch === true) openComputer()
    return status
  })
  ipcMain.handle('replay', () => engine?.flight)
  ipcMain.handle('model', () =>
    Promise.all(
      ['exterior', 'cockpit', 'exterior_glass', 'res'].map(async (name) => {
        const path = join(aircraft, 'objects', name)
        return { name, obj: await readFile(path + '.obj', 'utf8'), texture: await readFile(path + '.png'),
          finish: name === 'cockpit' ? await readFile(path + '_NML.png') : undefined }
      }),
    ),
  )
  ipcMain.handle('reveal', () => shell.openPath(aircraft))
  ipcMain.handle('export', async () => {
    const pick = await dialog.showOpenDialog({
      title: 'Choose a parent folder for a new JS3 folder',
      properties: ['openDirectory', 'createDirectory'],
    })
    if (pick.canceled) return ''
    const destination = join(pick.filePaths[0], 'JS3')
    const exists = await stat(destination).catch((err) => {
      if (err.code !== 'ENOENT') throw err
    })
    if (exists) throw new Error('A JS3 folder already exists. Choose an empty location.')
    await cp(aircraft, destination, { recursive: true, force: false, errorOnExist: true })
    return destination
  })
  const win = new BrowserWindow({
    width: 1360,
    height: 850,
    minWidth: 960,
    minHeight: 650,
    backgroundColor: '#0c1521',
    show: !smoke,
    autoHideMenuBar: true,
    title: 'Soaring Lab',
    webPreferences: {
      preload: join(__dirname, '../preload/index.js'),
      sandbox: true,
      contextIsolation: true,
      nodeIntegration: false,
      backgroundThrottling: !smoke,
    },
  })
  app.on('second-instance', () => {
    win.restore()
    win.focus()
  })
  win.on('close', (event) => {
    if (
      computer &&
      dialog.showMessageBoxSync(win, {
        type: 'question',
        title: 'Close Soaring Lab?',
        message: 'XCSoar is still open.',
        detail:
          'Close the XCSoar window first to save changes to your simulation profile, or end both programs now.',
        buttons: ['Keep open', 'End both'],
        defaultId: 0,
        cancelId: 0,
      }) === 0
    )
      event.preventDefault()
  })
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
  win.webContents.on('will-navigate', (event) => event.preventDefault())
  if (smoke) win.webContents.on('console-message', (message) => console.log(message.message))
  if (!app.isPackaged && process.env.ELECTRON_RENDERER_URL)
    await win.loadURL(process.env.ELECTRON_RENDERER_URL)
  else await win.loadFile(join(__dirname, '../renderer/index.html'), {
    query: smoke && process.argv.includes('--software-preview') ? {preview:'software'} : {}
  })
  if (smoke) await review(win)
  else if (process.argv.includes('--xcsoar')) openComputer()
})
