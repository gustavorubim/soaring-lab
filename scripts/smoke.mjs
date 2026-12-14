import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { readFile, cp, access, mkdtemp, mkdir, writeFile, rm } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { once } from 'node:events'
import { applyInstallation, inspect } from '../src/main/installation.ts'
const target = {
  win32: ['dist/win-unpacked/Soaring Lab.exe', 'dist/win-unpacked/resources'],
  darwin: ['dist/mac-arm64/Soaring Lab.app/Contents/MacOS/Soaring Lab', 'dist/mac-arm64/Soaring Lab.app/Contents/Resources'],
  linux: ['dist/linux-unpacked/soaring-lab', 'dist/linux-unpacked/resources'],
}[process.platform]
const packaged = process.argv[2] === '--packaged'
if (packaged) {
  const root = target[1]
  const manifest = JSON.parse(await readFile(join(root, 'aircraft/manifest.json'), 'utf8'))
  for(const terrainFile of ['terrain.cjs','openjpegwasm_decode.js','openjpegwasm_decode.wasm']){
    await access(join(root,'engine',terrainFile))
  }
  if (manifest.platform !== process.platform) throw Error('Incorrect platform in manifest')
  for (const file of manifest.files) {
    const data = await readFile(join(root, 'aircraft/JS3', file.path))
    if (createHash('sha256').update(data).digest('hex') !== file.sha256)
      throw Error('Packaging corrupted ' + file.path)
  }
  for (const path of ['runtime/python.exe', 'xcsoar/XCSoar.exe', 'xcsoar/source-7.46.1.zip', 'aircraft/JS3/plugins','SoaringMirror.exe']) {
    const present = await access(join(root, path)).then(() => true, () => false)
    if (present !== (process.platform === 'win32')) throw Error('Incorrect platform resource: ' + path)
  }
  const simulator = await mkdtemp(join(tmpdir(), 'sl-package-'))
  try {
    await mkdir(join(simulator, 'Aircraft'))
    await mkdir(join(simulator, 'Resources'))
    await writeFile(join(simulator, 'X-Plane.exe'), 'disposable simulator fixture')
    const scan = () => inspect(simulator, manifest)
    const deploy = async action => applyInstallation(simulator, join(root, 'aircraft/JS3'), manifest, action, await scan())
    const {target: installed} = await deploy('install')
    await writeFile(join(installed, 'JS3_prefs.txt'), 'test preferences')
    await writeFile(join(installed, 'JS3.acf'), 'damaged')
    await deploy('install')
    await deploy('remove')
    await deploy('restore')
    const result = await scan()
    if (!result.installed || result.changed.length || await readFile(join(installed, 'JS3_prefs.txt'),'utf8') !== 'test preferences')
      throw Error('Aircraft repair or restore failed')
    console.log('PASS • Installed, repaired, removed and restored', manifest.files.length, 'aircraft files')
  } finally {
    await rm(simulator, {recursive:true, force:true})
  }
}
const dev = !process.argv[2] || process.argv[2] === '--software-preview'
const exe = packaged ? target[0] : dev ? createRequire(import.meta.url)('electron') : process.argv[2]
const args = [...(dev ? ['.'] : []), '--check-replay']
if (process.env.CI && process.platform !== 'darwin') args.push('--use-angle=swiftshader', '--enable-unsafe-swiftshader')
if (process.argv.includes('--software-preview')) args.push('--software-preview')
if (process.argv.includes('--check-mirror')) args.push('--check-mirror')
if (process.argv.includes('--check-terrain')) args.push('--check-terrain')
const app = spawn(exe, args, {
  stdio: 'inherit',
  windowsHide: true,
})
const dir = join(tmpdir(), 'SoaringLab-review-' + app.pid)
const timeout = setTimeout(() => app.kill(), 150000)
const [code] = await once(app, 'exit')
clearTimeout(timeout)
await cp(dir, 'build/review', { recursive: true, filter: (src) => !src.includes('profile') })
if (code !== 0) throw new Error('Exit ' + code)
const result = JSON.parse(await readFile(join(dir, 'result.json'), 'utf8'))
try {
  process.kill(result.engine, 0)
  throw new Error('Orphaned engine')
} catch (e) {
  if (e.code !== 'ESRCH') throw e
}
console.log('PASS • Replay advanced and engine exited')
