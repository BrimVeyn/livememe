const { app, BrowserWindow, Menu, Tray, globalShortcut, screen } = require('electron');
const fs = require('node:fs');
const path = require('node:path');

const SERVER = process.env.LIVEMEME_SERVER || require('./config.json').server;
const SKIP_KEY = 'Control+Shift+X';
const POSITIONS = { center: 'Centre', tl: 'Haut gauche', tr: 'Haut droite', bl: 'Bas gauche', br: 'Bas droite' };

const settingsFile = path.join(app.getPath('userData'), 'settings.json');
let settings = { position: 'center' };
try {
  settings = { ...settings, ...JSON.parse(fs.readFileSync(settingsFile, 'utf8')) };
} catch {}

let win, tray;
let status = 'Connexion au serveur…';

if (!app.requestSingleInstanceLock()) app.quit();
app.dock?.hide();
app.on('window-all-closed', () => {}); // live in the tray

app.whenReady().then(() => {
  // Transparent, click-through window over the whole screen, always there:
  // showing a meme is just DOM, no window to open.
  win = new BrowserWindow({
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
  win.setIgnoreMouseEvents(true);
  win.setAlwaysOnTop(true, 'screen-saver');
  win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  win.loadFile('overlay.html', { query: { position: settings.position } });

  tray = new Tray(path.join(__dirname, process.platform === 'darwin' ? 'iconTemplate.png' : 'icon.png'));
  refreshMenu();
  connect();
  if (!globalShortcut.register(SKIP_KEY, skip)) console.error(`shortcut ${SKIP_KEY} already taken`);
});
app.on('will-quit', () => globalShortcut.unregisterAll());

const skip = () => win.webContents.executeJavaScript('skip()');

function connect() {
  const ws = new WebSocket(SERVER);
  ws.onopen = () => ws.send(JSON.stringify({ type: 'hello', token: settings.token }));
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.type === 'meme') win.webContents.executeJavaScript(`play(${e.data})`); // server JSON is a valid JS literal
    if (msg.type === 'stop') skip();
    if (msg.type === 'clear') win.webContents.executeJavaScript('clearAll()');
    if (msg.type === 'code') setStatus(`Tape /lier ${msg.code} sur Discord`, msg.code);
    if (msg.type === 'linked') {
      if (msg.token) saveSettings({ token: msg.token });
      setStatus('Connecté (mèmes affichés quand tu es en vocal)');
    }
  };
  ws.onclose = () => {
    setStatus('Connexion au serveur…');
    setTimeout(connect, 3000);
  };
  // ponytail: no client-side heartbeat, a half-open socket stays "connected" until the OS notices; add one if it bites.
}

// The pairing code also sits in the macOS menu bar so nobody has to hunt for it.
function setStatus(text, code = '') {
  status = text;
  tray.setTitle(code && ` ${code}`);
  tray.setToolTip(`LiveMeme : ${text}`);
  refreshMenu();
}

function saveSettings(patch) {
  Object.assign(settings, patch);
  fs.writeFileSync(settingsFile, JSON.stringify(settings));
}

function refreshMenu() {
  tray.setContextMenu(
    Menu.buildFromTemplate([
      { label: status, enabled: false },
      { type: 'separator' },
      { label: 'Couper le mème en cours', accelerator: SKIP_KEY, click: skip },
      {
        label: 'Position',
        submenu: Object.entries(POSITIONS).map(([id, label]) => ({
          label,
          type: 'radio',
          checked: settings.position === id,
          click: () => setPosition(id),
        })),
      },
      {
        label: 'Lancer au démarrage',
        type: 'checkbox',
        checked: app.getLoginItemSettings().openAtLogin,
        click: (item) => app.setLoginItemSettings({ openAtLogin: item.checked }),
      },
      { type: 'separator' },
      { label: 'Quitter', click: () => app.quit() },
    ]),
  );
}

function setPosition(id) {
  saveSettings({ position: id });
  win.webContents.executeJavaScript(`document.body.dataset.pos = ${JSON.stringify(id)}`);
}
