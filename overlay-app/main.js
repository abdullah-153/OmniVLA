const { app, BrowserWindow, screen, ipcMain } = require('electron');
const path = require('path');

const OVERLAY_URL = 'http://127.0.0.1:8000/overlay/index.html';
const gotSingleInstanceLock = app.requestSingleInstanceLock();
if (!gotSingleInstanceLock) {
  app.quit();
}
let win;
let overlayActive = false;
let hideTimer = null;
let zOrderGuardTimer = null;

function computeOverlayBounds() {
  const primaryDisplay = screen.getPrimaryDisplay();
  const work = primaryDisplay.workArea || primaryDisplay.bounds;
  const full = primaryDisplay.bounds || work;
  // Avoid matching exact fullscreen physical monitor dimensions on Windows,
  // where borderless transparent Chromium windows can hit DWM swapchain bugs.
  let width = work.width;
  let height = work.height;
  if (width >= full.width && height >= full.height) {
    height = Math.max(200, full.height - 1);
  }
  return { x: work.x, y: work.y, width, height };
}

function applyTopmostOverlayState() {
  if (!win || win.isDestroyed()) return;
  try {
    win.setContentProtection(true);
    win.setAlwaysOnTop(true, 'screen-saver', 1);
    win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
    win.moveTop();
  } catch (err) {
    console.error('[Overlay] Failed to assert topmost state:', err);
  }
}

function revealOverlay() {
  if (!win || win.isDestroyed()) return;
  if (hideTimer) {
    clearTimeout(hideTimer);
    hideTimer = null;
  }
  try {
    win.setBounds(computeOverlayBounds());
    if (typeof win.setOpacity === 'function') win.setOpacity(1);
  } catch (_) {}
  applyTopmostOverlayState();
  if (!win.isVisible()) {
    win.showInactive();
    applyTopmostOverlayState();
  }
  if (!zOrderGuardTimer) {
    zOrderGuardTimer = setInterval(() => {
      if (overlayActive) applyTopmostOverlayState();
    }, 2000);
  }
}

function hideOverlay() {
  if (zOrderGuardTimer) {
    clearInterval(zOrderGuardTimer);
    zOrderGuardTimer = null;
  }
  if (!win || win.isDestroyed()) return;
  if (hideTimer) clearTimeout(hideTimer);
  hideTimer = setTimeout(() => {
    hideTimer = null;
    if (!overlayActive && win && !win.isDestroyed()) {
      try {
        win.setFocusable(false);
        win.setIgnoreMouseEvents(true, { forward: true });
      } catch (_) {}
    }
  }, 280);
}

function loadOverlayPage() {
  if (!win || win.isDestroyed()) return;
  win.loadURL(OVERLAY_URL).catch(() => {});
}

function createWindow() {
  const { x, y, width, height } = computeOverlayBounds();

  win = new BrowserWindow({
    width,
    height,
    x,
    y,
    show: false,
    focusable: false,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    hasShadow: false,
    resizable: false,
    movable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true
    }
  });

  // Keep the safety overlay visible to the operator without feeding it back
  // into desktop captures. On Windows Electron maps this to
  // WDA_EXCLUDEFROMCAPTURE, so screenshots no longer need to hide/show the
  // window (which caused visible flicker on every reasoning step).
  win.setContentProtection(true);
  win.setAlwaysOnTop(true, 'screen-saver');
  win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });

  // Enable click-through
  win.setIgnoreMouseEvents(true, { forward: true });

  win.webContents.on('console-message', (_event, level, message, line, sourceId) => {
    if (level >= 2) {
      console.error(`[Overlay Console][${level}] ${message} (${sourceId}:${line})`);
    }
  });
  win.webContents.on('did-fail-load', (_event, code, description, validatedURL) => {
    console.error(`[Overlay] Load failed (${code}): ${description} -> ${validatedURL}`);
    setTimeout(loadOverlayPage, 1000);
  });
  win.webContents.on('render-process-gone', (_event, details) => {
    console.error('[Overlay] Renderer process gone:', details?.reason || 'unknown');
  });

  win.once('ready-to-show', () => {
    if (overlayActive) revealOverlay();
  });

  loadOverlayPage();
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', (event, url) => {
    if (url !== OVERLAY_URL) event.preventDefault();
  });

  win.on('closed', () => {
    if (hideTimer) clearTimeout(hideTimer);
    if (zOrderGuardTimer) clearInterval(zOrderGuardTimer);
    hideTimer = null;
    zOrderGuardTimer = null;
    win = null;
  });
}

// IPC listener for dynamically controlling ignoreMouseEvents
ipcMain.on('set-ignore-mouse-events', (event, ignore, options) => {
  if (win && !win.isDestroyed()) {
    win.setIgnoreMouseEvents(ignore, options);
  }
});

ipcMain.on('set-overlay-active', (_event, active) => {
  overlayActive = Boolean(active);
  if (overlayActive) {
    revealOverlay();
  } else {
    hideOverlay();
  }
});

ipcMain.on('set-interactive-focus', (_event, focusable) => {
  if (!win || win.isDestroyed()) return;
  const allowFocus = Boolean(focusable);
  win.setFocusable(allowFocus);
  if (allowFocus) {
    if (!win.isVisible()) win.showInactive();
    win.focus();
  }
});

app.whenReady().then(() => {
  createWindow();

  screen.on('display-metrics-changed', () => {
    if (!win || win.isDestroyed()) return;
    try {
      win.setBounds(computeOverlayBounds());
      if (overlayActive) applyTopmostOverlayState();
    } catch (_) {}
  });

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
