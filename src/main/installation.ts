import { createHash, randomUUID } from 'node:crypto'
import { copyFile, lstat, mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises'
import { dirname, isAbsolute, join, resolve } from 'node:path'
import { constants } from 'node:fs'

type FileRecord = {path:string, sha256:string}
type Manifest = {id:string, revision:string, files:FileRecord[]}
const product = 'soaringlab.js3.18'
const receipt = '.soaring-lab.json'
const key = (path:string) => path.toLowerCase()
const absent = (e:unknown) => (e as NodeJS.ErrnoException).code === 'ENOENT'
async function info(path:string) {
  const stat=await lstat(path).catch(e=>{ if(!absent(e))throw e })
  if(stat && !(stat.isDirectory() || stat.isFile())) throw Error('Linked or special path is unsupported. Check '+path)
  return stat
}
async function directory(path:string, required=false) {
  const s=await info(path)
  if(s?.isDirectory())return true
  if(s || required) throw Error('Expected a folder at '+path)
  return false
}
async function tree(dir:string,prefix=''):Promise<string[]> {
  const files:string[]=[]
  for(const name of await readdir(dir)) {
    const path=join(dir,name)
    const s=await info(path)
    if(!s)throw Error('Aircraft changed during verification')
    if(s.isDirectory())files.push(...await tree(path,prefix+name+'/'))
    else files.push(prefix+name)
  }
  return files
}
async function digest(file:string) {
  return createHash('sha256').update(await readFile(file)).digest('hex')
}

// Reuse the verified marker bundle and native module. X-Plane determines
// scope from the installed path. No copy of the stock aircraft is required.
const weatherID='soaringlab.weather'
const liftFolder='plugins/SoaringLift/'
export async function inspectWeather(root:string,manifest:Manifest){
  await validateRoot(root)
  const parent=join(root,'Resources','plugins')
  await directory(parent,true)
  const target=join(parent,'SoaringWeather')
  const files=manifest.files.filter(f=>f.path.startsWith(liftFolder)).map(f=>({
    ...f,path:f.path.slice(liftFolder.length).replace('SoaringLift.xpl','SoaringWeather.xpl')
  }))
  const binary=files.find(f=>f.path==='win_x64/SoaringWeather.xpl')
  if(!binary || files.some(f=>!/^markers\/[\w-]+\.(png|obj)$/.test(f.path)&&f!==binary) ||
    !['level','practice','sink','climb'].every(n=>files.some(f=>f.path==='markers/'+n+'.obj')))
    throw Error('The global weather plugin requires the Windows build.')
  const installed=await directory(target)
  if(installed){
    await tree(target)
    const meta=JSON.parse(await readFile(join(target,receipt),'utf8'))
    if(meta.id!==weatherID)throw Error('Unrecognized weather plugin. Folder left untouched.')
  }
  const changed=installed?(await inventory(target,{...manifest,files})).changed:[]
  const js=join(root,'Aircraft','Soaring Lab')
  const local=join(js,'JS3',liftFolder,'win_x64','SoaringLift.xpl')
  const incompatible=await directory(js) && !!await info(local) && await digest(local)!==binary.sha256
  return {installed,target,files,changed,incompatible}
}

export async function installWeather(root:string,source:string,manifest:Manifest,remove=false){
  const {target,files,installed,incompatible}=await inspectWeather(root,manifest)
  if(remove&&!installed)throw Error('Weather plugin is already absent.')
  if(!remove&&incompatible)throw Error('Update the JS3 in Hangar first to avoid duplicate lift plugins.')
  const out=join(root,'Output'),storage=join(out,'Soaring Lab'),backups=join(storage,'backups')
  for(const dir of [out,storage,backups])if(!await directory(dir))await mkdir(dir)
  const token=Date.now()+'-'+randomUUID()
  const backup=join(backups,'Weather-'+token),stage=join(storage,'weather-stage-'+token)
  if(!remove){
    await mkdir(stage)
    for(const f of files){
      const dest=join(stage,f.path)
      await mkdir(dirname(dest),{recursive:true})
      await copyFile(join(source,liftFolder,f.path.replace('SoaringWeather.xpl','SoaringLift.xpl')),dest,constants.COPYFILE_EXCL)
      if(await digest(dest)!==f.sha256)throw Error('Weather file failed verification: '+f.path)
    }
    await writeFile(join(stage,receipt),JSON.stringify({id:weatherID,revision:manifest.revision}),{flag:'wx'})
  }
  if(installed)await rename(target,backup)
  if(!remove){
    try{await rename(stage,target)}
    catch(error){if(installed&&!await info(target))await rename(backup,target);throw error}
  }
  return remove?'Weather plugin moved to '+backup:'Global weather installed at '+target
}
export async function findRoots(candidates:string[]) {
  const roots=new Set<string>()
  for(const candidate of candidates) {
    const path=candidate.trim()
    if(!isAbsolute(path))continue
    try {
      await validateRoot(resolve(path))
      roots.add(resolve(path))
    } catch { /* Ignore stale simulator preferences. */ }
  }
  return [...roots]
}
async function validateRoot(root:string) {
  if(!isAbsolute(root))throw Error('Select the X-Plane 12 folder.')
  await directory(root,true)
  for(const folder of ['Aircraft','Resources'])await directory(join(root,folder),true)
  for(const name of ['X-Plane.exe','X-Plane.app','X-Plane-x86_64']) {
    const s=await info(join(root,name))
    if(name.endsWith('.app')?s?.isDirectory():s?.isFile())return
  }
  throw Error('Select the folder containing X-Plane 12.')
}
async function inventory(dir:string, manifest:Manifest) {
  const files=await tree(dir)
  const managed=new Set(manifest.files.map(f=>key(f.path)))
  const changed:string[]=[]
  for(const f of manifest.files) {
    if(!files.includes(f.path) || await digest(join(dir,f.path))!==f.sha256)changed.push(f.path)
  }
  return {changed,extras:files.filter(f=>!managed.has(key(f)) && key(f)!==receipt)}
}
async function identify(dir:string) {
  await directory(dir,true)
  const files=await tree(dir)
  if(files.includes(receipt)) {
    const meta=JSON.parse(await readFile(join(dir,receipt),'utf8'))
    if(meta.id===product && typeof meta.revision==='string')return meta.revision
  }
  // Initial exports predate installation receipts. Recognize both original ACFs.
  for(const acf of ['JS3.acf','JS3_RES.acf']){
    if(!files.includes(acf) || !/^P acf\/_author Soaring Lab\r?$/m.test(await readFile(join(dir,acf),'utf8')))
      throw Error('Unrecognized JS3 folder. It has been left untouched.')
  }
  return 'legacy'
}
export async function inspect(root:string,manifest:Manifest) {
  await validateRoot(root)
  if(manifest.id!==product || !manifest.files.length || manifest.files.some(f=>
    !/^[a-f0-9]{64}$/.test(f.sha256) || f.path.split('/').some(p=>!/^[-A-Za-z0-9_.]+$/.test(p)||p==='.'||p==='..')))
    throw Error('Invalid bundled aircraft manifest')
  const parent=join(root,'Aircraft','Soaring Lab')
  const target=join(parent,'JS3')
  const output=join(root,'Output')
  const storage=join(output,'Soaring Lab')
  const backups=join(storage,'backups')
  const installed=await directory(parent) && await directory(target)
  const revision=installed ? await identify(target) : ''
  const {changed,extras}=installed ? await inventory(target,manifest) : {changed:[],extras:[]}
  const available=await directory(output) && await directory(storage) && await directory(backups)
  const latest=available ? (await readdir(backups)).filter(n=>/^JS3-\d{13}-[a-f0-9-]{36}$/.test(n)).sort().pop() : undefined
  return {parent,target,storage,backups,installed,revision,changed,extras,latest}
}

export async function applyInstallation(root:string,source:string,manifest:Manifest,
    action:'install'|'remove'|'restore', expected:Awaited<ReturnType<typeof inspect>>) {
  const current=await inspect(root,manifest)
  if(JSON.stringify(current)!==JSON.stringify(expected))throw Error('Installation changed. Check again.')
  const {parent,target,storage,backups,installed,extras,latest}=current
  if(action==='remove' && !installed)throw Error('No aircraft installed')
  if(action==='restore' && !latest)throw Error('No backup available')
  const token=Date.now()+'-'+randomUUID()
  const previous=join(backups,'JS3-'+token)
  await mkdir(backups,{recursive:true})
  await mkdir(parent,{recursive:true})
  let next=''
  if(action==='install') {
    next=join(storage,'staging-'+token)
    await mkdir(next)
    async function copy(from:string,path:string) {
      const dest=join(next,path)
      await mkdir(dirname(dest),{recursive:true})
      await copyFile(join(from,path),dest,constants.COPYFILE_EXCL)
      if(await digest(join(from,path))!==await digest(dest))throw Error('Copy failed for '+path)
    }
    for(const f of manifest.files)await copy(source,f.path)
    for(const path of extras)await copy(target,path)
    if((await inventory(next,manifest)).changed.length)throw Error('Bundle verification failed. Reinstall Soaring Lab.')
    await writeFile(join(next,receipt),JSON.stringify({id:product,revision:manifest.revision}),{flag:'wx'})
  } else if(action==='restore' && latest) {
    next=join(backups,latest)
    await identify(next)
  }
  // Both renames stay on the simulator volume. A crash between them leaves a
  // complete, discoverable backup, even when the active folder is absent.
  if(installed)await rename(target,previous)
  if(next) {
    try { await rename(next,target) }
    catch(error) {
      if(installed && !await info(target))await rename(previous,target)
      throw error
    }
  }
  return {target,backup:installed?previous:''}
}
