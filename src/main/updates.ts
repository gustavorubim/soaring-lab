import {app, dialog, ipcMain, shell} from 'electron'
import {readFileSync, writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {execFile} from 'node:child_process'
import {promisify} from 'node:util'
import {localXCSoar,pythonExecutable} from './engine'

declare const __SL_REPO__:string
const validRepo=(name:string)=>/^[a-zA-Z0-9_-]+\/[a-zA-Z0-9_][a-zA-Z0-9._-]*$/.test(name)
const validTag=(tag:string)=>/^v?\d{1,4}\.\d{1,4}(\.\d{1,4})?$/.test(tag)
const bundled='7.46.1'
function setting(name:string,value?:string){
  const path=join(app.getPath('userData'),name+'.txt')
  if(value!==undefined) writeFileSync(path,value)
  try{return readFileSync(path,'utf8').trim()}catch{return ''}
}
const vendor=()=>join(app.getPath('userData'),'xcsoar-builds')
export function selected(){
  const v=setting('xcsoar')
  return validTag(v)&&process.platform==='win32'?localXCSoar(join(vendor(),v,'XCSoar.exe')):undefined
}
export function registerUpdates(root:string,isOpen:()=>boolean){
 const config=()=>({app:app.getVersion(),repo:setting('repository')||__SL_REPO__,
    xc:selected()?setting('xcsoar').replace(/^v/,''):process.platform==='win32'?bundled:'System',
    windows:process.platform==='win32',custom:!!selected()})
 ipcMain.handle('versions',async(_,action:string,source:string)=>{
   if(action==='config')return config()
   if(action==='restore'){
      if(isOpen()) throw Error('Close XCSoar before switching versions.')
      setting('xcsoar','')
      return config()
   }
   if(!['app','xc','install','visitApp','visitXc'].includes(action))throw Error('Unknown action')
   const isApp=action==='app'||action==='visitApp'
   if(typeof source!=='string'||source.length>220) throw Error('Invalid repository')
   const repo=isApp?source.trim():'XCSoar/XCSoar'
   if(!validRepo(repo))throw Error('Enter the GitHub owner/repository for Soaring Lab.')
   if(action.startsWith('visit')){
     await shell.openExternal('https://github.com/'+repo+'/releases/latest')
     return config()
   }
   const res=await fetch('https://api.github.com/repos/'+repo+'/releases/latest',{headers:{'User-Agent':'Soaring-Lab'},redirect:'error',signal:AbortSignal.timeout(15000)})
   if(!res.ok)throw Error(res.status===404?'No public stable release found for '+repo:'GitHub returned '+res.status)
   const release=await res.json()
   const tag=release.tag_name
   if(!validTag(tag)||release.draft||release.prerelease)throw Error('Expected a stable numeric version.')
   if(isApp)setting('repository',repo)
   const current=isApp?config().app:config().xc
   const order=(v:string)=>v.replace(/^v/,'').split('.').concat('0').slice(0,3).reduce((a,n)=>10000*a+Number(n),0)
   const newer=current==='System'||order(tag)>order(current)
   if(action==='install'&&newer&&process.platform==='win32'){
     if(isOpen())throw Error('Close XCSoar before upgrading.')
     if(tag!==source)throw Error('Release changed. Check again.')
     const reply=await dialog.showMessageBox({type:'question',message:'Install XCSoar '+tag+' from GitHub?',detail:'Verify the official SHA-256 digest and use this copy on the next launch. The bundled version stays available.',buttons:['Cancel','Install'],defaultId:0,cancelId:0})
     if(reply.response===1){
       await promisify(execFile)(pythonExecutable(root,app.isPackaged),['-I',join(root,'engine','upgrade.py'),vendor(),tag],{timeout:140000,windowsHide:true})
       setting('xcsoar',tag)
       return {...config(),latest:tag,newer:false}
     }
   }
   return {...config(),latest:tag,newer}
 })
}
