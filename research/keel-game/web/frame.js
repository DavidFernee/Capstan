// The page around any game on the shared frame: it passes on time, keys, pads and fingers, draws the sketch, and keeps saves. It knows no game's rules.
'use strict';
const $ = id => document.getElementById(id), KEEP = 'keel-game ' + NAME;
const REFUSED = ['', 'That is not a file from this game.', 'That file is from another game.', 'That file is from another version of this game.', 'That file is damaged, so it was not opened. Your game is as it was.'];
let module_, game, seed = Date.now() % 1000000, last = 0, held = new Set(), pace = 100, stopped = false;

async function made(seed_) { // a new copy of the game, with nothing of the last one in it
  // The one thing it asks of the page is a secret number, with which the C compiler guards its stack. No game can see it.
  let x; const chance = { random_get(p, n) { crypto.getRandomValues(new Uint8Array(x.memory.buffer, p, n)); return 0; } };
  x = (await WebAssembly.instantiate(module_, { wasi_snapshot_preview1: chance })).exports; if (x._initialize) x._initialize(); x.open(seed_, 1, matchMedia('(pointer:coarse)').matches ? 1 : 0);
  if (SCENE) x.shapes(); // each copy has its own stage: what a game gives with its shapes, such as how its people hold themselves, is needed after New game, Load and a replay too
  const text = (p, n) => new TextDecoder().decode(new Uint8Array(x.memory.buffer, p, n)), words = (w, i) => { const p = x.words(w, i); return text(p, x.said_()); };
  return { x, text, words, keys: Object.fromEntries([...Array(x.ask(0, 0))].map((_, i) => [words(0, i), i])) };
}
async function open_(what, bytes, kindly = '') { // 0 a save, 1 a replay; only when all of it is right does it take the old one's place
  const next = await made(seed); if (bytes.length > 8000000) return say(REFUSED[1]);
  new Uint8Array(next.x.memory.buffer, next.x.room(bytes.length), bytes.length).set(bytes); // room() comes first: it may move the memory
  const bad = next.x.take(what); if (bad) return kindly || say(REFUSED[bad]);
  play(next); say(kindly || (what ? 'This is the replay. Take over whenever you like.' : 'Loaded.'));
}
function play(next) { game = next; came = []; held.clear(); pace = 100; pause(false); window.game = next; }
function pause(on) { stopped = on; game.x.tell(on ? 6 : 7, 0, 0, 0); $('pause').textContent = on ? 'Go on' : 'Pause'; }
let quiet = 0; function say(t) { $('say').textContent = t; clearTimeout(quiet); quiet = setTimeout(() => $('say').textContent = '', 5000); }
const bytes = t => new TextEncoder().encode(t), store = { get(k) { try { return localStorage.getItem(KEEP + k); } catch { return this[k] || null; } }, set(k, t) { this[k] = t; try { localStorage.setItem(KEEP + k, t); } catch { } } };

// ---- drawn by the shared renderer, where a game has shapes for it and the browser can use the graphics card; if not, by the sketch below ----
let scene = null, came = [], since = 0;
const unpacked = b => Uint8Array.from(atob(b), c => c.charCodeAt(0));
async function staged() {
  if (!SCENE) return; const { x } = game, n = x.shapes(); if (n <= 0) return;
  try {
    const s = await Scene.open({ canvas: $('scene'), wasm: unpacked(SCENE), light: game.x.ask(6, 0) > 0, near: .3, far: 2500 }); s.weather(SKY); s.cleared();
    for (let i = 0; i < n; i++) { const l = list(x, x.shape(i)); s.model(l[0], l[1], l.subarray(2)); } s.settled();
    const drawn = (b, side) => createImageBitmap(new Blob([unpacked(b)], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: side, resizeHeight: side });
    for (const [key, file, colour, slope] of PEOPLE) { const side = game.x.ask(6, 0) ? 512 : 1024; s.person(key, unpacked(file), await drawn(colour, side), await drawn(slope, side / 2)); }
    scene = s;
    $('scene').addEventListener('webglcontextlost', () => { scene = null; $('scene').hidden = true; });
  } catch (e) { console.log('Drawn as a sketch: ' + e.message); $('scene').hidden = true; }
}
const list = (x, p) => { const n = new Int32Array(x.memory.buffer, p, 1)[0]; return new Int32Array(x.memory.buffer, p + 4, n).slice(); };
function picture(time) { // between two ticks, from the lists of where everything was at the last picture's newest tick and is now
  const c = $('scene'), d = Math.min(game.x.ask(6, 0) ? 1.25 : 1.5, devicePixelRatio || 1), w = Math.round(c.clientWidth * d), h = Math.round(c.clientHeight * d); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  if (since || !came.length) { const now = list(game.x, game.x.stage()); came = [came.length ? came[1] : now, now, Math.max(since, 1)]; since = 0; }
  const [was, now, n] = came; scene.draw(was, now, (n - 1 + game.x.ask(7, 0) / 1000) / n, time / 1000);
}

