const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('lm', {
  state: () => ipcRenderer.invoke('state'),
  onState: (cb) => ipcRenderer.on('state', (_, s) => cb(s)),
  set: (key, value) => ipcRenderer.send('set', key, value),
  copy: (text) => ipcRenderer.send('copy', text),
  test: () => ipcRenderer.send('test'),
  openUpdate: () => ipcRenderer.send('open-update'),
});
