import { contextBridge, ipcRenderer } from 'electron'
import type { API } from '../shared/types'

const lab: API = {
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
}
contextBridge.exposeInMainWorld('lab', lab)
