// The transparent overlay. main.ts drives it through window.play / skip / clearAll / configure,
// and watches document.title ('show' / 'idle') to show or hide the window.
{
  const IMAGE_MS = 6000;
  const VIDEO_MAX_MS = 5 * 60_000; // same cap as the server's downloads; also covers direct links and stalled videos
  const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
  const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

  type Media = HTMLImageElement | HTMLVideoElement;
  const queue: { m: Meme; el: Media }[] = [];
  const failed = new WeakSet<Media>();
  let busy = false;
  let volume = 0.7;
  let skipCurrent = () => {};
  let generation = 0; // bumped by clearAll() so memes still in their sync delay are dropped too

  document.body.dataset.pos = 'center';

  // main hides the window when nothing is on it: no compositing cost while idle.
  const onScreen = new Set<string>();
  window.visible = (what, on) => {
    if (on) onScreen.add(what);
    else onScreen.delete(what);
    document.title = onScreen.size ? 'show' : 'idle';
  };

  window.configure = (c) => {
    document.body.dataset.pos = c.position;
    volume = c.volume;
    document.body.dataset.volume = String(volume); // read by pest.ts
    const playing = document.querySelector<HTMLVideoElement>('#media video');
    if (playing) playing.volume = volume;
  };

  // Ctrl+Shift+X (local) and /stop (everyone): end the current meme, the queue goes on.
  window.skip = () => skipCurrent();

  // /clearqueue: end the current meme and drop everything waiting.
  window.clearAll = () => {
    generation++;
    queue.length = 0;
    skipCurrent();
  };

  // One per meme from the server. Media starts loading now, display waits `delay`
  // so every screen shows it at the same moment.
  window.play = (m) => {
    const el: Media = document.createElement(m.kind === 'video' ? 'video' : 'img');
    el.onerror = () => failed.add(el);
    if (el instanceof HTMLVideoElement) el.preload = 'auto';
    el.src = m.url;
    const g = generation;
    setTimeout(() => {
      if (g !== generation) return;
      queue.push({ m, el });
      if (!busy) next();
    }, m.delay);
  };

  async function next(): Promise<void> {
    const item = queue.shift();
    if (!item) {
      window.visible('meme', false);
      busy = false;
      return;
    }
    busy = true;
    const { m, el } = item;
    if (!failed.has(el)) {
      window.visible('meme', true);
      // Scale to fill the zone, low-res memes included (CSS max-* only shrinks).
      const w = el instanceof HTMLVideoElement ? el.videoWidth : el.naturalWidth;
      const h = el instanceof HTMLVideoElement ? el.videoHeight : el.naturalHeight;
      const [zw, zh] = document.body.dataset.pos === 'center' ? [0.6, 0.6] : [0.32, 0.36];
      el.style.width = w ? `${w * Math.min((innerWidth * zw) / w, (innerHeight * zh) / h)}px` : '';
      $('media').replaceChildren(el);
      const avatar = $<HTMLImageElement>('avatar');
      avatar.hidden = !m.author.avatar; // no broken-image icon for test memes
      avatar.src = m.author.avatar || '';
      $('name').textContent = m.author.name;
      $('caption').textContent = m.caption;
      $('card').classList.add('show');
      const skipped = new Promise<void>((r) => (skipCurrent = r));
      if (el instanceof HTMLVideoElement) {
        el.volume = volume;
        el.play().catch(() => {});
        const ended = new Promise<void>((r) => (el.onended = el.onerror = () => r()));
        await Promise.race([ended, sleep(VIDEO_MAX_MS), skipped]);
        el.pause();
      } else {
        await Promise.race([sleep(IMAGE_MS), skipped]);
      }
      skipCurrent = () => {};
      $('card').classList.remove('show');
      await sleep(250);
      $('media').replaceChildren();
    }
    return next();
  }
}
