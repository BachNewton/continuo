// "To listen": the clips Claude made that Kyle hasn't answered, by question, each with a place for his note.
// `heard` is what app.py's listen_data() sends. A clip leaves when he sends a note or ticks it off.
let heard = { groups: [], done: [] }, clip = null, showDone = false;  // clip: {n, from, at, secs, on}
const drafts = {}, desk = () => document.getElementById('listen');
const hearing = () => document.body.classList.contains('hearing');
const clipAt = () => clip.on ? Math.min(clip.from + (performance.now() - clip.at) / 1000, clip.secs) : clip.from;

function make(tag, cls, text, parent) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text != null) el.textContent = text;
  parent?.append(el);
  return el;
}

function setHearing(on) {
  document.body.classList.toggle('hearing', on);
  document.activeElement?.blur();
  if (on) { stop(); drawListen(); } else { if (clip?.on) stopClip(); pywebview.api.set_width(paperWidth()); }
  drawList();
}

let opened = false;
function hear(data) {
  heard = data;
  if (!opened && data.groups.length) setHearing(true);  // the window opens on what's waiting
  opened = true;
  for (const [k, text] of Object.entries(data.drafts)) drafts[k] ??= text;
  drawList();
  drawListen();
}

async function playClip(n, from) {
  const c = [...heard.groups.flatMap(g => g.clips), ...heard.done].find(c => c.n === n);
  const secs = await pywebview.api.play_clip(n, from);
  if (secs === null) return;
  clip = { n, from, at: performance.now(), secs: c.secs, on: true };
  tick(clip);
}
function stopClip() { if (clip) { clip.from = clipAt(); clip.on = false; } pywebview.api.stop(); mark(); }
function toggleClip(n) {
  if (clip?.n === n && clip.on) stopClip();
  else playClip(n, clip?.n === n && clip.from < clip.secs - 0.2 ? clip.from : 0);
}
function tick(mine) {
  if (clip !== mine) return;
  if (clip.on && clipAt() >= clip.secs) { clip.on = false; clip.from = 0; }
  mark();
  if (clip.on) requestAnimationFrame(() => tick(mine));
}
function mark() {  // the buttons and the lines of what's playing
  for (const el of desk().querySelectorAll('.clip')) {
    const me = clip && +el.dataset.n === clip.n;
    el.classList.toggle('on', !!(me && clip.on));
    el.querySelector('.go').textContent = me && clip.on ? '\u25A0' : '\u25B6';
    el.querySelector('.line i').style.width = me ? 100 * clipAt() / clip.secs + '%' : 0;
  }
}

let draftTimer;
function noteBox(key, hint, send, parent) {
  const form = make('div', 'say', null, parent), box = make('textarea', '', null, form);
  box.rows = 1; box.placeholder = hint; box.value = drafts[key] || ''; box.dataset.key = key;
  const fit = () => { box.style.height = 'auto'; box.style.height = box.scrollHeight + 2 + 'px'; button.textContent = box.value.trim() ? 'Send' : 'Done'; };
  const go = () => { delete drafts[key]; send(box.value.trim()); };
  const button = make('button', '', 'Done', form);
  button.title = 'Off the list, with your note if you wrote one (Ctrl Enter)';
  button.onclick = go;
  box.oninput = () => {
    drafts[key] = box.value; fit();
    clearTimeout(draftTimer);
    draftTimer = setTimeout(() => pywebview.api.save_drafts(drafts), 600);
  };
  box.onkeydown = e => {
    e.stopPropagation();  // space and Esc are the music's everywhere else
    if (e.key === 'Enter' && e.ctrlKey) go();
    if (e.key === 'Escape') box.blur();
  };
  requestAnimationFrame(fit);
}

function drawClip(c, parent, done) {
  const el = make('div', 'clip', null, parent);
  el.dataset.n = c.n;
  make('button', 'go', '\u25B6', el).onclick = () => toggleClip(c.n);
  const body = make('div', 'body', null, el), head = make('div', 'head', null, body);
  make('small', '', c.n, head);
  make('b', '', c.title, head);
  make('span', '', c.about, head);
  if (c.score) make('a', '', 'open the score', head).onclick = () => { setHearing(false); pywebview.api.select(c.score); };
  make('small', 'len', Math.floor(c.secs / 60) + ':' + String(Math.round(c.secs) % 60).padStart(2, '0'), head);
  const line = make('div', 'line', null, body);
  make('i', '', null, line);
  line.onclick = e => { const r = line.getBoundingClientRect(); playClip(c.n, c.secs * (e.clientX - r.left) / r.width); };
  if (done) make('div', 'told', c.told || 'No note', body);
  else noteBox('c' + c.n, 'Your note', text => pywebview.api.say([c.n], text, null), body);
}

function drawListen() {
  const y = desk().scrollTop, typing = document.activeElement?.dataset?.key, caret = document.activeElement?.selectionStart;
  desk().innerHTML = '';
  const page = make('div', 'sheet', null, desk());
  make('button', 'fresh', '\u21BB Refresh', page).onclick = () => pywebview.api.refresh_listen();
  if (!heard.groups.length) make('p', 'none', 'Nothing waiting. Refresh brings in what Claude has made since.', page);
  for (const g of heard.groups) {
    make('h2', '', g.name, page);
    make('p', 'ask', g.question, page);
    g.clips.forEach(c => drawClip(c, page));
    if (g.clips.length > 1) noteBox('g' + g.name, 'Or one note for all ' + g.clips.length, text => pywebview.api.say(g.clips.map(c => c.n), text, g.name), page);
  }
  if (heard.done.length) {
    make('button', 'past', (showDone ? '\u25BE ' : '\u25B8 ') + 'Answered (' + heard.done.length + ')', page).onclick = () => { showDone = !showDone; drawListen(); };
    if (showDone) heard.done.forEach(c => drawClip(c, page, true));
  }
  mark();
  desk().scrollTop = y;
  const box = typing && desk().querySelector(`[data-key="${CSS.escape(typing)}"]`);
  if (box) { box.focus(); box.setSelectionRange(caret, caret); }
}
