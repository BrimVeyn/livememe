const { app, BrowserWindow, Menu, Tray, clipboard, globalShortcut, ipcMain, nativeTheme, screen, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');

const SERVER = process.env.LIVEMEME_SERVER || require('./config.json').server;
const REPO = 'nbardavid/livememe'; // GitHub releases = updates
const SKIP_KEY = 'Control+Shift+X';

const settingsFile = path.join(app.getPath('userData'), 'settings.json');
let settings = { position: 'center', volume: 0.7, muted: false, displayId: null };
try {
  settings = { ...settings, ...JSON.parse(fs.readFileSync(settingsFile, 'utf8')) };
} catch {}

let overlay, prefs, tray;
let link = { state: 'connecting', code: '' }; // connecting | code | linked
let update = null; // { version, url } when a newer macOS build exists
let prefsShownOnce = false;

if (!app.requestSingleInstanceLock()) app.quit();
app.on('second-instance', openPrefs);
app.dock?.hide();
nativeTheme.themeSource = 'dark'; // dark title bar on the settings window
app.on('window-all-closed', () => {}); // live in the tray
app.on('will-quit', () => globalShortcut.unregisterAll());

app.whenReady().then(() => {
  // Transparent, click-through window over a whole screen, always there:
  // showing a meme is just DOM, no window to open.
  overlay = new BrowserWindow({
    ...screen.getPrimaryDisplay().workArea,
    transparent: true,
    frame: false,
    hasShadow: false,
    focusable: false,
    skipTaskbar: true,
    resizable: false,
    ...(process.platform === 'darwin' && { type: 'panel' }),
    webPreferences: { autoplayPolicy: 'no-user-gesture-required' },
  });
  overlay.setIgnoreMouseEvents(true);
  overlay.setAlwaysOnTop(true, 'screen-saver');
  overlay.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  overlay.loadFile('overlay.html');
  overlay.webContents.on('did-finish-load', applySettings);
  for (const e of ['display-added', 'display-removed', 'display-metrics-changed']) screen.on(e, () => (applySettings(), pushState()));

  tray = new Tray(path.join(__dirname, process.platform === 'darwin' ? 'iconTemplate.png' : 'icon.png'));
  tray.setToolTip('LiveMeme');
  refreshMenu();
  connect();
  if (!globalShortcut.register(SKIP_KEY, skip)) console.error(`shortcut ${SKIP_KEY} already taken`);
  checkUpdates();
  setInterval(checkUpdates, 6 * 3600_000);
});

const run = (js) => overlay.webContents.executeJavaScript(js);
const skip = () => run('skip()');

function connect() {
  const ws = new WebSocket(SERVER);
  ws.onopen = () => ws.send(JSON.stringify({ type: 'hello', token: settings.token }));
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.type === 'meme') run(`play(${e.data})`); // server JSON is a valid JS literal
    if (msg.type === 'stop') skip();
    if (msg.type === 'clear') run('clearAll()');
    if (msg.type === 'code') {
      setLink({ state: 'code', code: msg.code });
      if (!prefsShownOnce) openPrefs(); // first launch: show how to link
    }
    if (msg.type === 'linked') {
      if (msg.token) saveSettings({ token: msg.token });
      setLink({ state: 'linked', code: '' });
    }
  };
  ws.onclose = () => {
    setLink({ state: 'connecting', code: '' });
    setTimeout(connect, 3000);
  };
  // ponytail: no client-side heartbeat, a half-open socket stays "connected" until the OS notices; add one if it bites.
}

function setLink(next) {
  link = next;
  refreshMenu();
  pushState();
}

function saveSettings(patch) {
  Object.assign(settings, patch);
  fs.writeFileSync(settingsFile, JSON.stringify(settings));
}

function currentDisplay() {
  return screen.getAllDisplays().find((d) => d.id === settings.displayId) ?? screen.getPrimaryDisplay();
}

function applySettings() {
  overlay.setBounds(currentDisplay().workArea);
  run(`configure(${JSON.stringify({ position: settings.position, volume: settings.muted ? 0 : settings.volume })})`);
}

const STATUS = {
  connecting: 'Connexion au serveur…',
  code: 'Pas encore relié à Discord',
  linked: 'Connecté, mèmes affichés en vocal',
};

