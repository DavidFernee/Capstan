// Joins it up: the rides' rules (carnival.wasm, from Capstan), the park, the painter and whoever is playing.
'use strict';
{
const $ = id => document.getElementById(id), touch = matchMedia('(pointer: coarse)').matches, small = touch || new URLSearchParams(location.search).has('small'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
async function fetch_(name, each) { const r = await fetch(name); if (!r.ok) throw Error(name + ' did not load'); if (!r.body) { const b = new Uint8Array(await r.arrayBuffer()); each(b.length); return b; } const l = [], read = r.body.getReader(); let n = 0; for (;;) { const { done, value } = await read.read(); if (done) break; l.push(value); n += value.length; each(value.length); } const o = new Uint8Array(n); let at = 0; for (const p of l) { o.set(p, at); at += p.length; } return o; }
class Rules {
  static async open(bytes) { const { instance } = await WebAssembly.instantiate(bytes, new Proxy({}, { get: () => new Proxy({}, { get: () => () => 0 }) })); const r = new Rules(), e = r.e = instance.exports; if (e._initialize) e._initialize(); e.c_new(); return r; }
  floats(p, n) { return new Float32Array(this.e.memory.buffer, p, n); }
  line() { const p = this.e.c_line(), n = this.floats(p, 1)[0]; return this.floats(p, 8 + n * 8).slice(); }
  state(bench = 0) { return this.floats(this.e.c_state(bench), 256); }
}
// What there is to do. seats: which places can be had; lens: how wide the eye sees at first.
const DO = {
  train: { name: 'Scenic Railway', say: 'Front seat, 967 metres of timber', seats: [0, 10, 18] }, brakeman: { name: 'Be the brakeman', say: 'You hold the only brake', seats: [0] }, wheel: { name: 'Ferris wheel', say: 'Twenty metres up', seats: [8] }, chairs: { name: 'Flying chairs', say: 'Swung out over the paths', seats: [0, 16] },
  ship: { name: 'Swinging ship', say: 'The back row goes highest', seats: [13, 29, 1] }, gallopers: { name: 'Gallopers', say: 'Horses and an organ', seats: [0, 9, 18] }, dodgems: { name: 'Dodgems', say: 'You drive', seats: [0] }, ghost: { name: 'Ghost train', say: 'Something is in there', seats: [0] }, foot: { name: 'Walk about', say: 'And buy fairy floss', seats: [0] } };
const G = window.G = { hour: 'dusk', me: null, yaw: 0, tip: 0, lens: 1.05, brake: 0, keys: new Set(), stick: [0, 0], wait: 0, t: 0, seat: 0, x: 0, z: 0, went: 0, scale: small ? .8 : 1, sound: new Sound(), floss: null, over: 0 };
const tell = (s, long = 5) => { $('tell').textContent = s; $('tell').hidden = !s; G.tell = long; };

function choose(kind, seat = 0) {
  const me = G.me = { kind, i: DO[kind].seats[seat % DO[kind].seats.length], t: 0 }; G.seat = seat; G.yaw = 0; G.tip = { foot: 0, dodgems: -.16, gallopers: -.12, wheel: -.10 }[kind] ?? -.04; G.lens = innerWidth < innerHeight ? 1.25 : 1.05; G.best = 0; G.brake = 0; if (kind !== 'foot') G.floss = null; const e = G.rules.e;
  const fresh = { train: 0, brakeman: 0, wheel: 1, chairs: 2, ship: 3, gallopers: 4 }[kind]; if (fresh !== undefined && !G.keep) e.c_fresh(fresh); G.keep = false; G.off = 3.2;
  if (kind === 'foot') { [G.x, G.z] = G.park.apart(1.5, 15, BODY); G.yaw = Math.PI / 2; tell(touch ? 'Left thumb walks, right thumb looks. The floss stall is ahead on the left.' : 'W A S D to walk, drag to look. The floss stall is ahead on the left.'); }
  else tell({ train: 'Hold on.', brakeman: touch ? 'Pull the lever down to brake. Roll into the platform slowly enough to stop at the mark.' : 'Hold space to brake. Roll into the platform slowly enough to stop at the mark.', dodgems: touch ? 'Left thumb: up for power, sideways to steer.' : 'W for power, A and D to steer.' }[kind] || '');
  $('start').hidden = true; $('play').hidden = false; $('play').dataset.kind = kind; $('seat').hidden = DO[kind].seats.length < 2; $('lever').hidden = kind !== 'brakeman'; $('thumb').hidden = !(touch && (kind === 'foot' || kind === 'dodgems')); $('name').textContent = DO[kind].name; G.sound.start(); buttons();
}
function menu() { G.me = null; $('start').hidden = false; $('play').hidden = true; tell(''); }
function hour(h) { G.hour = h; G.paint.hour(h); for (const b of document.querySelectorAll('[data-hour]')) b.setAttribute('aria-pressed', b.dataset.hour === h); $('time').textContent = { day: 'Day', dusk: 'Dusk', night: 'Night' }[h]; }
function near_stall() { return G.me && G.me.kind === 'foot' && Math.hypot(G.x - 15, G.z - 25.2) < 3; }
function buttons() { const f = G.floss; $('buy').hidden = !(near_stall() && !f); $('bite').hidden = !f; if (f) $('bite').textContent = f.eaten >= .995 ? 'Bin the stick' : 'Bite'; }
function bite() { const f = G.floss; if (!f) return; if (f.eaten >= .995) { G.floss = null; buttons(); return; } if (f.t >= 0) return; f.t = 0; f.from = f.eaten; }

function step(dt) {
  G.t += dt; const e = G.rules.e, me = G.me, K = G.keys, on = (...k) => k.some(x => K.has(x)) ? 1 : 0, mx = Math.max(-1, Math.min(1, on('d', 'arrowright') - on('a', 'arrowleft') + G.stick[0])), my = Math.max(-1, Math.min(1, on('w', 'arrowup') - on('s', 'arrowdown') + G.stick[1]));
  G.over += dt * 120; const n = Math.min(12, Math.floor(G.over)); G.over = Math.min(G.over - n, 1); const kind = me && me.kind, own = kind === 'brakeman', want = own ? Math.max(G.brake, on(' ')) : -1; e.c_tick(n, own ? Math.round(want * 1000) : -1, kind === 'dodgems' ? 1 : 0, Math.round(Math.max(0, Math.abs(my)) * 1000), Math.round((my < -.1 ? 180 : 0) + mx * 58 * (my < -.1 ? -1 : 1)));
  const q = G.q = G.rules.state(me && kind === 'train' ? me.i >> 1 : 4), aboard = kind === 'train' || own;
  // The train goes when it has stood long enough; sooner if whoever plays is waiting in it.
  if (q[1] === 0 && (q[2] === 0 || q[2] === 3)) { if (q[2] === 3 && aboard && !me.done) { me.done = true; home(q); } G.wait += dt; if (G.wait > (aboard ? me.done ? 9 : 3 : 14)) { G.wait = 0; if (me) me.done = false; e.c_release(); } } else G.wait = 0;
  if (q[13] || q[12]) { G.stuck = (G.stuck || 0) + (Math.abs(q[1]) < .05 && q[2] === 2 ? dt : 0); if (G.stuck > 3) { G.stuck = 0; if (aboard) tell('Not enough speed to get over. The crew winch the train home.'); e.c_fresh(0); } } else G.stuck = 0;
  G.park.eye = G.eye || [0, 5, -20]; G.park.tick(dt);
  if (kind === 'foot') { const c = Math.cos(G.yaw), s = Math.sin(G.yaw), v = 2.0 * (on('shift') ? 1.9 : 1), vx = (c * my - s * mx) * v, vz = (s * my + c * mx) * v; let x = G.x + vx * dt, z = G.z + vz * dt; for (const p of G.park.crowd) { const dx = x - p.x, dz = z - p.z, r = Math.hypot(dx, dz); if (r < .6 && r > 0) { x += dx / r * (.6 - r); z += dz / r * (.6 - r); } } [G.x, G.z] = G.park.apart(x, z, BODY); G.went += Math.hypot(vx, vz) * dt; G.pace = Math.hypot(vx, vz); }
  const f = G.floss; if (f && f.t >= 0) { f.t += dt; if (f.t > .42) { f.eaten = Math.min(1, f.from + Math.min(1, (f.t - .42) / .25) / 16); if (!f.heard) { f.heard = true; G.sound.crunch(); } } if (f.t > 1.1) { f.t = -1; f.heard = false; buttons(); } }
  if (me) me.t += dt; if (G.tell > 0 && (G.tell -= dt) <= 0) tell('');
}
function home(q) { const off = Math.abs(q[11]), k = Math.round(q[4] * 3.6); tell(`Home. Top speed ${k} km/h, ${q[5].toFixed(1)} seconds light in the seat, pressed ${q[7].toFixed(1)} times your weight at most${G.me.kind === 'brakeman' && isFinite(off) ? `, stopped ${off < 1 ? 'on the mark' : off.toFixed(1) + ' m from the mark'}` : ''}.`, 9); }

// Where the eye is. In a seat it moves with the seat and turns with the head; the head holds itself a little level, as heads do.
function camera(seat) {
  const me = G.me; if (G.view) { const v = G.view; return { eye: v.eye, ahead: V3.unit(V3.sub(v.to, v.eye)), up: [0, 1, 0], lens: v.l }; }
  // Behind the menu: the front of the park, whole, in what the menu leaves free of the screen.
  if (!me) { const free = 1 - $('board').offsetHeight / innerHeight, lens = .8, tall = Math.tan(lens / 2) * 2, far = Math.max(18.5 / (tall * Math.max(free, .3)), 15.5 / (tall * innerWidth / innerHeight)), eye = [calm ? 0 : Math.sin(G.t * .05) * 4, 5, -far - 1], to = [0, 8.3 - (1 - free) / 2 * far * tall, 0]; return { eye, ahead: V3.unit(V3.sub(to, eye)), up: [0, 1, 0], lens }; }
  if (me.kind === 'foot') { const bob = Math.sin(G.went * 8.6) * .018, c = Math.cos(G.tip); return { eye: [G.x, 1.64 + bob, G.z], ahead: [Math.cos(G.yaw) * c, Math.sin(G.tip), Math.sin(G.yaw) * c], up: [0, 1, 0], lens: G.lens }; }
  if (!seat) return G.cam; const high = me.kind === 'brakeman' ? 1.60 : 1.20, q = G.q; const [ex, ez] = { gallopers: [.10, .17], wheel: [-.22, 0] }[me.kind] || [-.10, 0]; let eye = SET.at(seat, ex, high, ez); const cy = Math.cos(G.yaw), sy = Math.sin(G.yaw), ct = Math.cos(G.tip), st = Math.sin(G.tip); let u = SET.way(seat, 0, 1, 0), a = SET.way(seat, -ct * cy, st, -ct * sy); const level = me.kind === 'train' || me.kind === 'brakeman' ? .35 : .15; u = V3.unit(V3.mix(u, [0, 1, 0], level)); if (Math.abs(V3.dot(u, a)) > .99) u = SET.way(seat, 0, 1, 0);
  if ((me.kind === 'train' || me.kind === 'brakeman') && !calm) { const v = q[1] / 16, t = G.t; const j = v * v * .012; eye = V3.add(eye, [Math.sin(t * 61) * j, Math.sin(t * 83 + 1) * j, Math.sin(t * 71 + 2) * j]); }
  return { eye, ahead: V3.unit(a), up: u, lens: G.lens };
}
function draw(w, h) {
  const p = G.park, q = G.q, me = G.me; p.eye = G.eye || [0, 5, -20]; let s = p.set(q, me); const cam = G.cam = camera(s.seat); G.eye = cam.eye; const right = V3.unit(V3.cross(cam.ahead, cam.up)), up = V3.cross(right, cam.ahead);
  const f = G.floss; if (f) { const u = f.t >= 0 ? Math.min(1, f.t / .42) * (1 - Math.max(0, Math.min(1, (f.t - .7) / .4))) : 0, k = u * u * (3 - 2 * u), at = V3.add(V3.add(V3.add(cam.eye, cam.ahead, .58 - .30 * k), right, .21 - .19 * k), up, -.50 + .22 * k), m = SET.put(SET.basis(right, up, V3.unit(V3.cross(right, up)), at), SET.tilt(.16 - .16 * k)); (s.things.get('floss_stick') || s.things.set('floss_stick', []).get('floss_stick')).push({ at: m }); if (f.eaten < .995) s.floss.push({ at: SET.put(m, [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, .035, 0]), eaten: f.eaten, hue: f.hue, luck: .37 }); }
  G.paint.paint(cam, s.things, s.folk, s.floss, G.t, w, h); G.right = right; return s;
}
function show() {
  const q = G.q, me = G.me; if (!me) return; const k = me.kind; let v = 0, g = null; if (k === 'train' || k === 'brakeman') { v = q[1]; g = q[15]; } else if (k === 'dodgems') v = Math.hypot(q[104], q[105]); else if (k === 'chairs') { v = q[41] * (3.8 + 3 * Math.sin(q[43])); g = 1 / Math.cos(q[43]); } else if (k === 'ship') { v = Math.abs(q[46]) * 10; g = q[51]; } else if (k === 'wheel') v = q[21] * 8.3; else if (k === 'gallopers') v = q[49] * 4.7;
  G.pace = k === 'foot' ? G.pace : v; const has = k !== 'foot' && k !== 'ghost'; $('speed').textContent = has ? `${Math.round(v * 3.6)} km/h` : ''; $('press').textContent = g === null || !has ? '' : `${g.toFixed(1)} g`; buttons(); if (k === 'brakeman') $('shoe').style.transform = `translateY(${Math.max(G.brake, G.keys.has(' ') ? 1 : 0) * 96}px)`;
}
function hear(dt) { const q = G.q, c = G.park.car(q[0]), p = { train: [c[9], c[10], c[11]], organ: [0, 3, 40], dodgems: [-34, 1, 33], stall: [15.5, 1, 27.3], ship: [-27, 5, 66], chairs: [25, 5, 64], ghost: [21, 1, 99] }; let talk = 0; for (const o of G.park.crowd) { const d = Math.hypot(o.x - G.eye[0], o.z - G.eye[2]); if (d < 14) talk += 1 / (3 + d); } G.sound.hear(q, { eye: G.eye, right: G.right }, G.me && { ...G.me, pop: G.park.pop }, p, talk * .8, dt, G.me ? G.pace || 0 : 0); }
let last = 0, slow = 16, shown = 0;
function frame(now) {
  if (G.stopped) return; requestAnimationFrame(frame); if (document.hidden) { last = now; return; } const raw = now - last, dt = Math.min(.05, raw / 1000); last = now; if (raw < 200) slow += (raw - slow) * .04; if (now - shown > 900) { shown = now; const s = G.scale; if (slow > 27) G.scale = Math.max(.45, s * .88); else if (slow < 18.5) G.scale = Math.min(1, s * 1.05); if (Math.abs(s - G.scale) > .01) size(); }
  step(dt); draw(G.canvas.width, G.canvas.height); show(); if (G.sound.c) hear(dt);
}
function size() { const r = Math.min(devicePixelRatio || 1, small ? 2 : 1.75) * G.scale, w = Math.max(2, Math.round(innerWidth * r)), h = Math.max(2, Math.round(innerHeight * r)); if (G.canvas.width !== w || G.canvas.height !== h) { G.canvas.width = w; G.canvas.height = h; } }

async function open() {
  let got = 0; const all = 9448704, each = n => { got += n; $('wait').textContent = `Opening the gates: ${Math.min(99, got / all * 100 | 0)}%`; }, get = n => fetch_(n, each); const [wasm, shapes, people, floss, ...pics] = await Promise.all(['carnival.wasm', 'shapes.bin', 'people.bin', 'floss.bin', 'ground.webp', 'faces.webp', 'locks.webp', 'floss.webp'].map(get)); $('wait').textContent = 'Lighting the lamps…';
  const [S, P, F, ground, faces, locks, threads] = await Promise.all([unpack(shapes), unpack(people), unpack(floss), ...pics.map((p, i) => createImageBitmap(new Blob([p], { type: 'image/webp' }), i === 1 ? { premultiplyAlpha: 'none' } : {}))]); G.rules = await Rules.open(wasm); G.canvas = $('see'); size(); await new Promise(q => setTimeout(q)); G.paint = new Painter(G.canvas, S, P, F, { ground, faces, locks, floss: threads }, small); G.park = new Park(G.rules.line(), P.index, small); G.park.build(G.paint); hour(G.hour); G.q = G.rules.state(0); G.park.eye = [0, 5, -20];
  G.canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); tell('The picture was lost. Reload the page to go on.', 1e9); G.stopped = true; }); G.near = fetch_('near.bin', () => {}).then(unpack).then(F => G.paint.finer(F)).catch(e => console.warn('people stay as they are: ' + e.message)); G.step = step; G.draw = draw; G.choose = choose; G.setHour = hour; G.menu = menu; $('wait').textContent = ''; $('go').inert = false; G.ready = true; if (!location.search.includes('still')) requestAnimationFrame(t => { last = t; frame(t); });
}
// ---- hands ----
$('go').innerHTML = Object.entries(DO).map(([k, d]) => `<button data-do="${k}"><b>${d.name}</b><span>${d.say}</span></button>`).join('');
document.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.do) choose(b.dataset.do); else if (b.dataset.hour) hour(b.dataset.hour); else if (b.id === 'leave') menu(); else if (b.id === 'seat') { G.keep = true; choose(G.me.kind, G.seat + 1); } else if (b.id === 'buy') { G.floss = { eaten: 0, hue: Math.random(), t: -1 }; buttons(); } else if (b.id === 'bite') bite(); else if (b.id === 'time') hour({ day: 'dusk', dusk: 'night', night: 'day' }[G.hour]); b.blur(); });
addEventListener('keydown', e => { const k = e.key.toLowerCase(); if (!G.me) return; if (k === 'escape') return menu(); if (k === 'e') G.floss ? bite() : near_stall() && $('buy').click(); if (k === 'c' && !$('seat').hidden && !e.repeat) $('seat').click(); if ([' ', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)) e.preventDefault(); G.keys.add(k); }); addEventListener('keyup', e => G.keys.delete(e.key.toLowerCase())); addEventListener('blur', () => G.keys.clear());
const held = new Map(), C = $('see'), turn = (dx, dy) => { const k = G.lens / innerHeight * 1.5; G.yaw += -dx * k * (G.me && G.me.kind === 'foot' ? 1 : 1); G.tip = Math.max(-1.35, Math.min(1.35, G.tip + dy * k)); if (G.me && G.me.kind !== 'foot') G.yaw = Math.max(-2.9, Math.min(2.9, G.yaw)); };
C.addEventListener('pointerdown', e => { C.setPointerCapture(e.pointerId); held.set(e.pointerId, [e.clientX, e.clientY]); }); C.addEventListener('pointermove', e => { const p = held.get(e.pointerId); if (!p) return; const l = [...held.values()], was = l.length > 1 ? Math.hypot(l[0][0] - l[1][0], l[0][1] - l[1][1]) : 0, dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; if (l.length > 1) { const is = Math.hypot(l[0][0] - l[1][0], l[0][1] - l[1][1]); if (was > 0 && is > 0) G.lens = Math.max(.25, Math.min(1.5, G.lens * was / is)); } else turn(dx, dy); });
for (const n of ['pointerup', 'pointercancel']) C.addEventListener(n, e => held.delete(e.pointerId)); C.addEventListener('wheel', e => { e.preventDefault(); G.lens = Math.max(.25, Math.min(1.5, G.lens * Math.exp(e.deltaY * .001))); }, { passive: false }); for (const n of ['gesturestart', 'gesturechange']) addEventListener(n, e => e.preventDefault());
const T = $('thumb'), stick = e => { const r = T.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 2 - 1, y = 1 - (e.clientY - r.top) / r.height * 2, l = Math.max(1, Math.hypot(x, y)); G.stick = [x / l, y / l]; T.firstElementChild.style.transform = `translate(${x / l * 34}px, ${-y / l * 34}px)`; }, loose = () => { G.stick = [0, 0]; T.firstElementChild.style.transform = ''; }; T.addEventListener('pointerdown', e => { T.setPointerCapture(e.pointerId); stick(e); }); T.addEventListener('pointermove', e => T.hasPointerCapture(e.pointerId) && stick(e)); T.addEventListener('pointerup', loose); T.addEventListener('pointercancel', loose);
const L = $('lever'), pull = e => { const r = L.getBoundingClientRect(); G.brake = Math.max(0, Math.min(1, (e.clientY - r.top - 28) / (r.height - 56))); }; L.addEventListener('pointerdown', e => { L.setPointerCapture(e.pointerId); pull(e); }); L.addEventListener('pointermove', e => L.hasPointerCapture(e.pointerId) && pull(e)); for (const n of ['pointerup', 'pointercancel']) L.addEventListener(n, () => { G.brake = 0; });
addEventListener('resize', () => G.canvas && size()); document.addEventListener('visibilitychange', () => G.sound.hush(document.hidden));
open().catch(e => { $('wait').textContent = 'The park could not open: ' + e.message; console.error(e); });
}
