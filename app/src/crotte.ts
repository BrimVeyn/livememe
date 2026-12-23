// Petite crotte paints one continuous trail behind the sprite. All coordinates
// are in screen pixels, so what has landed stays put when he turns around.
function createCrotteTrail(stage: HTMLElement, size: number, splat: () => void) {
  const canvas = document.createElement('canvas');
  canvas.className = 'trail';
  stage.prepend(canvas);
  const c = canvas.getContext('2d')!;
  const bugs = ['// TODO', 'as any', 'catch {}', '!important', '@ts-ignore', 'it.skip()'];
  const life = 7500;
  const path: { x: number; y: number; at: number; r: number; seed: number; code?: string }[] = [];
  let distance = 0;
  let bug = 0;
  let direction = 0;
  let lastSound = -Infinity;

  function oval(x: number, y: number, rx: number, ry: number, color: string) {
    c.fillStyle = color;
    c.beginPath();
    c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    c.fill();
  }

  return (now: number, x: number, y: number, right: boolean, running: boolean, deadAt: number) => {
    if (deadAt && now - deadAt >= 1150) {
      canvas.remove();
      return;
    }
    const side = right ? -1 : 1;
    const t = now / 1000;
    const pulse = Math.sin(t * 15) + 0.5 * Math.sin(t * 29);
    const end = x + side * (running ? 115 : 81);
    const floor = y - 4;
    while (path.length && now - path[0].at >= life) path.shift();
    if (!deadAt) {
      // Sample by distance, not frame rate. A turn starts a new stream on the other side.
      const last = path.at(-1);
      const gap = last && direction === side ? Math.hypot(end - last.x, floor - last.y) : 0;
      if (!last || direction !== side || gap >= 8) {
        const steps = Math.max(1, Math.min(64, Math.ceil(gap / 10)));
        for (let i = 1; i <= steps; i++) {
          const f = 1 - i / steps;
          const px = end + (last ? last.x - end : 0) * f;
          const py = floor + (last ? last.y - floor : 0) * f;
          distance += gap / steps;
          let code: string | undefined;
          if (distance >= 124 && px > 40 && px < innerWidth - 40 &&
              !path.some(p => p.code && Math.abs(px - p.x) < 92 && Math.abs(py - p.y) < 22)) {
            code = bugs[bug++ % bugs.length];
            distance = 0;
          }
          path.push({ x: px, y: py, at: now, r: 12 + 4 * Math.sin(px * 0.09) + 5 * Math.random(), seed: Math.random(), code });
        }
        direction = side;
        if (now - lastSound > 940 && end > 0 && end < innerWidth) {
          lastSound = now;
          splat();
        }
      } else {
        last.at = now;
      }
    }

    // Only allocate a strip around the live portion of the trail, even on a 4K screen.
    if (!path.length) return;
    let left = Infinity, top = Infinity, bottom = -Infinity, rightEdge = -Infinity;
    for (const p of path) {
      left = Math.min(left, p.x);
      rightEdge = Math.max(rightEdge, p.x);
      top = Math.min(top, p.y);
      bottom = Math.max(bottom, p.y);
    }
    const w = Math.ceil((rightEdge - left + 320) / 256) * 256;
    const h = Math.ceil((bottom - top + 192) / 128) * 128;
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    const ox = Math.floor(left - 160), oy = Math.floor(top - 128);
    canvas.style.transform = `translate(${ox}px, ${oy}px)`;
    c.setTransform(1, 0, 0, 1, -ox, -oy);
    c.clearRect(ox, oy, w, h);
    if (deadAt) canvas.style.opacity = String(1 - (now - deadAt) / 1150);

    // Overlapping wet edges, dark underneath and glistening on top.
    for (const [layer, color] of ['#351709', '#68300e', '#914618'].entries()) {
      for (const p of path) {
        const r = p.r * Math.min(1, (life - now + p.at) / 1500);
        oval(p.x, p.y + 3 - layer * 3, r * 1.53, r * (0.95 - layer * 0.19), color);
      }
    }
    for (const p of path) {
      const age = now - p.at;
      const r = p.r * Math.min(1, (life - age) / 1500);
      if (p.seed > 0.76) {
        // Viscous drips stretch below the edge, with a bead at the tip.
        const drop = r * (0.75 + p.seed * Math.min(1, age / 1600) * 1.6);
        oval(p.x, p.y + 5 + drop * 0.5, r * 0.25, drop * 0.45, '#53210b');
        oval(p.x, p.y + drop, r * 0.34, r * 0.4, '#662909');
        oval(p.x - 1, p.y + drop - 2, r * 0.12, r * 0.09, '#db8641');
      }
      oval(p.x, p.y - r * 0.48, r * p.seed * 0.56, r * 0.09, '#d9823b');
      if (p.seed < 0.24) oval(p.x, p.y + 3, r * 0.22, r * 0.14, '#e5ad39');
    }
    c.fillStyle = '#ffcb82';
    c.font = 'bold 12px monospace';
    c.textAlign = 'center';
    for (const p of path) {
      if (p.code && now - p.at < life - 1200) c.fillText(p.code, p.x, p.y + 4);
    }
    if (deadAt) return;

    // A pulsing jet from just under the hoodie. The lower end spreads on impact.
    const start = x + side * size * 0.09;
    const high = floor - size * 0.165 + pulse * 1.5;
    const spread = running ? 46 : 21;
    for (const [layer, color] of ['#4d1f09', '#83390d', '#a35219', '#ea9a54'].entries()) {
      for (let i = 0; i <= 22; i++) {
        const u = i / 22;
        const wave = u * 18 - t * 32;
        const sx = start + (end - start) * (2 * u - u * u) + u * (3 * pulse + 2 * Math.sin(wave));
        const sy = high + (floor - high) * u * u - spread * u * (1 - u);
        const r = 9 + 4 * u + 2.4 * Math.sin(wave) + 1.3 * Math.cos(1.7 * wave);
        if (layer === 3) {
          if (Math.cos(wave) > 0.4) oval(sx + side * 4, sy - r * 0.59, r * 0.34, r * 0.13, color);
        } else {
          const radius = r * (1 - layer * 0.2);
          oval(sx + side * layer, sy - layer * 1.6, radius, radius, color);
        }
      }
    }
    oval(end, floor, 34 + 3 * pulse, 15, '#74310d');
    oval(end, floor - 4, 25 + pulse, 10, '#a6531b');
    oval(end - 8, floor - 9, 8, 2, '#edab66');
    for (let i = 0; i < 12; i++) {
      const u = (t * (1.8 + (i % 3) * 0.4) + i * 0.613) % 1;
      const dx = (i % 4 === 0 ? -1 : 1) * (28 + (i * 17) % 59) * u;
      const dy = (running ? 231 : 145) * u * (1 - u) * (0.6 + (i % 5) * 0.21);
      const r = (2 + i % 5) * (1 - u * u);
      oval(end + dx * side, floor - dy, r, r * 1.3, '#74300c');
      oval(end + dx * side - r * 0.27, floor - dy - r * 0.49, r * 0.45, r * 0.29, '#eca460');
    }
  };
}
