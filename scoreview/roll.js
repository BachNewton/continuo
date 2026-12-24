// The piano roll: every note of the score as a bar falling onto a keyboard as wide as the
// window. app.py puts this script in its page, after the page's own, whose play(), stop(),
// setSolo(), clock() and `began` it uses.
//
// load() takes {parts: [name], notes: [[part, midi, start ms, end ms]], bars: [ms]} from
// app.roll_of. A note with no pitch (midi null: a cymbal) is a thin line across the window.
const roll = (() => {
  // An instrument has the same colour in every piece. A name not listed here (a solo
  // viola) gets a colour that nothing else in its score is using. The first eight are a
  // colour-blind-safe set, on the instruments we write for most; the rest were picked as
  // far from those, and from each other, as the dark page allows.
  const COLORS = {
    'Piano': '#338ced', 'Violins': '#e76624', 'Violas': '#d28e05', 'Cellos': '#e24d8b',
    'Basses': '#9887ef', 'Harp': '#00a888', 'Guitar': '#0aac23', 'Horns': '#eb6263',
    'Flute': '#a6e8ff', 'Trumpets': '#90ff00', 'Tubular bells': '#ffb1a6', 'Glockenspiel': '#ff79ff',
    'Timpani': '#856390', 'Trombones': '#6e792c', 'Oboe': '#bcc700', 'Guitar 2': '#584dff',
    'Clarinet': '#42d2bc', 'Marimba': '#a62cc7', 'Cymbals': '#9a9ca3',
  };
  const BLACK = new Set([1, 3, 6, 8, 10]);
  const isBlack = m => BLACK.has(m % 12);

  const box = document.getElementById('roll'), canvas = box.querySelector('canvas');
  const names = document.getElementById('players'), g = canvas.getContext('2d');
  let parts = [], notes = [], bars = [], end = 0, colors = [], bright = [], playable = [];
  let speed = 160;  // px a second falls
  let lo = 21, hi = 108, W = 0, H = 0, keyH = 0, white = 0, keyX = new Map();
  let hovered = null, queued = false;

  const shown = () => document.body.classList.contains('rolling');

  function paint(names) {
    const spare = Object.values(COLORS).filter(c => !names.some(n => COLORS[n] === c));
    return names.map(n => COLORS[n] || spare.shift() || '#9a9ca3');
  }
  const lighter = hex => '#' + [1, 3, 5].map(i => {
    const v = parseInt(hex.slice(i, i + 2), 16);
    return Math.round(v + (255 - v) * 0.3).toString(16).padStart(2, '0');
  }).join('');

  // Instruments on the same key at the same time share its width, side by side
  function sideBySide() {
    const keys = new Map();
    for (const n of notes) {
      if (n.midi === null) continue;
      if (!keys.has(n.midi)) keys.set(n.midi, []);
      keys.get(n.midi).push(n);
    }
    for (const mine of keys.values()) {
      let group = [], until = -1, ends = [];
      const close = () => { for (const n of group) n.of = ends.length; group = []; ends = []; };
      for (const n of mine) {  // in order of start
        if (n.on >= until - 2) close();
        let slot = ends.findIndex(t => t <= n.on + 2);
        if (slot < 0) slot = ends.length;
        ends[slot] = n.off;
        n.slot = slot;
        group.push(n);
        until = group.length === 1 ? n.off : Math.max(until, n.off);
      }
      close();
    }
  }

  function load(data, solos) {
    parts = data.parts; bars = data.bars; playable = solos;
    notes = data.notes.map(([part, midi, on, off]) => ({ part, midi, on, off, slot: 0, of: 1 }));
    end = notes.reduce((t, n) => Math.max(t, n.off), 0);
    colors = paint(parts); bright = colors.map(lighter);
    sideBySide();
    lo = 21; hi = 108;  // a piano's 88 keys, and an octave more wherever a piece needs it
    for (const { midi } of notes) {
      if (midi === null) continue;
      while (midi < lo) lo -= 12;
      while (midi > hi) hi += 12;
    }
    hovered = null;
    names.innerHTML = '';
    parts.forEach((name, i) => {
      if (!name) return;
      const b = document.createElement('button'), dot = document.createElement('i');
      dot.style.background = colors[i];
      b.append(dot, name);
      b.dataset.name = name;
      b.disabled = !solos.includes(name);
      b.onclick = () => { b.blur(); setSolo(name === solo ? null : name); };
      names.append(b);
    });
    layout();
  }

  function layout() {
    const scale = devicePixelRatio || 1;
    W = canvas.clientWidth; H = canvas.clientHeight;
    canvas.width = Math.round(W * scale); canvas.height = Math.round(H * scale);
    g.setTransform(scale, 0, 0, scale, 0, 0);
    let whites = 0;
    for (let m = lo; m <= hi; m++) whites += !isBlack(m);
    white = W / whites;
    keyH = Math.min(white * 3, H * 0.12);
    keyX = new Map();
    let i = 0;
    for (let m = lo; m <= hi; m++) {
      if (isBlack(m)) keyX.set(m, [i * white - white * 0.3, white * 0.6]);
      else { keyX.set(m, [i * white, white]); i++; }
    }
    draw();
  }

  // Where a note's bar is while the music is at `now`: [x, y, width, height]
  function place(n, now) {
    const line = H - keyH, bottom = line - (n.on - now) / 1000 * speed;
    if (n.midi === null) return [0, bottom - 2, W, 2];
    const tall = Math.max((n.off - n.on) / 1000 * speed - 2, 3);  // 2 px between repeats
    let [x, w] = keyX.get(n.midi);
    if (n.of > 2 && w < white) { x -= (white - w) / 2; w = white; }  // a crowd on a black key needs more room
    const each = (w - 2) / n.of;
    return [x + 1 + n.slot * each, bottom - tall, Math.max(each - (n.of > 1 ? 1 : 0), 1), tall];
  }

  const muted = n => solo !== null && parts[n.part] !== solo;
  const sounding = (n, now) => n.on <= now && n.off > now;

  function bar(n, now) {
    const [x, y, w, h] = place(n, now), line = H - keyH;
    if (y > line || y + h < 0) return;
    g.globalAlpha = muted(n) ? 0.15 : n.midi === null ? 0.6 : 1;
    g.fillStyle = (sounding(n, now) || n === hovered ? bright : colors)[n.part];
    g.beginPath();
    g.roundRect(x, y, w, h, Math.min(3, w / 2, h / 2));
    g.fill();
    if (n.midi !== null && isBlack(n.midi) && n.of === 1) {  // stands clear of the white keys' bars
      g.globalAlpha = 1; g.strokeStyle = '#1b1c1f'; g.lineWidth = 1;
      g.stroke();
    }
    g.globalAlpha = 1;
  }

  function key(m, on) {
    const [x, w] = keyX.get(m), top = H - keyH, tall = isBlack(m) ? keyH * 0.62 : keyH;
    g.fillStyle = isBlack(m) ? '#1b1c1f' : '#d8d6d0';
    g.fillRect(x + 0.5, top, w - 1, tall - (isBlack(m) ? 0 : 1));
    for (const n of on || []) {
      const each = (w - 1) / n.of;
      g.fillStyle = colors[n.part];
      g.fillRect(x + 0.5 + n.slot * each, top, each, tall - 1);
    }
    if (isBlack(m)) {
      g.strokeStyle = '#0c0d0f'; g.lineWidth = 1;
      g.strokeRect(x + 0.5, top, w - 1, tall);
    } else if (m % 12 === 0 && white > 14) {
      g.fillStyle = '#5b5d63'; g.font = '10px system-ui, sans-serif'; g.textAlign = 'center';
      g.fillText('C' + (m / 12 - 1), x + w / 2, H - 6);
    }
  }

  function render() {
    queued = false;
    if (!shown() || !W) return;
    const now = clock(), line = H - keyH, ahead = now + line / speed * 1000;
    g.fillStyle = '#1b1c1f'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#26282d';
    for (const [m, [x]] of keyX) if (m % 12 === 0) g.fillRect(Math.round(x), 0, 1, line);
    g.fillStyle = '#33363d';
    for (const t of bars) {
      if (t >= now && t <= ahead) g.fillRect(0, Math.round(line - (t - now) / 1000 * speed), W, 1);
    }
    g.save();
    g.beginPath(); g.rect(0, 0, W, line); g.clip();
    const near = notes.filter(n => n.off >= now && n.on <= ahead);
    for (const n of near) if (n.midi === null) bar(n, now);
    for (const n of near) if (n.midi !== null && !isBlack(n.midi)) bar(n, now);
    for (const n of near) if (n.midi !== null && isBlack(n.midi)) bar(n, now);
    g.restore();
    const down = new Map();
    if (began) for (const n of near) {
      if (n.midi !== null && sounding(n, now) && !muted(n)) down.set(n.midi, [...(down.get(n.midi) || []), n]);
    }
    g.fillStyle = '#0c0d0f'; g.fillRect(0, line, W, keyH);
    for (const m of keyX.keys()) if (!isBlack(m)) key(m, down.get(m));
    for (const m of keyX.keys()) if (isBlack(m)) key(m, down.get(m));
    if (began) draw();  // and the next frame
  }

  function draw() {
    if (queued || !shown()) return;
    queued = true;
    requestAnimationFrame(render);
  }

  function drawPlayers() {
    for (const b of names.children) {
      b.classList.toggle('mine', b.dataset.name === solo);
      b.classList.toggle('dim', solo !== null && b.dataset.name !== solo);
      b.classList.toggle('under', !!hovered && parts[hovered.part] === b.dataset.name);
    }
    draw();
  }

  function under(e) {
    const now = clock();
    if (e.offsetY > H - keyH) return null;
    const hits = notes.filter(n => {
      if (n.off < now) return false;
      const [x, y, w, h] = place(n, now);
      return e.offsetX >= x && e.offsetX <= x + w && e.offsetY >= y - 1 && e.offsetY <= y + h + 1;
    });
    const over = n => (n.midi === null ? 0 : isBlack(n.midi) ? 2 : 1);  // as they are drawn
    return hits.sort((a, b) => over(b) - over(a))[0] || null;
  }

  canvas.addEventListener('mousemove', e => {
    const n = under(e);
    canvas.style.cursor = n ? 'pointer' : '';
    if (n !== hovered) { hovered = n; drawPlayers(); }
  });
  canvas.addEventListener('mouseleave', () => { hovered = null; drawPlayers(); });
  canvas.addEventListener('click', e => {
    const n = under(e);
    if (n) play(n.on); else stop();
  });
  canvas.addEventListener('wheel', e => {  // up: on through the piece
    if (e.ctrlKey) return;
    e.preventDefault();
    if (began) stop();
    seek(clock() - e.deltaY / speed * 1000);
  }, { passive: false });
  new ResizeObserver(layout).observe(canvas);

  return {
    load, draw, drawPlayers, shown,
    get end() { return end; },
    get speed() { return speed; },
    set speed(px) { speed = Math.min(Math.max(px, 40), 800); draw(); },
  };
})();
