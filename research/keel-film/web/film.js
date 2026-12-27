// The film maker's page. The script goes to Capstan as it was typed; names and lines come back as places in it, and are only ever set as text.
{
'use strict';
const $ = id => document.getElementById(id), un = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), named = w => w[0].toUpperCase() + w.slice(1);
const IDEAS = [['Anybody out there?', 'EXT. LIGHTHOUSE - NIGHT - RAIN\n\nWICK, a wombat in a yellow raincoat, walks up the path with a lantern.\n\nWICK\n(worried)\nIs anybody out there?\n'],
  ['A friend in the snow', 'EXT. SNOW - SUNSET\n\nPIP the penguin dances. WICK the wombat walks in with a lantern.\n\nPIP\n(surprised)\nYou came all this way?\n\nWICK\n(happily)\nI would not miss it.\n\nThey both jump.\n'],
  ['Just a sentence or two', 'A penguin in a pink scarf walks through the desert at sunset and looks around, worried. Then a wombat called Mabel runs in and they both laugh.\n'],
  ['Lost and found', 'EXT. MEADOW - DAY\n\nPIP the penguin looks around, sad.\n\nPIP\nI had a balloon. It was red.\n\nWICK the wombat runs in and waves.\n\nWICK\n(happily)\nIt went that way!\n\nWick points. Pip jumps.\n\nEXT. LIGHTHOUSE - SUNSET\n\nWick and Pip wave.\n']];
