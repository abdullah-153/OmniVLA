const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('overlayAPI', {
  setIgnoreMouseEvents: (ignore, forward = false) =>
    ipcRenderer.send('set-ignore-mouse-events', ignore, { forward }),
  setOverlayActive: (active) =>
    ipcRenderer.send('set-overlay-active', Boolean(active)),
  setInteractiveFocus: (focusable) =>
    ipcRenderer.send('set-interactive-focus', Boolean(focusable)),
});
