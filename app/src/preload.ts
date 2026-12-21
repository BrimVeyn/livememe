import { contextBridge, ipcRenderer } from 'electron';

const api: LmApi = {
  state: () => ipcRenderer.invoke('state'),
  onState: (cb) => ipcRenderer.on('state', (_, s: LmState) => cb(s)),
  set: (key, value) => ipcRenderer.send('set', key, value),
  copy: (text) => ipcRenderer.send('copy', text),
  test: () => ipcRenderer.send('test'),
  openUpdate: () => ipcRenderer.send('open-update'),
};

contextBridge.exposeInMainWorld('lm', api);