const [PLACE, LIGHT, WEATHER, KIND, WEARS, CARRIES, SIZE, MOVE, ACT, FEELS] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
const SAY = { stands: 'Stands still', walks: 'Walks in', runs: 'Runs in', leaves: 'Walks away', looks: 'Looks around', turns: 'Turns around', shakes: 'Shakes their head', nods: 'Nods', still: 'Keeps still', push: 'Moves closer', pull: 'Moves back', orbit: 'Goes around', pan: 'Moves sideways', close: 'Close up', plain: 'Nothing', clear: 'Fine' };
const say = w => SAY[w] || named(w);
let desk = null, making = 0, maker, code, stage, ms = 0, playing = false, last = 0, shot = 0, was = [], busy = false, slow = 0, scale = 1, dirty = true;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, long = () => maker.ask(3), word = (list, i) => maker.words(1, list * 100 + i);
const who = m => maker.part(maker.ask(21, m), maker.ask(22, m)) || named(word(KIND, maker.ask(20, m, 0)));
const line = i => maker.ask(10, i, 7) ? maker.part(maker.ask(12, i), maker.ask(13, i)) : '';
// The film with its names and lines, which Capstan never holds.
function text() {
  let t = maker.words(0); for (let m = 0; m < maker.ask(1); m++) if (maker.ask(22, m)) t += `name ${m + 1} ${maker.part(maker.ask(21, m), maker.ask(22, m))}\n`;
  for (let i = 0; i < maker.ask(0); i++) if (line(i)) t += `line ${i + 1} ${line(i)}\n`; return t;
}
async function use(from, how) {
  const next = await Maker.open(code); if (next.make(from, how) < 0) return false;
  if (maker) keep(); maker = next; ms = 0; shot = 0; heard(from, how); shown(); go(!calm); return true;
}
function keep() { was.push([text(), $('script').value]); if (was.length > 40) was.shift(); $('undo').disabled = false; }
function heard(from, how) {
  const p = $('heard'); p.replaceChildren(); if (how !== 1) return;
  const odd = []; for (let i = 0; i < maker.ask(50); i++) if (maker.ask(53, i) === 0) { const w = maker.part(maker.ask(51, i), maker.ask(52, i)); if (!odd.includes(w)) odd.push(w); }
  // Words of speech are not looked at, so what is left is what the maker passed over.
  if (odd.length) { p.append('Words it passed over: '); odd.slice(0, 14).forEach((w, i) => { const s = document.createElement('s'); s.textContent = w; p.append(i ? ', ' : '', s); }); p.append('.'); }
  if (maker.ask(54)) p.append(' Some of it did not fit: a film has up to 48 shots, 8 scenes and 4 characters.');
}
function pick(id, title, list, now, change, only) {
  const l = document.createElement('label'), s = document.createElement('select'); l.append(title, s); s.id = id;
  (only || Array.from({ length: maker.ask(40, list) }, (_, i) => [i, say(word(list, i))])).forEach(([v, t]) => { const o = new Option(t, v); s.add(o); }); s.value = now;
  s.onchange = () => { keep(); if (!change(+s.value)) was.pop(); shown(); $(id)?.focus(); }; return l;
}
function shown() {
  const n = maker.ask(0); shot = Math.min(shot, n - 1);
  $('line').replaceChildren(...Array.from({ length: n }, (_, i) => {
    const b = document.createElement('button'), h = document.createElement('b'), s = document.createElement('span'), t = document.createElement('i'), w = maker.ask(10, i, 4);
    h.textContent = w === 0 ? named(word(PLACE, maker.ask(30, maker.ask(10, i, 0), 0))) : w === 9 ? 'Everybody' : who(w - 1); s.textContent = line(i) || say(word(ACT, maker.ask(10, i, 5)));
    b.append(h, s, t); b.style.flexGrow = maker.ask(10, i, 3); if (i && maker.ask(10, i, 0) !== maker.ask(10, i - 1, 0)) b.className = 'cut'; b.setAttribute('aria-label', `Shot ${i + 1}: ${h.textContent}, ${s.textContent}`);
    b.onclick = () => { ms = maker.ask(11, i) + 1; shot = i; marked(); choices(); dirty = true; }; return b;
  }));
  $('text').value = text(); choices(); marked(); dirty = true;
  try { localStorage.setItem('keel-film', JSON.stringify([$('script').value, text()])); } catch { }
}
function choices() {
  const set = (what, k = shot) => v => maker.change(0, k, what, v), s = maker.ask(10, shot, 0), people = [[0, 'Nobody'], ...Array.from({ length: maker.ask(1) }, (_, m) => [m + 1, who(m)]), ...(maker.ask(1) > 1 ? [[9, 'Everybody']] : [])];
  if (line(shot)) people.shift();
  $('which').textContent = `Shot ${shot + 1}`; $('drop').disabled = maker.ask(0) < 2;
  $('shot').replaceChildren(pick('s-who', 'Who', 0, maker.ask(10, shot, 4), set(4), people), pick('s-act', 'What they do', ACT, maker.ask(10, shot, 5), set(5)), pick('s-feel', 'How they feel', FEELS, maker.ask(10, shot, 6), set(6)),
    pick('s-size', 'Seen from', SIZE, maker.ask(10, shot, 1), set(1)), pick('s-move', 'The camera', MOVE, maker.ask(10, shot, 2), set(2)),
    pick('s-long', 'Lasts', 0, maker.ask(10, shot, 3), set(3), [...new Set([10, 15, 20, 25, 30, 35, 40, 50, 60, 80, 100, 120, 150, maker.ask(10, shot, 3)])].sort((a, b) => a - b).map(v => [v, `${v / 10} seconds`])),
    pick('s-place', 'Place', PLACE, maker.ask(30, s, 0), v => maker.change(2, s, 0, v)), pick('s-light', 'Time of day', LIGHT, maker.ask(30, s, 1), v => maker.change(2, s, 1, v)), pick('s-sky', 'Weather', WEATHER, maker.ask(30, s, 2), v => maker.change(2, s, 2, v)));
  $('cast').replaceChildren(...Array.from({ length: maker.ask(1) }, (_, m) => {
    const d = document.createElement('div'), h = document.createElement('h3'), p = document.createElement('div'); d.className = 'who'; p.className = 'pairs'; h.textContent = who(m);
    p.append(pick(`c${m}-kind`, 'Is a', KIND, maker.ask(20, m, 0), v => maker.change(1, m, 0, v)), pick(`c${m}-wears`, 'Wears', WEARS, maker.ask(20, m, 1), v => maker.change(1, m, 1, v)), pick(`c${m}-has`, 'Carries', CARRIES, maker.ask(20, m, 2), v => maker.change(1, m, 2, v))); d.append(h, p); return d;
  }));
}
function marked() { [...$('line').children].forEach((b, i) => b.setAttribute('aria-pressed', i === shot)); }
function go(on) { if (on && ms >= long() - 1) ms = 0; playing = on; $('play').textContent = on ? 'Pause' : 'Play'; dirty = true; }
function draw() {
  const c = $('scene'), box = c.parentElement.getBoundingClientRect(), w = Math.max(320, Math.min(1600, Math.round(box.width * Math.min(devicePixelRatio, 2) * scale / 16) * 16)), h = Math.round(w * 9 / 16);
  if (c.width !== w) { c.width = w; c.height = h; }
  stage.draw(maker, ms);
  const i = maker.ask(4, Math.round(ms)), t = ms - maker.ask(11, i), said = line(i), end = 350 + said.length * 62 + 600;
  const caption = said && t > 200 && t < end ? said : ''; if ($('says').textContent !== caption) $('says').textContent = caption;
  $('dark').style.opacity = playing ? 1 - maker.ask(5, Math.round(ms)) / 1000 : 0;
  $('time').textContent = `${(ms / 1000).toFixed(1)} of ${(long() / 1000).toFixed(1)} s`;
  [...$('line').children].forEach((b, k) => { b.lastChild.style.width = k < i ? '100%' : k > i ? 0 : `${t / maker.ask(10, i, 3)}%`; });
  if (i !== shot && playing) { shot = i; marked(); if (!document.activeElement?.matches('#shot select')) choices(); }
}
// The first scene, drawn ahead as a background: a picture, and whoever is there, 48 times. A page draws one between two others, so it can still be used.
async function background() {
  const mine = ++making, from = await Maker.open(code), said = $('drawn'); go(false); from.make(text(), 0); desk = null; $('behind').hidden = false; $('desk').disabled = true; said.textContent = 'Drawing it';
  $('desktop').getContext('2d').clearRect(0, 0, 1280, 800);
  try {
    const own = document.createElement('canvas'), made = await Stage.backdrop(own, un(SCENE), from, (i, n) => { if (i % 4 === 0) said.textContent = `Drawing it, ${i} of ${n}`; return new Promise(r => setTimeout(r)); });
    own.getContext('webgl2')?.getExtension('WEBGL_lose_context')?.loseContext(); if (mine !== making) return;
    if (made) { desk = Desktop.open($('desktop'), made); desk.draw(0); window.film.desk = desk; }
    said.textContent = made ? 'This is the first scene of your film, made to go around without an end. Schooner will be able to show it behind its home screen.' : 'There is nobody in the first scene, so there is nothing to move. Put somebody in it and try again.';
  } catch (e) { console.error(e); said.textContent = 'This browser could not draw it.'; }
  $('desk').disabled = false; $('behind').scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' });
}
function tick(now) {
  requestAnimationFrame(tick); if (desk && !calm && !document.hidden && now - (tick.was || 0) > 80) { tick.was = now; desk.draw(now); } const gone = Math.min(now - last, 100); last = now; if (!maker || document.hidden) return;
  if (playing) {
    ms += gone; if (ms >= long()) { ms = long() - 1; draw(); ms = 0; go(false); ms = 1200; shot = 0; marked(); choices(); }
    // A card that cannot keep up draws fewer dots.
    slow = slow * .95 + gone * .05; if (slow > 30 && scale > .5) { scale *= .85; slow = 16; }
  } else if (!dirty) return;
  dirty = false; draw();
}
(async () => {
  try {
    code = await WebAssembly.compile(un(WASM)); stage = await Stage.open($('scene'), un(SCENE), matchMedia('(pointer: coarse)').matches);
    IDEAS.forEach(([t, s]) => { const b = document.createElement('button'); b.textContent = t; b.onclick = () => { $('script').value = s; use(s, 1); }; $('ideas').append(b); });
    $('make').onclick = () => use($('script').value, 1); $('play').onclick = () => go(!playing);
    $('undo').onclick = async () => { const [t, s] = was.pop(); $('undo').disabled = !was.length; const next = await Maker.open(code); if (next.make(t, 0) >= 0) { maker = next; $('script').value = s; $('heard').replaceChildren(); ms = Math.min(ms, long() - 1); shown(); } };
    $('drop').onclick = () => { keep(); if (!maker.change(3, shot, 0, 0)) was.pop(); ms = Math.min(ms, long() - 1); shown(); };
    $('desk').onclick = background;
    $('whole').onclick = () => $('scene').parentElement.requestFullscreen?.().catch(() => { });
    $('copy').onclick = () => navigator.clipboard.writeText($('text').value).then(() => { $('used').textContent = 'Copied.'; }, () => { $('text').select(); $('used').textContent = 'Press Ctrl or Command and C.'; });
    $('use').onclick = async () => { $('used').textContent = await use($('text').value, 0) ? '' : 'That is not a film in these words, so nothing changed.'; };
    let saved = null; try { saved = JSON.parse(localStorage.getItem('keel-film')); } catch { }
    $('script').value = saved && typeof saved[0] === 'string' ? saved[0] : IDEAS[0][1];
    if (!(saved && typeof saved[1] === 'string' && await use(saved[1], 0))) { $('script').value = IDEAS[0][1]; await use(IDEAS[0][1], 1); }
    draw(); $('wait').hidden = true; window.film = { at(t) { playing = false; ms = t; draw(); }, use, text }; requestAnimationFrame(tick); if (calm) { ms = 1200; dirty = true; }
  } catch (e) { $('wait').textContent = 'This browser could not start the picture. It needs WebGL 2, as in a recent Chrome, Safari or Firefox.'; console.error(e); }
})();
}
