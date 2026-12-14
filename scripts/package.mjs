import { readFile, writeFile, readdir, mkdir, access, copyFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { join } from 'node:path'

const digest = (buf) => createHash('sha256').update(buf).digest('hex')
const platform = process.platform
const windows = platform === 'win32'
const { version } = JSON.parse(await readFile('package.json', 'utf8'))
if (!['win32', 'darwin', 'linux'].includes(platform)) throw Error('Unsupported platform: ' + platform)
await mkdir('build', { recursive: true })

async function windowsResources() {
  execFileSync('cmd.exe',['/d','/c','aircraft\\panel\\build.cmd','mirror'],{stdio:'inherit'})
  const archive = 'build/python.zip'
  const url = 'https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip'
  const binary = await readFile(archive).catch(async () => {
    const res = await fetch(url)
    if (!res.ok) throw Error('Python download failed: ' + res.status)
    const buf = Buffer.from(await res.arrayBuffer())
    await writeFile(archive, buf)
    return buf
  })
  if (digest(binary) !== '76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0')
    throw Error('Python runtime checksum mismatch')
  execFileSync('python', ['-I', '-m', 'zipfile', '-e', archive, 'build/runtime-pack'])
  for (const [filename, url, expected] of [
    [
      'xcsoar.zip',
      'https://download.xcsoar.org/releases/7.46.1/WIN64OPENGL/XCSoar.zip',
      '2fd7377045d2c5642c0c1e3b2498ce833d610181804eccae0079812bab506840',
    ],
    [
      'xcsoar-source.zip',
      'https://codeload.github.com/XCSoar/XCSoar/zip/refs/tags/v7.46.1',
      '619c6d4304db59d244150c9415e7c50686061781f44c6b566b3f06a135a5b946',
    ],
  ]) {
    const path = join('build', filename)
    const data = await readFile(path).catch(async () => {
      const response = await fetch(url)
      if (!response.ok) throw Error('XCSoar download failed')
      const bytes = Buffer.from(await response.arrayBuffer())
      await writeFile(path, bytes)
      return bytes
    })
    if (digest(data) !== expected) throw Error('XCSoar checksum mismatch: ' + filename)
  }
  execFileSync('python', ['-I', '-m', 'zipfile', '-e', 'build/xcsoar.zip', 'build/xcsoar-pack'])
  for (const required of ['build/runtime-pack/python.exe','build/xcsoar-pack/XCSoar.exe',
      'vendor/xcsoar/AUTHORS','vendor/xcsoar/COPYING']) await access(required)
}
const base = 'aircraft/JS3'
const manifest = { version: 1, id: 'soaringlab.js3.18', revision: version, platform, entry: 'JS3.acf', variants: ['JS3.acf','JS3_RES.acf'], files: [] }
const common = [
  'JS3.acf',
  'JS3_RES.acf',
  'JS3_RES_cockpit.obj',
  'RES_DCU.png',
  'RES_DCU_LIT.png',
  'objects/res.obj',
  'objects/res.png',
  'objects/cockpit_glass.obj',
  'JS3_cockpit.obj',
  'objects/exterior.obj',
  'objects/cockpit.obj',
  'objects/exterior_glass.obj',
  'Airfoils/SL-10.afl',
  'Airfoils/SL-13.afl',
  'cockpit_3d/-PANELS-/Panel.png',
  'cockpit_3d/-PANELS-/Panel_General.png',
  'JS3_cockpit_texture.png',
  'JS3_icon11.png',
  'JS3_icon11_thumb.png',
  'JS3_RES_icon11.png',
  'JS3_RES_icon11_thumb.png',
]
const native = [
  'plugins/SoaringLift/win_x64/SoaringLift.xpl',
  'plugins/SoaringLift/markers/practice.obj',
  'plugins/SoaringLift/markers/climb.obj',
  'plugins/SoaringLift/markers/sink.obj',
  'plugins/SoaringLift/markers/level.obj',
  'plugins/SoaringRES/win_x64/SoaringRES.xpl',
  'plugins/SoaringPanel/win_x64/SoaringPanel.xpl',
]
for (const required of windows ? [...common, ...native] : common)
  await access(join(base, required))
for (const name of ['replay.py','scenario.json','reference.json','xcsoar.py','upgrade.py','region.py']) await access(join('engine',name))
for (const entry of (await readdir(base, { recursive: true })).sort()) {
  if (!/\.(acf|afl|obj|png|xpl)$/.test(entry)) continue
  const path = entry.replaceAll('\\', '/')
  if (!windows && (path.startsWith('plugins/') || path.endsWith('.xpl'))) continue
  const bytes = await readFile(join(base, entry))
  if (!bytes.length) throw Error('Empty aircraft component: ' + path)
  if (path.endsWith('.obj')) {
    const textures = bytes.toString('utf8').matchAll(/^TEXTURE(?:_LIT|_NORMAL)?\s+([^\r\n]+)/gm)
    for (const [, name] of textures) await access(join(base, entry, '..', name.trim()))
  }
  manifest.files.push({ path, bytes: bytes.length, sha256: digest(bytes) })
}
if (windows) {
  await windowsResources()
  // Same verified XCSoar distribution and corresponding source in the standalone aircraft.
  const payload = [
    ...['XCSoar.exe','libEGL.dll','libGLESv2.dll','fonts/DejaVuSansCondensed-Bold.ttf',
       'fonts/DejaVuSansCondensed-BoldOblique.ttf','fonts/DejaVuSansCondensed-Oblique.ttf',
       'fonts/DejaVuSansCondensed.ttf','fonts/DejaVuSansMono.ttf'].map(f=>['build/xcsoar-pack/'+f,f]),
    ...['COPYING','AUTHORS','README.txt'].map(f=>['vendor/xcsoar/'+f,f]),
    ['build/xcsoar-source.zip','source-7.46.1.zip']
  ]
  await mkdir(join(base,'Avionics','fonts'),{recursive:true})
  for(const [source,name] of payload){
    const path='Avionics/'+name
    await copyFile(source,join(base,path))
    const bytes=await readFile(source)
    manifest.files.push({path,bytes:bytes.length,sha256:digest(bytes)})
  }
}
console.log('Validated', manifest.files.length, 'aircraft files for', platform)
await writeFile('build/aircraft.json', JSON.stringify(manifest, null, 2) + '\n')
const notices = []
await mkdir('build/terrain',{recursive:true})
for(const file of ['openjpegwasm_decode.js','openjpegwasm_decode.wasm']){
  await copyFile(join('node_modules/@cornerstonejs/codec-openjpeg/dist',file),join('build/terrain',file))
}
for(const component of ['codecs','openjpeg']){
  notices.push(component+'\n'+await readFile('vendor/terrain/LICENSE-'+component+'.txt','utf8'))
}
for (const pkg of ['three', 'react', 'react-dom', 'lucide-react', '@fontsource-variable/inter']) {
  const folder = join('node_modules', pkg)
  const file = (await readdir(folder)).find((f) => f.toLowerCase().startsWith('license'))
  notices.push(pkg + '\n' + (await readFile(join(folder, file), 'utf8')))
}
await writeFile('build/THIRD_PARTY.txt', notices.join('\n\n'))
