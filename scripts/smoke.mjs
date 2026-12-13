import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { readFile, cp, access } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { once } from 'node:events'
const target = {
  win32: ['dist/win-unpacked/Soaring Lab.exe', 'dist/win-unpacked/resources'],
  darwin: ['dist/mac-arm64/Soaring Lab.app/Contents/MacOS/Soaring Lab', 'dist/mac-arm64/Soaring Lab.app/Contents/Resources'],
  linux: ['dist/linux-unpacked/soaring-lab', 'dist/linux-unpacked/resources'],
}[process.platform]
const packaged = process.argv[2] === '--packaged'
if (packaged) {
  const root = target[1]
  const manifest = JSON.parse(await readFile(join(root, 'aircraft/manifest.json'), 'utf8'))
  if (manifest.platform !== process.platform) throw Error('Incorrect platform in manifest')
  for (const file of manifest.files) {
    const data = await readFile(join(root, 'aircraft/JS3', file.path))
    if (createHash('sha256').update(data).digest('hex') !== file.sha256)
      throw Error('Packaging corrupted ' + file.path)
  }
  for (const path of ['runtime/python.exe', 'xcsoar/XCSoar.exe', 'xcsoar/source-7.46.1.zip', 'aircraft/JS3/plugins']) {
    const present = await access(join(root, path)).then(() => true, () => false)
    if (present !== (process.platform === 'win32')) throw Error('Incorrect platform resource: ' + path)
  }
}
const dev = !process.argv[2] || process.argv[2] === '--software-preview'
const exe = packaged ? target[0] : dev ? createRequire(import.meta.url)('electron') : process.argv[2]
const args = [...(dev ? ['.'] : []), '--check-replay']
if (process.env.CI && process.platform !== 'darwin') args.push('--use-angle=swiftshader', '--enable-unsafe-swiftshader')
if (process.argv.includes('--software-preview')) args.push('--software-preview')
const app = spawn(exe, args, {
  stdio: 'inherit',
  windowsHide: true,
})
const dir = join(tmpdir(), 'SoaringLab-review-' + app.pid)
const timeout = setTimeout(() => app.kill(), 60000)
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
