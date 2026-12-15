import { app, dialog, ipcMain, shell } from 'electron'
import { readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { applyInstallation, findRoots, inspect, inspectWeather, installWeather } from './installation'

async function chooseRoot() {
  const home=app.getPath('home')
  const last=join(app.getPath('userData'),'simulator-root.txt')
  const prefs=process.platform==='win32' ? process.env.LOCALAPPDATA || join(home,'AppData','Local')
    : process.platform==='darwin' ? join(home,'Library','Preferences') : join(home,'.x-plane')
  const read=(file:string)=>readFile(file,'utf8').catch(()=>'')
  const paths=await findRoots([
    await read(last), ...(await read(join(prefs,'x-plane_install_12.txt'))).split(/\r?\n/),
    join(app.getPath('desktop'),'X-Plane 12'),join(home,'X-Plane 12'),
    ...(process.platform==='win32'?['C:/X-Plane 12',join(process.env['ProgramFiles(x86)']||'C:/Program Files (x86)','Steam','steamapps','common','X-Plane 12')]:[])
  ])
  if(paths.length) {
    const {response}=await dialog.showMessageBox({type:'question',message:'Choose an X-Plane 12 installation',
      detail:paths.map((path,i)=>(i+1)+'. '+path).join('\n'),buttons:['Cancel',...paths.map((_,i)=>'Use '+(i+1)),'Browse…'],
      cancelId:0,defaultId:1})
    if(!response)return
    if(paths[response-1])return {path:paths[response-1],last}
  }
  const pick=await dialog.showOpenDialog({title:'Choose the X-Plane 12 folder',properties:['openDirectory']})
  if(!pick.canceled)return {path:pick.filePaths[0],last}
}

async function manage(root:string) {
  const selected=await chooseRoot()
  if(!selected)return ''
  const source=join(root,'aircraft','JS3')
  const manifest=JSON.parse(await readFile(app.isPackaged?join(root,'aircraft','manifest.json'):join(root,'build','aircraft.json'),'utf8'))
  const scan=await inspect(selected.path,manifest)
  await writeFile(selected.last,selected.path)
  const {installed,revision,changed,extras,latest,backups,target}=scan
  const buttons=['Close']
  if(!installed)buttons.push('Install')
  else if(changed.length || revision!==manifest.revision)buttons.push('Repair / update')
  if(latest)buttons.push('Restore latest','Show backups')
  if(installed)buttons.push('Remove')
  const summary=installed ? (changed.length?changed.length+' missing or changed files':manifest.files.length+' aircraft files verified') : 'Install both JS3 variants'
  const {response}=await dialog.showMessageBox({type:'info',message:summary,buttons,defaultId:0,cancelId:0,
    detail:[target,'Bundled '+manifest.revision+(installed?'  ·  Installed '+revision+'  ·  '+extras.length+' additional files':''),
      ...changed.slice(0,5),changed.length>5?'…':'',latest?'Latest backup from '+new Date(Number(latest.split('-')[1])).toLocaleString():''
    ].filter(Boolean).join('\n')})
  const choice=buttons[response]
  if(!response)return summary
  if(choice==='Show backups')return shell.openPath(backups)
  const action=choice==='Remove'?'remove':choice==='Restore latest'?'restore':'install'
  const explanation=action==='restore'?'Restore the complete previous folder, including its preferences and custom artwork.':
    action==='remove'?'Move the complete JS3 folder out of X-Plane’s aircraft list.':
    'Install the bundled aircraft files. Additional files such as liveries and preferences carry over. Edits to bundled files stay in the backup.'
  const confirm=await dialog.showMessageBox({type:'question',message:choice+' JS3 and JS3 RES?',
    detail:[target,'Close X-Plane before continuing.',explanation,installed?'The current folder will be saved in '+backups+'.':''].filter(Boolean).join('\n\n'),
    buttons:['Cancel',choice],defaultId:0,cancelId:0})
  if(confirm.response!==1)return ''
  const live=await fetch('http://127.0.0.1:8086/api/v3/datarefs?limit=1',{signal:AbortSignal.timeout(1800),redirect:'error'})
    .then(()=>true).catch(()=>false)
  if(live)throw Error('Close X-Plane before changing the aircraft.')
  const result=await applyInstallation(selected.path,source,manifest,action,scan)
  if(action==='remove')return 'Moved the JS3 to '+result.backup
  return (action==='restore'?'Restored ':'Installed and verified ')+result.target
}
export function registerHangar(root:string){
  let busy=false
  ipcMain.handle('manage-weather',async()=>{
    if(busy)throw Error('An installation is already open.')
    busy=true
    try{
      const selected=await chooseRoot()
      if(!selected)return ''
      const manifest=JSON.parse(await readFile(app.isPackaged?join(root,'aircraft','manifest.json'):join(root,'build','aircraft.json'),'utf8'))
      const {installed,target,changed,incompatible}=await inspectWeather(selected.path,manifest)
      const buttons=['Cancel']
      if(!incompatible&&(!installed||changed.length))buttons.push(installed?'Update':'Install')
      if(installed)buttons.push('Remove')
      const choice=await dialog.showMessageBox({message:installed&&!changed.length?'Global weather verified':'Global glider weather',
        detail:target+'\n\n'+(incompatible?'Update your JS3 first using Install & manage. ':'')+
          'Close X-Plane before changing the plugin. Supports the stock ASK 21 and aircraft flagged as gliders. Existing plugin files are backed up.',
        buttons,defaultId:0,cancelId:0})
      if(!choice.response)return ''
      if(await fetch('http://127.0.0.1:8086/api/v3/datarefs?limit=1',{signal:AbortSignal.timeout(1800),redirect:'error'}).then(()=>true,()=>false))
        throw Error('Close X-Plane before changing the plugin.')
      await writeFile(selected.last,selected.path)
      return await installWeather(selected.path,join(root,'aircraft','JS3'),manifest,buttons[choice.response]==='Remove')
    }finally{busy=false}
  })
  ipcMain.handle('manage-aircraft',async()=>{
    if(busy)throw Error('An installation is already open.')
    busy=true
    try{return await manage(root)}finally{busy=false}
  })
}
