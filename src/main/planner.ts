import { app, dialog, ipcMain, nativeImage } from 'electron'
import { spawn, execFile } from 'node:child_process'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { promisify } from 'node:util'
import { mkdir, writeFile } from 'node:fs/promises'
import { pythonExecutable } from './engine'
import { taskXML } from '../shared/task'
import { Worker } from 'node:worker_threads'

// Only read the app-managed XCSoar client. The helper checks its PID,
// executable and window ownership on every capture and exits on pipe EOF.
function mirror(root:string,isOpen:()=>boolean){
  let worker:ReturnType<typeof spawn>|undefined
  let pending:((image:string)=>void)|undefined
  let idle:ReturnType<typeof setTimeout>
  function close(){
    const child=worker
    worker=undefined
    child?.stdin?.end()
    pending?.('')
    pending=undefined
    clearTimeout(idle)
  }
  app.on('before-quit',close)
  return (on:boolean)=>{
    if(!on||!isOpen()||process.platform!=='win32'){close();return ''}
    if(pending)return ''
    if(!worker){
      const child=spawn(join(root,app.isPackaged?'':'build','SoaringMirror.exe'),[],{windowsHide:true})
      worker=child
      const stopped=()=>{if(child===worker)close()}
      child.on('error',stopped).on('exit',stopped)
      child.stdin.on('error',stopped)
      let buffer=Buffer.alloc(0)
      child.stdout.on('data',(chunk:Buffer)=>{
        if(child!==worker||!pending)return
        buffer=Buffer.concat([buffer,chunk])
        if(buffer.length<8)return
        const width=buffer.readUInt32LE(0),height=buffer.readUInt32LE(4)
        if(width>2048||height>2048){close();return}
        if(buffer.length<8+width*height*4)return
        let url=''
        if(width&&height&&isOpen()){
          const image=nativeImage.createFromBitmap(buffer.subarray(8),{width,height})
          if(!image.isEmpty())url='data:image/jpeg;base64,'+image.toJPEG(87).toString('base64')
        }
        buffer=Buffer.alloc(0)
        pending(url)
        pending=undefined
      })
    }
    clearTimeout(idle)
    idle=setTimeout(close,4000)
    return new Promise<string>(resolve=>{pending=resolve;worker!.stdin!.write('?')})
  }
}

export function registerPlanner(root:string,isOpen:()=>boolean){
  const frame=mirror(root,isOpen)
  ipcMain.handle('mirror',(_,on)=>frame(on===true))
  ipcMain.handle('terrain',(_,site)=>{
    if(site!=='YPAD'&&site!=='LIMW')throw Error('Unknown region')
    return new Promise((resolve,reject)=>{
      const job=new Worker(join(root,'engine','terrain.cjs'),{
        workerData:{site,python:pythonExecutable(root,app.isPackaged),packaged:app.isPackaged}
      })
      job.once('message',resolve)
      job.once('error',reject)
      job.once('exit',()=>reject(Error('No terrain returned')))
    })
  })
  ipcMain.handle('region',async(_,site,download)=>{
    if(site!=='YPAD'&&site!=='LIMW')throw Error('Unknown region')
    const {stdout}=await promisify(execFile)(pythonExecutable(root,app.isPackaged),
      ['-I',join(root,'engine','region.py'),site,...(download===true?['--download']:[])],
      {windowsHide:true,timeout:90000,maxBuffer:5*1024*1024})
    const map=JSON.parse(stdout)
    if(map?.error)throw Error(map.error)
    return map
  })
  ipcMain.handle('task',async(_,points)=>{
    const xml=taskXML(points)
    const name='Soaring Lab '+new Date().toISOString().slice(0,19).replaceAll(':','-')+'.tsk'
    const answer=await dialog.showMessageBox({type:'question',message:'Save task to XCSoar?',
      detail:name+'\n\nOpen the saved task from XCSoar’s task manager. The current task will stay active until you load this one.',
      buttons:['Cancel','Save task'],cancelId:0,defaultId:1})
    if(answer.response!==1)return ''
    const dest=join(process.env.LOCALAPPDATA||homedir(),'SoaringLab','XCSoarData')
    await mkdir(dest,{recursive:true})
    await writeFile(join(dest,name),xml,{flag:'wx'})
    return name
  })
}