const cv = $('picture'), g2 = cv.getContext('2d');
function draw() {
  const w = cv.clientWidth, h = cv.clientHeight, d = Math.min(2, devicePixelRatio || 1); if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); }
  const { x, text } = game, p = x.show(), head = new Int32Array(x.memory.buffer, p, 2), n = head[0], m = head[1], s = new Int32Array(x.memory.buffer, p + 8, n + 2 * m), S = 11, H = cv.height / 2, W = cv.width / 2, k = H / 1000;
  if (scene) g2.clearRect(0, 0, cv.width, cv.height); else { g2.fillStyle = '#2a5c74'; g2.fillRect(0, 0, cv.width, cv.height); } g2.lineJoin = 'round';
  const order = []; for (let i = 0; i < n; i += S) if (!scene || !s[i + 2]) order.push(i); order.sort((a, b) => s[b] - s[a] || a - b);
  for (const i of order) {
    g2.fillStyle = '#' + s[i + 1].toString(16).padStart(6, '0');
    if (s[i + 2]) { g2.beginPath(); for (let c = 0; c < 4; c++) g2.lineTo(W + s[i + 3 + 2 * c] * k, H - s[i + 4 + 2 * c] * k); g2.closePath(); g2.fill(); continue; }
    const how = s[i + 6], at = s[i + 7]; g2.font = `600 ${s[i + 5] * k}px system-ui, sans-serif`; g2.textAlign = ['left', 'center', 'right'][how + 1]; g2.textBaseline = 'middle';
    g2.fillText(text(s[n + 2 * at], s[n + 2 * at + 1]), W + (how ? how * (W - 60 * k) : 0), H - s[i + 4] * k);
  }
}
function pads() { (navigator.getGamepads?.() || []).forEach((p, i) => { if (!p || i > 3) return; p.axes.slice(0, 8).forEach((v, a) => game.x.tell(2, i, a, Math.round(v * 1000))); p.buttons.slice(0, 20).forEach((b, a) => game.x.tell(3, i, a, Math.round(b.value * 1000))); }); }
let was = 0, drawn = 0;
function frame(t) {
  requestAnimationFrame(frame); pads(); since += game.x.pass(Math.min(1e6, Math.max(0, Math.round((t - last) * 1000)))); last = t;
  const most = game.x.ask(6, 0); if (!most || t - drawn > 1000 / most - 4) { if (scene) picture(t); draw(); drawn = t; }
  const r = game.x.ask(3, 0); if (r !== was) { if (r === 2) say('The replay came out exactly as it was played.'); if (r === 3) say('This replay is not the game that was played.'); was = r; }
  $('take').hidden = !r; $('fast').hidden = !r;
}
const press = (i, on) => { if (i === undefined) return; if (on === held.has(i)) return; held[on ? 'add' : 'delete'](i); game.x.tell(on ? 1 : 0, i, 0, 0); };
addEventListener('keydown', e => { const i = game?.keys[e.code]; if (i === undefined || e.ctrlKey || e.metaKey || e.altKey || (e.target.tagName === 'BUTTON' && /^(Space|Enter)$/.test(e.code))) return; e.preventDefault(); if (!e.repeat) press(i, true); });
addEventListener('keyup', e => press(game?.keys[e.code], false));
addEventListener('blur', () => { held.clear(); game?.x.tell(5, 0, 0, 0); });
// A telephone may close the page at any moment and says nothing more, so the game is put by as soon as it is out of sight, and is there again next time.
const HERE = ' here', put_by = () => { if (game && !game.x.ask(3, 0) && game.x.ask(4, 0)) { const t = game.words(3, 0); if (t) store.set(HERE, t); } };
document.addEventListener('visibilitychange', () => { if (document.hidden && game) { pause(true); put_by(); } }); addEventListener('pagehide', put_by);
let from = null; cv.addEventListener('pointerdown', e => { from = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); }); cv.addEventListener('pointerup', () => from = null); cv.addEventListener('pointercancel', () => from = null);
cv.addEventListener('pointermove', e => { if (!from) return; const x = Math.round(e.clientX - from[0]), y = Math.round(e.clientY - from[1]); from = [from[0] + x, from[1] + y]; game.x.tell(4, x, y, 0); });
cv.addEventListener('wheel', e => { e.preventDefault(); game.x.tell(4, 0, 0, Math.sign(e.deltaY)); }, { passive: false });

$('pause').onclick = () => pause(!stopped);
$('again').onclick = async () => { seed = (seed + 1) % 1000000; play(await made(seed)); store.set(HERE, ''); say('A new game.'); };
$('save').onclick = () => { const t = game.words(3, 0); if (!t) return say('This could not be saved.'); store.set(' save', t); say('Saved.'); };
$('load').onclick = () => { const t = store.get(' save'); t ? open_(0, bytes(t)) : say('There is no save yet.'); };
$('watch').onclick = () => open_(1, bytes(game.words(4, 0)));
$('take').onclick = () => { game.x.tell(8, 100, 0, 0); game.x.tell(9, 0, 0, 0); say('It is your game from here.'); };
$('fast').onclick = () => { pace = pace === 100 ? 400 : 100; game.x.tell(8, pace, 0, 0); $('fast').textContent = pace === 100 ? 'Faster' : 'Slower'; };
$('keep').onclick = () => navigator.clipboard.writeText(game.words(4, 0)).then(() => say('The replay is copied. Paste it into a text file, and that file can be opened here.'), () => say('This browser would not copy it.'));
$('file').onchange = async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 8000000) return say(REFUSED[1]); const b = new Uint8Array(await f.arrayBuffer()); open_(new TextDecoder().decode(b.slice(0, 11)) === 'keel-tape-1' ? 1 : 0, b); };
(async () => {
  module_ = await WebAssembly.compile(unpacked(WASM)); play(await made(seed)); const here = store.get(HERE);
  if (here) { const new_ = game; await open_(0, bytes(here), 'You are where you left off.'); if (game !== new_) pause(true); }
  for (let i = 0; i < game.x.ask(1, 0); i++) { const b = document.createElement('button'), k = game.x.ask(2, i); b.textContent = game.words(1, i); b.onpointerdown = e => { b.setPointerCapture(e.pointerId); press(k, true); }; b.onpointerup = b.onpointercancel = () => press(k, false); $('touch').append(b); }
  await staged(); last = performance.now(); requestAnimationFrame(frame);
})().catch(e => say('This page needs a newer browser. ' + e.message));
