const { app, BrowserWindow, Menu, Tray, screen } = require('electron');
const fs = require('node:fs');
const path = require('node:path');

const SERVER = process.env.LIVEMEME_SERVER || require('./config.json').server;
const POSITIONS = { center: 'Centre', tl: 'Haut gauche', tr: 'Haut droite', bl: 'Bas gauche', br: 'Bas droite' };

const settingsFile = path.join(app.getPath('userData'), 'settings.json');
let settings = { position: 'center' };
try {
  settings = { ...settings, ...JSON.parse(fs.readFileSync(settingsFile, 'utf8')) };
} catch {}

let win, tray;
let connected = false;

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
  tray.setToolTip('LiveMeme');
  refreshMenu();
  connect();
});

function connect() {
  const ws = new WebSocket(SERVER);
  ws.onopen = () => setConnected(true);
  ws.onmessage = (e) => win.webContents.executeJavaScript(`play(${e.data})`); // server JSON is a valid JS literal
  ws.onclose = () => {
    setConnected(false);
    setTimeout(connect, 3000);
  };
  // ponytail: no client-side heartbeat, a half-open socket stays "connected" until the OS notices; add one if it bites.
}

function setConnected(v) {
  if (connected === v) return;
  connected = v;
  refreshMenu();
}

function refreshMenu() {
  tray.setContextMenu(
    Menu.buildFromTemplate([
      { label: connected ? 'Connecté' : 'Connexion au serveur…', enabled: false },
      { type: 'separator' },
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
  settings.position = id;
  fs.writeFileSync(settingsFile, JSON.stringify(settings));
  win.webContents.executeJavaScript(`document.body.dataset.pos = ${JSON.stringify(id)}`);
}
