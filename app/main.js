const { app, BrowserWindow, Menu, Tray, clipboard, globalShortcut, ipcMain, nativeTheme, screen, shell } = require('electron');
const fs = require('node:fs');
const os = require('node:os');
const { spawn } = require('node:child_process');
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
let update = null; // { version, url, dmg, installing } when a newer macOS build exists
let prefsShownOnce = false;
let showing = false; // a meme is on screen

if (!app.requestSingleInstanceLock()) app.quit();
app.on('second-instance', openPrefs);
app.dock?.hide();
nativeTheme.themeSource = 'dark'; // dark title bar on the settings window
app.on('window-all-closed', () => {}); // live in the tray
app.on('will-quit', () => globalShortcut.unregisterAll());

app.whenReady().then(() => {
  // Launch at login is on by default (first run of a packaged build); the switch can turn it off.
  if (app.isPackaged && settings.loginDefaultApplied === undefined) {
    app.setLoginItemSettings({ openAtLogin: true });
    saveSettings({ loginDefaultApplied: true });
  }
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
    show: false, // shown only while a meme plays, see page-title-updated below
    ...(process.platform === 'darwin' && { type: 'panel' }),
    // backgroundThrottling off: memes preload while the window is still hidden.
    webPreferences: { autoplayPolicy: 'no-user-gesture-required', backgroundThrottling: false },
  });
  overlay.setIgnoreMouseEvents(true);
  overlay.setAlwaysOnTop(true, 'screen-saver');
  overlay.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  overlay.loadFile('overlay.html');
  overlay.webContents.on('did-finish-load', applySettings);
  // overlay.html sets its title to 'show' / 'idle' around each meme.
  overlay.on('page-title-updated', (e, title) => {
    e.preventDefault();
    showing = title === 'show';
    if (showing) overlay.showInactive();
    else overlay.hide();
  });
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
      ...(update ? [{ label: update.installing ? 'Mise à jour…' : `Mettre à jour (${update.version})`, enabled: !update.installing, click: () => installUpdate() }] : []),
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
ipcMain.on('open-update', () => installUpdate());

// --- Updates -----------------------------------------------------------------

// Updates install by themselves, between two memes: the app restarts in about a second.
function whenIdle(fn) {
  if (showing) return setTimeout(() => whenIdle(fn), 30_000);
  fn();
}

let winUpdaterReady = false;
function checkUpdates() {
  if (!app.isPackaged) return;
  if (process.platform === 'win32') {
    const { autoUpdater } = require('electron-updater');
    if (!winUpdaterReady) {
      winUpdaterReady = true;
      autoUpdater.on('update-downloaded', () => whenIdle(() => autoUpdater.quitAndInstall(true, true)));
    }
    return autoUpdater.checkForUpdates().catch(() => {});
  }
  // macOS: unsigned, so no Squirrel; installUpdate() swaps the .app itself.
  fetch(`https://api.github.com/repos/${REPO}/releases/latest`)
    .then((r) => r.json())
    .then((r) => {
      const version = r.tag_name?.replace(/^v/, '');
      if (!version || version.localeCompare(app.getVersion(), undefined, { numeric: true }) <= 0) return;
      const dmg = r.assets?.find((a) => a.name.endsWith(`mac-${process.arch}.dmg`))?.browser_download_url;
      update = { version, url: r.html_url, dmg };
      refreshMenu();
      pushState();
      whenIdle(() => installUpdate({ auto: true }));
    })
    .catch(() => {});
}

// macOS: download the new .dmg, then a detached shell waits for us to quit,
// swaps the .app in place and reopens it. Downloaded by the app (not a browser),
// so no quarantine flag and no Gatekeeper prompt. Falls back to the release page
// when the bundle can't be replaced (translocated or read-only location).
async function installUpdate({ auto = false } = {}) {
  if (!update || update.installing) return;
  const bundle = path.resolve(app.getPath('exe'), '../../..');
  const writable = (() => {
    try {
      fs.accessSync(path.dirname(bundle), fs.constants.W_OK);
      return true;
    } catch {
      return false;
    }
  })();
  if (!update.dmg || !bundle.endsWith('.app') || bundle.includes('/AppTranslocation/') || !writable) {
    // Can't swap in place: leave the menu/settings button, open the page only on a click.
    return auto ? undefined : shell.openExternal(update.url);
  }
  update.installing = true;
  refreshMenu();
  pushState();
  try {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'livememe-update-'));
    const dmg = path.join(dir, 'update.dmg');
    const res = await fetch(update.dmg);
    if (!res.ok) throw new Error(`download ${res.status}`);
    fs.writeFileSync(dmg, Buffer.from(await res.arrayBuffer()));
    // $1 pid, $2 temp dir, $3 dmg, $4 bundle. The old app is only removed once the new one is copied.
    const script = `
      while kill -0 "$1" 2>/dev/null; do sleep 0.2; done
      if hdiutil attach -nobrowse -readonly -mountpoint "$2/mnt" "$3" >/dev/null; then
        app=$(ls -d "$2"/mnt/*.app | head -1)
        ditto "$app" "$4.new" && rm -rf "$4" && mv "$4.new" "$4"
        hdiutil detach "$2/mnt" -quiet
      fi
      open "$4"
      rm -rf "$2"`;
    spawn('/bin/sh', ['-c', script, 'sh', String(process.pid), dir, dmg, bundle], { detached: true, stdio: 'ignore' }).unref();
    app.quit();
  } catch (e) {
    console.error('update failed:', e.message);
    update.installing = false;
    refreshMenu();
    pushState();
    if (!auto) shell.openExternal(update.url);
  }
}
