import { contextBridge, ipcRenderer } from 'electron';

const api: PestApi = {
  hover: (on) => ipcRenderer.send('pest-hover', on),
  done: (id, how) => ipcRenderer.send('pest-done', id, how),
};
contextBridge.exposeInMainWorld('pestApi', api);
