// /nuisible: a pest lives on the target's screen until they click it LIVES times.
// The overlay stays click-through: main only catches the mouse while it is over the pest (pestApi.hover).
{
  // Layout of <kind>.webp, see art/build.sh. Clips are [first frame, count, fps].
  const CELL = 384;
  const COLS = 8;
  type Clip = 'walk' | 'idle' | 'fly' | 'dead' | 'stop' | 'open';
  interface Kind {
    size: number; // px on screen for a cell
    clips: Record<Exclude<Clip, 'stop' | 'open'>, [number, number, number]> & { stop?: [number, number, number]; open?: [number, number, number] };
    impact?: [number, number, number]; // first cell, frame count, fps. Each frame spans two cells.
    stride?: number; // px covered by one walk cycle: legs are whole cycles, so she always stops feet together
    bits: number[]; // frames that burst out when hit, in turn
    walk: number; // px/s, matches the stride so the feet don't slide
    flee: number;
  }
  const PILE = 103;
  const BURGER = 104;
  const BUGS = ['// TODO', 'as any', 'catch {}', '!important', '@ts-ignore', 'it.skip()'];
  const KINDS: Record<PestKind, Kind> = {
    // Three smash burgers per idle clip, one every 18 frames. See art/crotte.py.
    crotte: { size: 300, clips: { walk: [0, 24, 26], stop: [24, 8, 26], fly: [32, 16, 34], idle: [48, 54, 15], dead: [102, 1, 1] }, bits: [BURGER, PILE], stride: 78, walk: 78 * 26 / 24, flee: 117 * 34 / 16 },
    // art/build-gadget.sh packs walk, stop, idle, then the wide impact frames.
    gadget: { size: 300, clips: { walk: [0, 24, 30], stop: [24, 8, 30], idle: [32, 48, 15], fly: [0, 24, 48], dead: [32, 1, 1] }, impact: [80, 32, 15], bits: [], stride: 67.1, walk: 67.1 * 30 / 24, flee: 67.1 * 48 / 24 },
    pigeon: { size: 210, clips: { walk: [0, 16, 26], idle: [16, 24, 12], fly: [40, 12, 26], dead: [52, 1, 1] }, bits: [53], walk: 86, flee: 1000 },
    // No flight: 'fly' is a panicked run. 'idle' is the cigarette. 'stop' goes from walking to standing, and backwards to set off.
    brigitte: { size: 300, clips: { walk: [0, 24, 26], stop: [24, 8, 26], fly: [32, 16, 40], idle: [48, 48, 15], dead: [96, 1, 1] }, bits: [97, 98, 97, 99, 98], stride: 83.4, walk: 90.4, flee: 345 },
    // 'fly' is fleeing without his jar, 'open' getting the next one out of his pocket.
    warrox: { size: 300, clips: { walk: [0, 24, 26], idle: [24, 48, 15], fly: [72, 12, 20], open: [84, 40, 18], dead: [124, 1, 1] }, bits: [126], walk: 80, flee: 300 },
  };
  const STOP_AT = 0.3; // point of the walk cycle where 'stop' takes over, see STOP in art/brigitte.py
  const MOUTH = { x: 0.6, y: 0.34 }; // Brigitte's, in her cell
  const CONDOM = 98; // Brigitte's sachets, each its own colour; the next frame is one unwrapped
  const JAR = 125; // Warrox's, then its lid and its gold seal
  const LID = 127;
  const SEAL = 128;
  const SLAP = 0.62; // point of 'open' where the lid flies off, see art/warrox.py
  const NAMES: Record<PestKind, string> = { pigeon: 'Pigeon', brigitte: 'Brigitte', warrox: 'Warrox', gadget: 'Inspecteur', crotte: 'Petite crotte' };
  const LIVES = 3;
  const FEET = 0.86; // height of the feet in a cell

  const rand = (min: number, max: number) => min + Math.random() * (max - min);
  const el = <T extends HTMLElement>(tag: string, className: string) =>
    Object.assign(document.createElement(tag), { className }) as T;

  interface ActivePest {
    stop(how?: PestEnd): void;
    tick(now: number): void;
    over(): boolean;
    hit(): void;
  }
  const active = new Map<string, ActivePest>();
  const pending = new Map<string, (how?: PestEnd) => void>();
  const senders = el('div', 'pest-senders');
  let mouse = { x: -1e4, y: -1e4 };
  let hovering = false;
  let raf = 0;
  let audio: AudioContext;

  function updateHover(on: boolean) {
    if (on !== hovering) pestApi.hover((hovering = on));
  }

  function animate(now: number) {
    let over = false;
    for (const pest of active.values()) {
      pest.tick(now);
      if (pest.over()) over = true;
    }
    updateHover(over && active.size > 0);
    if (active.size) raf = requestAnimationFrame(animate);
  }

  const onMove = (e: MouseEvent) => (mouse = { x: e.clientX, y: e.clientY });
  const onDown = (e: MouseEvent) => {
    onMove(e);
    // Insertion order matches the stacking order in the DOM.
    let target: ActivePest | undefined;
    for (const pest of active.values()) if (pest.over()) target = pest;
    target?.hit();
  };

  window.pestEnd = (how, id) => {
    if (id !== undefined) {
      const stop = active.get(id)?.stop ?? pending.get(id);
      stop?.(how);
      return;
    }
    // The global shortcut and older servers can still dismiss the whole group.
    for (const pest of active.values()) pest.stop(how);
    for (const stop of pending.values()) stop(how);
  };

  window.pest = async ({ id, kind = 'pigeon', author, entry }) => {
    if (active.has(id) || pending.has(id)) return;
    const { size: SIZE, clips: CLIPS, bits: BITS, walk: WALK, flee: FLEE, stride, impact } = KINDS[kind];
    const flies = kind === 'pigeon';
    const drives = kind === 'warrox';
    const sheet = new Image();
    sheet.src = `${kind}.webp`;
    const stage = el('div', 'pest');
    const badge = el('div', 'from');
    const finish = () => {
      pending.delete(id);
      if (!active.delete(id)) return;
      stage.remove();
      badge.remove();
      if (active.size) return;
      cancelAnimationFrame(raf);
      removeEventListener('mousemove', onMove);
      removeEventListener('mousedown', onDown);
      senders.remove();
      audio.close();
      updateHover(false);
      window.visible('pest', false);
    };
    const report = (how: PestEnd) => pestApi.done(id, how);
    const stop = (how?: PestEnd) => {
      if (how && lives > 0) report(how);
      if (how || !stage.isConnected || deadAt || leaving) return finish();
      // Time is up: it flies away, out of reach.
      hitAt = 0;
      leaving = true;
      lives = 0;
      go(performance.now(), { x: x > innerWidth / 2 ? innerWidth + SIZE : -SIZE, y: flies ? -20 : y }, !drives, FLEE * 0.7);
    };
    pending.set(id, stop);

    // --- Sprite ---
    const canvas = el<HTMLCanvasElement>('canvas', 'bird');
    const px = Math.min(CELL, Math.round(SIZE * devicePixelRatio));
    const width = impact ? 2 : 1;
    canvas.width = width * px;
    canvas.height = px;
    canvas.style.height = `${SIZE}px`;
    canvas.style.width = `${width * SIZE}px`;
    const ctx = canvas.getContext('2d')!;
    const shadow = el('div', 'shadow');
    stage.append(shadow, canvas);
    if (author) {
      if (author.avatar) badge.append(Object.assign(new Image(), { src: author.avatar, alt: '' }));
      badge.append(`${NAMES[kind]} envoyé${kind === 'brigitte' || kind === 'crotte' ? 'e' : ''} par ${author.name}`);
    }
    const drawCell = (c: CanvasRenderingContext2D, i: number, size: number) => {
      c.clearRect(0, 0, size, size);
      c.drawImage(sheet, (i % COLS) * CELL, Math.floor(i / COLS) * CELL, CELL, CELL, 0, 0, size, size);
    };

    const OPEN_MS = CLIPS.open ? (CLIPS.open[1] / CLIPS.open[2]) * 1000 : 0;
    const STOP_MS = CLIPS.stop ? (CLIPS.stop[1] / CLIPS.stop[2]) * 1000 : 0;

    // --- State: x, y are where the feet stand ---
    let lives = LIVES;
    let clip: Clip = flies ? 'fly' : 'walk';
    let clipStart = 0;
    let drawn = -1;
    const fromLeft = entry ? entry !== 'right' : Math.random() < 0.5;
    let x = fromLeft ? -SIZE / 2 : innerWidth + SIZE / 2;
    let y = innerHeight * (flies ? 0.3 : rand(0.55, 0.9));
    let from = { x, y };
    let to = { x, y };
    let legStart = 0;
    let legMs = 0;
    let idleUntil = 0;
    let faceRight = fromLeft;
    let lift = 0;
    let spin = 0;
    let hitAt = 0;
    let deadAt = 0;
    let leaving = false;
    let hasJar = drives;

    const setClip = (c: Clip, now: number) => {
      if (clip === c) return;
      clip = c;
      clipStart = now;
    };
    const go = (now: number, dest: { x: number; y: number }, fly: boolean, speed: number) => {
      from = { x, y };
      to = dest;
      faceRight = to.x >= x;
      legStart = now;
      if (stride && !fly) {
        to.x = x + Math.max(1, Math.round(Math.abs(to.x - x) / stride)) * stride * (faceRight ? 1 : -1);
        if (clip === 'idle') legStart += STOP_MS; // sets off first
      }
      legMs = stride ? (Math.abs(to.x - x) / speed) * 1000 : Math.max(300, (Math.hypot(to.x - x, to.y - y) / speed) * 1000);
      idleUntil = 0;
      setClip(fly ? 'fly' : 'walk', now);
    };
    const spot = () => ({ x: rand(SIZE * 0.6, innerWidth - SIZE * 0.6), y: rand(SIZE * 1.2, innerHeight - 12) });
    const wander = (now: number) => {
      if (flies && Math.random() < 0.35) return go(now, spot(), true, 520);
      const step = rand(160, 460) * (x < innerWidth * 0.25 ? 1 : x > innerWidth * 0.75 ? -1 : Math.random() < 0.5 ? 1 : -1);
      const nextX = impact || kind === 'crotte' ? Math.max(SIZE * .6, Math.min(innerWidth - SIZE * .6, x + step)) : x + step;
      go(now, { x: nextX, y: Math.min(innerHeight - 12, Math.max(SIZE * 1.2, y + (flies ? rand(-40, 40) : rand(-15, 15)))) }, false, WALK);
    };
    const flee = (now: number) => {
      // Far side of the screen from where it was hit.
      const dest = spot();
      dest.x = x > innerWidth / 2 ? rand(SIZE * 0.6, innerWidth * 0.35) : rand(innerWidth * 0.65, innerWidth - SIZE * 0.6);
      if (drives) dest.x = x + (x > innerWidth / 2 ? -1 : 1) * rand(260, 420); // not far: he is not fast
      if (!flies) dest.y = Math.min(innerHeight - 12, Math.max(SIZE, y + rand(-60, 60)));
      go(now, dest, true, FLEE);
    };

    // --- Mouse ---
    const over = () => {
      if (!active.has(id)) return false;
      const dx = (mouse.x - x) / (SIZE * 0.36);
      const dy = (mouse.y - (y - lift - SIZE * 0.5)) / (SIZE * 0.46);
      return !hitAt && lives > 0 && dx * dx + dy * dy < 1;
    };
    const hit = () => {
      const now = performance.now();
      lives--;
      if (impact) {
        hitAt = now;
        squawk(!lives);
        if (!lives) report('killed');
        return;
      }
      feathers(lives ? 5 : 14);
      if (hasJar) piece(JAR, 74, 0.5);
      hasJar = false;
      if (lives) {
        squawk();
        flee(now);
      } else {
        report('killed');
        squawk(true);
        setClip('dead', now);
        deadAt = now;
        from = { x, y: y - lift };
        lift = 0;
      }
    };

    const feathers = (n: number) => {
      for (let i = 0; i < n; i++) {
        const bit = BITS[i % BITS.length];
        piece(bit, drives ? rand(22, 44) : kind === 'brigitte' && bit >= CONDOM ? 46 : 0);
      }
    };
    // One frame of the sheet thrown out of the pest. `size` in px, 0 for the stylesheet's. `high` is how far up it starts, in cells.
    const piece = (bit: number, size = 0, high = 0.55) => {
      const f = el<HTMLCanvasElement>('canvas', 'feather');
      f.width = f.height = size ? Math.max(96, size * 2) : 96;
      if (size) f.style.width = f.style.height = `${size}px`;
      drawCell(f.getContext('2d')!, bit, f.width);
      if (kind === 'brigitte' && bit === CONDOM) f.style.filter = `hue-rotate(${rand(0, 360)}deg)`;
      const cx = x - 24;
      const cy = y - lift - SIZE * high;
      const dx = rand(-130, 130);
      const up = rand(30, 130);
      const r = drives && bit !== BITS[0] ? 0 : rand(0, 360);
      stage.append(f);
      f.animate(
        [
          { transform: `translate(${cx}px, ${cy}px) rotate(${r}deg) scale(.5)`, opacity: 1, easing: 'ease-out' },
          { transform: `translate(${cx + dx}px, ${cy - up}px) rotate(${r + 90}deg) scale(1)`, opacity: 1, offset: 0.25, easing: 'ease-in-out' },
          { transform: `translate(${cx + dx * 0.6}px, ${cy + 60}px) rotate(${r - 30}deg) scale(1)`, opacity: 1, offset: 0.65, easing: 'ease-in-out' },
          { transform: `translate(${cx + dx * 1.3}px, ${cy + 200}px) rotate(${r + 60}deg) scale(1)`, opacity: 0 },
        ],
        { duration: flies ? rand(1300, 2100) : drives ? rand(2000, 2800) : rand(3200, 4600) },
      ).onfinish = () => f.remove();
    };

    // --- Sound: synthesized, no files ---
    const tone = (at: number, ms: number, f0: number, f1: number, gain: number, trill = 0) => {
      const volume = Number(document.body.dataset.volume ?? 0.7);
      if (!volume) return;
      const t = audio.currentTime + at / 1000;
      const d = ms / 1000;
      const osc = audio.createOscillator();
      const g = audio.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(f0, t);
      osc.frequency.exponentialRampToValueAtTime(f1, t + d);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(gain * volume, t + d * 0.25);
      g.gain.linearRampToValueAtTime(0, t + d);
      osc.connect(g).connect(audio.destination);
      if (trill) {
        const lfo = audio.createOscillator();
        const depth = audio.createGain();
        lfo.frequency.value = trill;
        depth.gain.value = f0 * 0.06;
        lfo.connect(depth).connect(osc.frequency);
        lfo.start(t);
        lfo.stop(t + d);
      }
      osc.start(t);
      osc.stop(t + d);
    };
    const coo = () => {
      tone(0, 170, 300, 340, 0.22, 24);
      tone(210, 480, 350, 390, 0.3, 26);
      tone(730, 260, 340, 280, 0.2, 22);
    };
    // One rattling smoker's cough.
    const cough = () => {
      for (const at of [0, 260, 440]) {
        tone(at, 130, 210, 95, 0.35, 48);
        tone(at + 15, 90, 480, 180, 0.12, 60);
      }
    };
    const pop = () => {
      tone(0, 50, 180, 90, 0.5);
      tone(45, 110, 420, 1250, 0.4);
    };
    const munch = () => {
      for (const at of [0, 190, 380]) tone(at, 120, 170, 120, 0.2, 40);
    };
    const squawk = (last = false) => {
      if (impact) {
        tone(0, 80, 180, 62, 0.3);
        return tone(65, 380, 780, 165, 0.23, 16);
      }
      if (drives) {
        // Two honks and a groan.
        for (const at of [0, 170]) tone(at, 130, 470, 465, 0.3);
        return tone(330, last ? 900 : 300, 210, last ? 60 : 130, 0.4, 12);
      }
      if (!flies) {
        tone(0, 160, 240, 330, 0.35, 18);
        return tone(160, last ? 900 : 260, 330, last ? 70 : 190, 0.35, 14);
      }
      tone(0, 110, 620, 880, 0.3);
      tone(110, last ? 750 : 160, 820, last ? 110 : 480, 0.3, 30);
    };

    // Petite crotte leaves a bug behind every couple of steps. Keep the trail
    // inside this pest's stage so even a shortcut removes it immediately.
    let lastDrop = x;
    let bug = 0;
    const drop = () => {
      if (Math.abs(x - lastDrop) < 92) return;
      lastDrop = x;
      const cx = x + (faceRight ? -1 : 1) * SIZE * 0.19;
      if (cx < 40 || cx > innerWidth - 40) return;
      const pile = el('div', 'pile');
      const sprite = el<HTMLCanvasElement>('canvas', '');
      sprite.width = sprite.height = 192;
      drawCell(sprite.getContext('2d')!, PILE, sprite.width);
      const label = el('code', '');
      label.textContent = BUGS[bug++ % BUGS.length];
      pile.append(sprite, label);
      pile.style.left = `${cx}px`;
      pile.style.top = `${y}px`;
      stage.insertBefore(pile, shadow);
      pile.animate([
        { transform: 'scale(0)' },
        { transform: 'scale(1.16, .86)', offset: 0.03 },
        { transform: 'scale(1)', offset: 0.06 },
        { opacity: 1, offset: 0.8 },
        { opacity: 0 },
      ], 7500).onfinish = () => pile.remove();
      tone(0, 110, 150, 48, 0.16, 26);
    };

    // Warrox licks his jar twice. Petite crotte takes three bites.
    const IDLE_MS = (CLIPS.idle[1] / CLIPS.idle[2]) * 1000;
    let munched = 0;
    const eat = (now: number) => {
      const cycle = (now - clipStart) / IDLE_MS;
      const bites = Math.floor(drives ? cycle * 2 + 0.4 : cycle * 3 + 0.5);
      if (bites > munched) munch();
      munched = bites;
    };
    const unwrap = (now: number) => {
      if (hasJar || now - clipStart < OPEN_MS * SLAP) return;
      hasJar = true;
      pop();
      piece(LID, 46, 0.62);
      piece(SEAL, 40, 0.62);
    };

    // --- Brigitte's smoke: the clip blows from 56 % to 88 % of each cycle ---
    let puffed = 0;
    let coughed = 0;
    const smoke = (now: number) => {
      if (now < clipStart) return;
      const cycle = (now - clipStart) / IDLE_MS;
      const k = cycle % 1;
      if (k > 0.92 && coughed !== Math.floor(cycle) + clipStart) {
        coughed = Math.floor(cycle) + clipStart;
        if (Math.random() < 0.5) cough();
      }
      if (k < 0.57 || k > 0.88 || now - puffed < 70) return;
      puffed = now;
      const side = faceRight ? 1 : -1;
      const px = x + (MOUTH.x - 0.5) * SIZE * side;
      const py = y + (MOUTH.y - FEET) * SIZE;
      const puff = el('div', 'puff');
      const far = rand(70, 150) * side;
      const up = rand(10, 60);
      stage.append(puff);
      puff.animate(
        [
          { transform: `translate(${px}px, ${py}px) scale(.25)`, opacity: 0.85, easing: 'ease-out' },
          { transform: `translate(${px + far}px, ${py - up}px) scale(1.1)`, opacity: 0.5, offset: 0.45, easing: 'ease-in-out' },
          { transform: `translate(${px + far * 1.25}px, ${py - up - rand(60, 130)}px) scale(2.1)`, opacity: 0 },
        ],
        { duration: rand(1500, 2300) },
      ).onfinish = () => puff.remove();
    };

    // --- Loop ---
    const tick = (now: number) => {
      if (hitAt && impact && now - hitAt >= 1000 * impact[1] / impact[2]) {
        hitAt = 0;
        if (lives) flee(now);
        else {
          setClip('dead', now);
          deadAt = now;
          from = { x, y };
        }
      }
      if (deadAt) {
        // Little hop while it tips over, then drops off the bottom of the screen head first.
        const t = (now - deadAt) / 1000;
        y = from.y - 420 * t + 1100 * t * t;
        const tip = Math.min(1, t / 0.45);
        spin = (faceRight ? 1 : -1) * (180 * tip * tip * (3 - 2 * tip) + Math.sin(t * 14) * 6 * tip);
        if (y - SIZE > innerHeight && !stage.querySelector('.feather')) return finish(); // lets the last pieces float down
      } else if (hitAt) {
        // Hold position while the impact plays.
      } else if (idleUntil) {
        if (now > idleUntil) wander(now);
        else if (clip === 'open') unwrap(now);
        else if (drives || kind === 'crotte') eat(now);
        else if (kind === 'brigitte') smoke(now);
      } else {
        const t = Math.min(1, Math.max(0, (now - legStart) / legMs));
        const e = flies && clip === 'fly' ? t * t * (3 - 2 * t) : t;
        x = from.x + (to.x - from.x) * e;
        y = from.y + (to.y - from.y) * e;
        lift = flies && clip === 'fly' ? Math.sin(Math.PI * t) * 110 : 0;
        if (kind === 'crotte' && !leaving) drop();
        if (t === 1 && leaving) return finish();
        if (t === 1 && drives && !hasJar) {
          setClip('open', now);
          idleUntil = now + OPEN_MS;
        } else if (t === 1) {
          munched = 0;
          setClip('idle', now);
          idleUntil = now + (flies ? rand(1100, 2600) : STOP_MS + IDLE_MS * (kind === 'crotte' || Math.random() < 0.6 ? 1 : 2));
          if (!flies) clipStart = now + STOP_MS;
          puffed = 0;
          if (flies && Math.random() < 0.7) coo();
        }
      }

      let frame: number;
      const wait = clip === 'idle' ? clipStart - now : legStart - now;
      if (hitAt && impact) {
        frame = impact[0] + 2 * Math.max(0, Math.floor((now - hitAt) * impact[2] / 1000));
      } else if (CLIPS.stop && (clip === 'idle' || clip === 'walk') && wait > 0) {
        const [first, count] = CLIPS.stop;
        const t = Math.min(count - 1, Math.floor((wait / STOP_MS) * count));
        frame = first + (clip === 'walk' ? t : count - 1 - t);
      } else {
        const [first, count, fps] = CLIPS[clip as 'walk'];
        const at = stride && clip === 'walk' ? ((now - legStart) / 1000) * fps + (kind === 'brigitte' ? STOP_AT * count : 0) : ((now - clipStart) / 1000) * fps;
        frame = first + (Math.floor(at) % count);
      }
      if (frame !== drawn) {
        drawn = frame;
        if (impact) {
          ctx.clearRect(0, 0, canvas.width, px);
          const cells = hitAt ? 2 : 1;
          ctx.drawImage(sheet, (frame % COLS) * CELL, Math.floor(frame / COLS) * CELL, CELL * cells, CELL,
            (canvas.width - cells * px) / 2, 0, cells * px, px);
        } else drawCell(ctx, frame, px);
      }
      const top = y - lift - SIZE * FEET;
      canvas.style.transform = `translate(${x - width * SIZE / 2}px, ${top}px) rotate(${spin}deg) scaleX(${faceRight ? 1 : -1})`;
      const far = 1 - lift / 220;
      shadow.style.transform = `translate(${x - 50}px, ${y - 11}px) scale(${far})`;
      shadow.style.opacity = deadAt ? '0' : String(0.9 * far);
    };

    try {
      await sheet.decode();
    } catch {
      if (pending.get(id) === stop) finish();
      return;
    }
    if (pending.get(id) !== stop) return;
    pending.delete(id);
    if (!active.size) {
      audio = new AudioContext();
      document.body.append(senders);
      window.visible('pest', true);
      addEventListener('mousemove', onMove);
      addEventListener('mousedown', onDown);
      raf = requestAnimationFrame(animate);
    }
    active.set(id, { stop, tick, over, hit });
    if (author) senders.append(badge);
    document.body.append(stage);
    const now = performance.now();
    clipStart = now;
    // Separate entry lanes for /gang. The inspector walks up from below.
    if (entry === 'bottom') {
      x = innerWidth / 2 - 2 * (stride ?? 0);
      y = innerHeight + SIZE * FEET;
      go(now, { x: innerWidth / 2, y: innerHeight - 20 }, false, WALK);
    } else if (entry) {
      y = Math.min(innerHeight - 20, Math.max(SIZE * FEET, innerHeight * (fromLeft ? 0.42 : 0.68)));
      const inset = Math.min(SIZE * 0.85, innerWidth * 0.23);
      go(now, { x: fromLeft ? inset : innerWidth - inset, y }, false, WALK);
    } else if (flies) go(now, { x: innerWidth * rand(0.3, 0.7), y: innerHeight * rand(0.5, 0.85) }, true, 620);
    else go(now, { x: fromLeft ? SIZE * 0.8 : innerWidth - SIZE * 0.8, y }, false, WALK);
  };
}
