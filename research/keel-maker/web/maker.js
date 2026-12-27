// The page around the game maker. It hands what is typed to Capstan as it is, shows the sheet that comes back, and passes on time and keys. It holds no rule of any game, and
// decides nothing about what words mean. Every change makes a new copy of the module, so nothing of one game is left in the next.
'use strict';
{
const $ = id => document.getElementById(id), bytes = t => new TextEncoder().encode(t), unpacked = b => Uint8Array.from(atob(b), c => c.charCodeAt(0));
const IDEAS = ['A sunset harbour where I row a boat and collect crates while three giant sharks chase me', 'Fly a plane at night over the snow and shoot down 8 UFOs', 'Drive a buggy in the desert, dodge the cacti and pick up 20 stars in 2 minutes', 'Catch the runaway sheep in a foggy meadow', 'Survive a midnight forest full of ghosts for 45 seconds'];
const SKY = [['sun', 3], ['sunlight', 3], ['cover', 1], ['storm', 1], ['dust', 1], ['under', 1], ['gap', 1], ['strength', 1], ['lift', 3], ['ground', 3], ['thick', 1], ['exposure', 1], ['glow', 1], ['contrast', 1], ['wetair', 1], ['rain', 1], ['mud', 1], ['tide', 1], ['wind', 3]];
const phone = matchMedia('(pointer:coarse)').matches;
let module_, game, scene = null, came = [], since = 0, last = 0, held = new Set(), stopped = false, seed = Date.now() % 1000000, history_ = [], sheet = '';
const sent = new Set();                                    // shapes that the renderer keeps from one game to the next; those numbered under 1000 it forgets

async function copy() {                                    // a fresh copy of the maker; the one thing it asks of the page is a number for the C compiler's stack guard
  let x; const chance = { random_get(p, n) { crypto.getRandomValues(new Uint8Array(x.memory.buffer, p, n)); return 0; } };
  x = (await WebAssembly.instantiate(module_, { wasi_snapshot_preview1: chance })).exports; if (x._initialize) x._initialize(); x.open(seed, 1, phone ? 1 : 0);
  const text = (p, n) => new TextDecoder().decode(new Uint8Array(x.memory.buffer, p, n));
  const give = (how, t) => { const b = bytes(t); new Uint8Array(x.memory.buffer, x.room(b.length), b.length).set(b); return x.make(how); };
  return { x, text, give, words: (w, i) => text(x.words(w, i), x.said_()), name: (w, i) => text(x.name(w, i), x.said_()) };
}
const list = (x, p) => { const n = new Int32Array(x.memory.buffer, p, 1)[0]; return new Int32Array(x.memory.buffer, p + 4, n).slice(); };

// ---- making ----
async function make(how, asked, keep = true) {             // 0 the text of a sheet, 1 a new game in words, 2 a change in words
  const next = await copy(); if (how === 2 && next.give(0, sheet) < 0) return false;
  const did = next.give(how, asked); if (did < 0) return false;
  if (how) heard(next, asked, did, how);
  if (how && did === 0) { $('tried').textContent = ''; return false; }
  const text = next.name(0, 0); if (keep && sheet && sheet !== text) history_.push(sheet); sheet = text;
  play(next); shown(); setTimeout(() => tried(text), 30); return true;
}
function play(next) {
  game = next; came = []; since = 0; held.clear(); pause(false); window.game = next;
  game.keys = Object.fromEntries([...Array(game.x.ask(0, 0))].map((_, i) => [game.words(0, i), i]));
  $('touch').replaceChildren(...[...Array(game.x.ask(1, 0))].map((_, i) => { const b = document.createElement('button'), k = game.x.ask(2, i); b.textContent = game.words(1, i); b.onpointerdown = e => { b.setPointerCapture(e.pointerId); press(k, true); }; b.onpointerup = b.onpointercancel = () => press(k, false); return b; }));
  staged();
}
async function tried(text) {                               // the trial player plays three copies of it; the one on the screen is not touched
  const said = []; $('tried').textContent = '';
  for (let i = 1; i < 4; i++) { const c = await copy(); if (c.give(0, text) < 0) return; c.x.again(i); const s = c.x.try_(); said.push([c.x.sheet(9, 0), s]); if (text !== sheet) return; }
  const won = said.filter(([o]) => o === 1), over = said.some(([o]) => o === 3);
  $('tried').textContent = over ? 'A robot player tried it three times and it runs to the end.' : won.length === 3 ? `A robot player won all 3 tries, the quickest in ${Math.min(...won.map(w => w[1]))} seconds.` : won.length ? `A robot player won ${won.length} of 3 tries.` : 'A robot player lost all 3 tries. Try "easier", "more time" or "more lives".';
}
function heard(m, asked, did, how) {
  const x = m.x, out = [], b = bytes(asked), cut = (i, k) => new TextDecoder().decode(b.slice(i, k)); let at = 0, odd = 0;
  for (let i = 0; i < x.sheet(20, 0); i++) { const f = x.sheet(21, i), t = x.sheet(22, i); if (x.sheet(23, i)) continue; out.push(cut(at, f)); const s = document.createElement('s'); s.textContent = cut(f, t); out.push(s); at = t; odd++; }
  out.push(cut(at, b.length)); $('heard').replaceChildren(...out);
  const notes = []; if (!did) notes.push(how === 1 ? 'I found nothing there that I can make a game from.' : 'I found nothing there that changes this game.');
  if (odd) notes.push(odd === 1 ? 'I don\'t know the underlined word yet, so I left it out.' : 'I don\'t know the underlined words yet, so I left them out.');
  const be = x.sheet(25, 0); if (be >= 0) notes.push(`You can't play as a ${m.name(4, be)} yet, only a boat, a buggy or a plane.`);
  if (x.sheet(24, 0) > 0) notes.push('There was no room for all of it: a game holds 10 kinds of thing and 160 things.');
  $('notes').textContent = notes.join(' ');
}

// ---- by hand: the page writes a sheet, and Capstan reads it as it would anybody's ----
const facts = () => ({ of: [...Array(8)].map((_, i) => game.x.sheet(3, i)), seconds: game.x.sheet(0, 0), lives: game.x.sheet(1, 0), rows: [...Array(game.x.sheet(2, 0))].map((_, i) => [4, 5, 6, 7, 8].map(w => game.x.sheet(w, i))) });
const word = (l, i) => game.name(3, l * 10 + i);
function written(f) {
  return ['keel-sheet-1', ...f.of.map((v, i) => `${game.name(2, i)} ${word(i, v)}`), `seconds ${f.seconds}`, `lives ${f.lives}`, ...f.rows.map(r => `thing ${r[1]} ${game.name(4, r[0])} ${word(8, r[2])} ${word(9, r[3])} ${word(10, r[4])}`), ''].join('\n');
}
async function byHand(change) { const f = facts(); change(f); $('heard').textContent = $('notes').textContent = ''; if (!await make(0, written(f))) { $('notes').textContent = 'That doesn\'t fit: a game holds at most 40 of one thing and 160 things in all.'; shown(); } }
const LABEL = { shoots: 'Can shoot', player: 'You drive', goal: 'To win', hurts: 'hurts you', blocks: 'in the way', scenery: 'just there', target: 'to shoot', collect: 'to collect' }, GOAL = { collect: 'collect them all', survive: 'last the time', score: 'get the most', clear: 'shoot them all' }, big = s => s[0].toUpperCase() + s.slice(1);
const select = (id, name, options, value, on) => { const s = document.createElement('select'); s.id = id; s.setAttribute('aria-label', name); options.forEach((o, i) => s.add(new Option(o, i))); s.value = value; s.onchange = () => on(+s.value); return s; };
const button = (t, name, on) => { const b = document.createElement('button'); b.textContent = t; b.setAttribute('aria-label', name); b.onclick = on; return b; };
function shown() {
  const f = facts(), n = l => [...Array(game.x.sheet(10, l))].map((_, i) => word(l, i));
  $('title').textContent = game.name(1, 0); $('text').value = sheet; $('undo').disabled = !history_.length; $('space').textContent = f.of[7] ? 'space to shoot' : f.of[3] === 2 ? 'up and down to climb and dive' : 'space to jump';
  $('choices').replaceChildren(...f.of.map((v, i) => { const l = document.createElement('label'), name = LABEL[game.name(2, i)] || big(game.name(2, i)); l.append(name, select('c' + i, name, n(i).map(o => i === 6 ? GOAL[o] : o), v, k => byHand(f => { f.of[i] = k; if (i === 0) { if (k === 0 && f.of[3] === 1) f.of[3] = 0; if (k && f.of[3] === 0) f.of[3] = 1; } if (i === 3) { if (k === 0) f.of[0] = 0; if (k === 1 && !f.of[0]) f.of[0] = 1; } }))); return l; }),
    ...[['Seconds', 'seconds', 10, 600], ['Lives', 'lives', 1, 9]].map(([name, key, least, most]) => { const l = document.createElement('label'), e = document.createElement('input'); e.type = 'number'; e.id = key; e.min = least; e.max = most; e.value = f[key]; e.onchange = () => byHand(f => { f[key] = Math.min(most, Math.max(least, Math.round(+e.value) || least)); }); l.append(name, e); return l; }));
  $('things').replaceChildren(...f.rows.map((r, i) => {
    const d = document.createElement('div'), b = document.createElement('b'), c = document.createElement('span'), how = document.createElement('div'), name = game.name(5, r[0]); d.className = 'thing'; c.className = 'n'; how.className = 'how'; b.textContent = big(r[1] === 1 ? game.name(4, r[0]) : name); c.textContent = r[1];
    how.append(select('d' + i, 'What the ' + name + ' do', n(8), r[2], k => byHand(f => { f.rows[i][2] = k; })), select('m' + i, 'What the ' + name + ' are for', n(9).map(o => LABEL[o]), r[3], k => byHand(f => { f.rows[i][3] = k; })), select('z' + i, 'How large the ' + name + ' are', n(10), r[4], k => byHand(f => { f.rows[i][4] = k; })));
    d.append(button('−', 'Fewer ' + name, () => byHand(f => { if (--f.rows[i][1] < 1) f.rows.splice(i, 1); })), c, button('+', 'More ' + name, () => byHand(f => { f.rows[i][1]++; })), b, button('×', 'Remove the ' + name, () => byHand(f => { f.rows.splice(i, 1); })), how); return d;
  }));
  const add = $('add'), have = new Set(f.rows.map(r => r[0])); add.replaceChildren(new Option('Choose', -1), ...[...Array(KINDS)].map((_, k) => k).filter(k => !have.has(k)).map(k => new Option(big(game.name(5, k)), k))); add.disabled = f.rows.length >= 10;
  const w = game.x.sheet(11, 0); if (w) $('notes').textContent += w === 1 ? ' There is nothing here to win with. Add something to collect, or change how it is won.' : ' Nothing here can hurt you, so it is won by waiting.';
}
const KINDS = 28;

// ---- the picture ----
async function staged() {
  const x = game.x, n = x.shapes(); if (n <= 0) { $('notes').textContent = 'This game could not be drawn.'; $('wait').hidden = true; return; }
  try {
    scene ||= await Scene.open({ canvas: $('scene'), wasm: unpacked(SCENE), light: phone, near: .3, far: 2500 }); if (x !== game.x) return;
    const l = list(x, x.sky()), sky = {}; let at = 0; for (const [name, k] of SKY) { const v = [...l.subarray(at, at + k)].map(v => v / (name === 'thick' ? 1e6 : 1000)); sky[name] = k === 1 ? v[0] : v; at += k; }
    scene.weather(sky); scene.cleared(); for (let i = 0; i < n; i++) { const s = list(x, x.shape(i)); if (sent.has(s[0])) continue; if (s[0] >= 1000) sent.add(s[0]); scene.model(s[0], s[1], s.subarray(2)); } scene.settled();
  } catch (e) { console.log('Drawn without the scene: ' + e.message); $('notes').textContent = 'This browser can\'t draw the 3D picture. It needs WebGL 2.'; }
  $('wait').hidden = true;
}
function picture(time) {
  const c = $('scene'), d = Math.min(phone ? 1.25 : 1.5, devicePixelRatio || 1), w = Math.round(c.clientWidth * d), h = Math.round(c.clientHeight * d); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  if (since || !came.length) { const now = list(game.x, game.x.stage()); came = [came.length ? came[1] : now, now, Math.max(since, 1)]; since = 0; }
  const [was, now, n] = came; scene.draw(was, now, (n - 1 + game.x.ask(7, 0) / 1000) / n, time / 1000);
}
const cv = $('picture'), g2 = cv.getContext('2d');
function words() {
  const w = cv.clientWidth, h = cv.clientHeight, d = Math.min(2, devicePixelRatio || 1); if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); }
  const { x, text } = game, p = x.show(), [n, m] = new Int32Array(x.memory.buffer, p, 2), s = new Int32Array(x.memory.buffer, p + 8, n + 2 * m), H = cv.height / 2, W = cv.width / 2, k = Math.min(H, W * 1.25) / 1000;
  g2.clearRect(0, 0, cv.width, cv.height); g2.shadowColor = '#000b'; g2.shadowBlur = 8 * d; g2.textBaseline = 'middle';
  for (let i = 0; i < n; i += 11) { if (s[i + 2]) continue; const how = s[i + 6], at = s[i + 7]; g2.fillStyle = '#' + s[i + 1].toString(16).padStart(6, '0'); g2.font = `600 ${s[i + 5] * k}px Fredoka, system-ui, sans-serif`; g2.textAlign = ['left', 'center', 'right'][how + 1]; g2.fillText(text(s[n + 2 * at], s[n + 2 * at + 1]), W + how * (W - 50 * k), H - s[i + 4] * H / 1000); }
}
function frame(t) {
  requestAnimationFrame(frame); if (!game) return;
  (navigator.getGamepads?.() || []).forEach((p, i) => { if (!p || i) return; p.axes.slice(0, 8).forEach((v, a) => game.x.tell(2, i, a, Math.round(v * 1000))); p.buttons.slice(0, 20).forEach((b, a) => game.x.tell(3, i, a, Math.round(b.value * 1000))); });
  since += game.x.pass(Math.min(1e6, Math.max(0, Math.round((t - last) * 1000)))); last = t; if (scene) picture(t); words();
}