function refreshMenu() {
  tray.setContextMenu(
    Menu.buildFromTemplate([
      { label: STATUS[link.state], enabled: false },
      ...(link.state === 'code' ? [{ label: 'Relier à Discord…', click: openPrefs }] : []),
      { type: 'separator' },
      { label: 'Couper le mème en cours', accelerator: SKIP_KEY, click: skip },
      { label: 'Son coupé', type: 'checkbox', checked: settings.muted, click: (i) => setSetting('muted', i.checked) },
      { label: 'Réglages…', click: openPrefs },
      ...(update ? [{ label: `Télécharger la version ${update.version}`, click: () => shell.openExternal(update.url) }] : []),
      { type: 'separator' },
      { label: 'Quitter', click: () => app.quit() },
    ]),
  );
}

// --- Settings window ---------------------------------------------------------

function openPrefs() {
  prefsShownOnce = true;
  if (prefs) return prefs.show(), prefs.focus();
  prefs = new BrowserWindow({
    width: 380,
    height: 600,
    useContentSize: true,
    show: false,
    resizable: false,
    fullscreenable: false,
    title: 'LiveMeme',
    backgroundColor: '#16161a',
    webPreferences: { preload: path.join(__dirname, 'preload.js') },
  });
  prefs.setMenuBarVisibility(false);
  prefs.loadFile('settings.html');
  // Fit the window to its content once rendered.
  prefs.once('ready-to-show', async () => {
    prefs.setContentSize(380, await prefs.webContents.executeJavaScript('document.body.scrollHeight'));
    prefs.show();
  });
  prefs.on('closed', () => (prefs = null));
  app.focus({ steal: true });
}

function state() {
  return {
    link,
    settings: { position: settings.position, volume: settings.volume, muted: settings.muted, displayId: currentDisplay().id },
    displays: screen.getAllDisplays().map((d, i) => ({
      id: d.id,
      label: (d.label || `Écran ${i + 1}`).replace('Built-in Retina Display', 'Écran intégré'),
    })),
    openAtLogin: app.getLoginItemSettings().openAtLogin,
    version: app.getVersion(),
    update,
  };
}

function pushState() {
  prefs?.webContents.send('state', state());
}

function setSetting(key, value) {
  if (key === 'openAtLogin') app.setLoginItemSettings({ openAtLogin: !!value });
  else if (key === 'position' && ['center', 'tl', 'tr', 'bl', 'br'].includes(value)) saveSettings({ position: value });
  else if (key === 'displayId') saveSettings({ displayId: Number(value) });
  else if (key === 'volume') saveSettings({ volume: Math.min(1, Math.max(0, Number(value))) });
  else if (key === 'muted') saveSettings({ muted: !!value });
  else return;
  applySettings();
  refreshMenu();
  pushState();
}

const TEST_IMAGE =
  'data:image/svg+xml,' +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450"><rect width="800" height="450" fill="#ff5a36"/><text x="400" y="250" font-family="sans-serif" font-size="64" font-weight="800" fill="#fff" text-anchor="middle">LiveMeme</text></svg>`,
  );

ipcMain.handle('state', state);
ipcMain.on('set', (_, key, value) => setSetting(key, value));
ipcMain.on('copy', (_, text) => clipboard.writeText(String(text)));
ipcMain.on('test', () =>
  run(`play(${JSON.stringify({ kind: 'image', url: TEST_IMAGE, caption: 'Ça s’affichera ici', author: { name: 'Test' }, delay: 0 })})`),
);
ipcMain.on('open-update', () => update && shell.openExternal(update.url));

// --- Updates -----------------------------------------------------------------

function checkUpdates() {
  if (!app.isPackaged) return;
  if (process.platform === 'win32') {
    // Downloads in the background, installs when the app quits.
    return require('electron-updater').autoUpdater.checkForUpdatesAndNotify().catch(() => {});
  }
  // macOS refuses to self-update an unsigned app, so we point to the download instead.
  fetch(`https://api.github.com/repos/${REPO}/releases/latest`)
    .then((r) => r.json())
    .then((r) => {
      const version = r.tag_name?.replace(/^v/, '');
      if (!version || version.localeCompare(app.getVersion(), undefined, { numeric: true }) <= 0) return;
      update = { version, url: r.html_url };
      refreshMenu();
      pushState();
    })
    .catch(() => {});
}
