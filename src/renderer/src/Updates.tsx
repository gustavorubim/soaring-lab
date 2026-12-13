import {useEffect,useState} from 'react'
import { X } from 'lucide-react'
import type {API} from '../../shared/types'
type Versions=Awaited<ReturnType<API['versions']>>
export function Updates({close}:{close:()=>void}){
 const [settings,set]=useState<Versions>()
 const [repo,edit]=useState('')
 const [busy,run]=useState(false)
 const [error,fail]=useState('')
 const [result,save]=useState<Record<string,Versions>>({})
 useEffect(()=>{window.lab.versions('config').then(s=>{set(s);edit(s.repo)})},[])
 async function check(action:string){
   run(true);fail('')
   const which=action==='install'||action==='restore'?'xc':action
   try{
    const response=await window.lab.versions(action,action==='install'?result.xc.latest:repo)
    set(response)
    if(!action.startsWith('visit'))save({...result,[which]:response})
   }catch(e){fail(String(e).split('Error: ').pop()!.slice(-200))}
   finally{run(false)}
 }
 return <div className="shade" onClick={close}>
  <article role="dialog" aria-label="Updates" onClick={e=>e.stopPropagation()}>
   <button className="close" aria-label="Close" onClick={close}><X/></button>
   <div className="kicker">SOFTWARE</div><h2>Updates</h2>
   {settings&&(['app','xc'] as const).map(key=>{
     const own=key==='app',version=result[key]?.latest,update=result[key]?.newer
     return <section key={key} className="update">
       <strong>{own?'Soaring Lab':'XCSoar'} · {settings[key]}</strong>
       {own&&<input aria-label="GitHub owner/repository" placeholder="GitHub owner/repository" value={repo} maxLength={200} onChange={e=>{edit(e.target.value);save({xc:result.xc})}}/>}
       {!own&&<p>{settings.custom?'Using a downloaded release.':settings.windows?'Bundled Windows version.':'Uses the locally installed application.'} Checks use public GitHub releases.</p>}
       {version&&<p>{update?'Available':'Latest release'} · {version}</p>}
       <div className="updateActions">
        <button className="local" disabled={busy} onClick={()=>check(key)}>Check {own?'Soaring Lab':'XCSoar'}</button>
        {update&&<button className="primary" disabled={busy} onClick={()=>check(own?'visitApp':settings.windows?'install':'visitXc')}>{!own&&settings.windows?'Upgrade':'Open release'}</button>}
        {!own&&settings.custom&&<button disabled={busy} onClick={()=>check('restore')}>Restore bundled</button>}
       </div>
     </section>
   })}
   {busy&&<p>Contacting GitHub…</p>}
   {error&&<p role="alert">{error}</p>}
  </article>
 </div>
}