// ---- keys, fingers and buttons ----
function press(i, on) { if (i === undefined || on === held.has(i)) return; held[on ? 'add' : 'delete'](i); game.x.tell(on ? 1 : 0, i, 0, 0); }
function pause(on) { stopped = on; game.x.tell(on ? 6 : 7, 0, 0, 0); $('pause').textContent = on ? 'Go on' : 'Pause'; }
const typing = e => /^(TEXTAREA|INPUT|SELECT|SUMMARY)$/.test(e.target.tagName) || (e.target.tagName === 'BUTTON' && /^(Space|Enter)$/.test(e.code));
addEventListener('keydown', e => { const i = game?.keys[e.code]; if (i === undefined || e.ctrlKey || e.metaKey || e.altKey || typing(e)) return; e.preventDefault(); if (!e.repeat) press(i, true); });
addEventListener('keyup', e => { if (game) press(game.keys[e.code], false); });
const release = () => { held.clear(); game?.x.tell(5, 0, 0, 0); };
addEventListener('blur', release); addEventListener('focusin', e => { if (typing(e)) release(); }); document.addEventListener('visibilitychange', () => { if (document.hidden && game) pause(true); });
let from = null; cv.onpointerdown = e => { from = e.clientX; cv.focus({ preventScroll: true }); cv.setPointerCapture(e.pointerId); }; cv.onpointerup = cv.onpointercancel = () => { from = null; };
cv.onpointermove = e => { if (from === null) return; const x = Math.round(e.clientX - from); from += x; game.x.tell(4, x, 0, 0); };
const ask = async how => { const t = $('ask').value.trim(); if (!t) return $('ask').focus(); $('new').disabled = $('change').disabled = true; try { if (await make(how, t)) cv.focus({ preventScroll: true }); } finally { $('new').disabled = $('change').disabled = false; } };
$('new').onclick = () => ask(1); $('change').onclick = () => ask(2);
$('ask').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(1); } };
$('ideas').replaceChildren(...IDEAS.map(t => button(t, t, () => { $('ask').value = t; ask(1); })));
$('add').onchange = e => { const k = +e.target.value; if (k >= 0) byHand(f => f.rows.push([k, 3, game.x.usual(k, 0), game.x.usual(k, 1), 1])); };
$('undo').onclick = async () => { const s = history_.pop(); if (s) { $('heard').textContent = $('notes').textContent = ''; await make(0, s, false); } };
$('pause').onclick = () => pause(!stopped);
$('again').onclick = async () => { seed = (seed + 1) % 1000000; await make(0, sheet, false); cv.focus({ preventScroll: true }); };
$('copy').onclick = () => navigator.clipboard.writeText(sheet).then(() => { $('copy').textContent = 'Copied'; setTimeout(() => $('copy').textContent = 'Copy', 1500); }, () => $('text').select());
$('use').onclick = async () => { const t = $('text').value.replace(/\r/g, '').trimEnd() + '\n'; $('heard').textContent = $('notes').textContent = ''; if (!await make(0, t)) $('notes').textContent = 'That text is not a game I can open, so nothing was changed.'; };
const start = async was => {
  module_ = await WebAssembly.compile(unpacked(WASM)); if (was?.ask) $('ask').value = was.ask;
  if (!(was?.sheet && await make(0, was.sheet))) { $('ask').value ||= IDEAS[0]; await make(1, IDEAS[0]); }
  last = performance.now(); requestAnimationFrame(frame);
};
const hot = window.claude?.hot, go = d => start(d).catch(e => { $('wait').textContent = 'This page needs a newer browser. ' + e.message; });
hot?.snapshot?.(() => ({ sheet, ask: $('ask').value })); hot?.ready ? hot.ready(go) : go(hot?.data);
}
