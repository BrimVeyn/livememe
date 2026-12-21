// The settings window. The window is created hidden at launch and only shown/hidden afterwards,
// so this script runs once; render() is called on every state push from main.
{
  const { lm } = window;
  const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
  const volume = $<HTMLInputElement>('volume');
  const display = $<HTMLSelectElement>('display');
  const spots = document.querySelectorAll<HTMLButtonElement>('.spot');

  function showVolume() {
    const level = Math.round(Number(volume.value) * 100);
    $<HTMLOutputElement>('level').value = `${level} %`;
    volume.setAttribute('aria-valuetext', `${level} %`);
    volume.style.setProperty('--level', `${level}%`);
  }

  function renderLink(l: LinkState) {
    const link = $('link');
    const key = l.state + l.code;
    if (link.dataset.key === key) return;
    link.dataset.key = key;
    if (l.state === 'linked') {
      link.innerHTML = `
        <h2>Discord</h2>
        <div class="ok"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="m7 12 3 3 7-7"/></svg>Relié à ton compte</div>
        <p>Les mèmes s’affichent quand tu es dans un salon vocal du serveur.</p>`;
    } else if (l.state === 'code') {
      link.innerHTML = `
        <h2>Discord</h2>
        <p>Sur le serveur, tape <b>/lier</b> puis colle ce code.</p>
        <div class="row"><span class="code"></span>
          <button class="primary" id="copy"><svg viewBox="0 0 24 24"><rect x="8" y="8" width="13" height="13" rx="3"/><path d="M15 5q0-2-2-2H5Q3 3 3 5v8q0 2 2 2"/></svg>Copier le code</button>
        </div>`;
      link.querySelector('.code')!.textContent = l.code;
      $('copy').onclick = () => {
        lm.copy(l.code);
        $('copy').textContent = 'Copié !';
      };
    } else {
      link.innerHTML = '<h2>Discord</h2><p class="ok"><span class="dots"></span>Connexion au serveur…</p>';
    }
  }

  function renderDisplays(s: LmState) {
    const key = JSON.stringify([s.displays, s.settings.displayId]);
    if (display.dataset.key === key) return; // don't rebuild (and close) an open <select> for nothing
    display.dataset.key = key;
    display.replaceChildren(...s.displays.map((d) => new Option(d.label, String(d.id), false, d.id === s.settings.displayId)));
  }

  function render(s: LmState) {
    renderLink(s.link);
    renderDisplays(s);
    spots.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.pos === s.settings.position)));
    $<HTMLInputElement>('muted').checked = s.settings.muted;
    volume.value = String(s.settings.volume);
    volume.disabled = s.settings.muted;
    showVolume();
    $<HTMLInputElement>('login').checked = s.openAtLogin;
    $('version').textContent = `Version ${s.version}`;
    $('update').replaceChildren();
    if (s.update) {
      const b = document.createElement('button');
      b.textContent = s.update.installing ? 'Mise à jour…' : `Mettre à jour (${s.update.version})`;
      b.disabled = !!s.update.installing;
      b.onclick = lm.openUpdate;
      $('update').append(b);
    }
  }

  display.onchange = () => lm.set('displayId', Number(display.value));
  spots.forEach((b) => (b.onclick = () => lm.set('position', b.dataset.pos!)));
  $('test').onclick = lm.test;
  $<HTMLInputElement>('muted').onchange = (e) => lm.set('muted', (e.target as HTMLInputElement).checked);
  volume.oninput = () => {
    showVolume();
    lm.set('volume', Number(volume.value));
  };
  $<HTMLInputElement>('login').onchange = (e) => lm.set('openAtLogin', (e.target as HTMLInputElement).checked);

  lm.state().then(render);
  lm.onState(render);
}
