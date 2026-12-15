import { contextBridge, ipcRenderer } from 'electron'
import type { API } from '../shared/types'

const lab: API = {
  mirror:on=>ipcRenderer.invoke('mirror',on),
  field:()=>ipcRenderer.invoke('field'),
  region:(site,download)=>ipcRenderer.invoke('region',site,download),
  terrain:site=>ipcRenderer.invoke('terrain',site),
  setDay:d=>ipcRenderer.invoke('setDay',d),
  changeHints:n=>ipcRenderer.invoke('changeHints',n),
  weather:()=>ipcRenderer.invoke('weather'),
  task:points=>ipcRenderer.invoke('task',points),
  versions:(action,source='')=>ipcRenderer.invoke('versions',action,source),
  controls:action=>ipcRenderer.invoke('controls',action),
  status:()=>ipcRenderer.invoke('status'),
  assist:mode=>ipcRenderer.invoke('assist',mode),
  launch:settings=>ipcRenderer.invoke('launch',settings),
  custom:()=>ipcRenderer.invoke('custom'),
  replay: () => ipcRenderer.invoke('replay'),
  model: () => ipcRenderer.invoke('model'),
  xcsoar: (launch) => ipcRenderer.invoke('xcsoar', launch),
  reveal: () => ipcRenderer.invoke('reveal'),
  exportAircraft: () => ipcRenderer.invoke('export'),
  manageAircraft: () => ipcRenderer.invoke('manage-aircraft'),
  manageWeather: () => ipcRenderer.invoke('manage-weather'),
}
contextBridge.exposeInMainWorld('lab', lab)
