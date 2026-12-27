// The page's half of the flight: hands in, sound and picture out, sixty times a second. Every rule is in flight.wasm, which is made from Capstan.
'use strict';
const $ = id => document.getElementById(id), STEPS = 120, clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const READY = 0, OUTWARD = 1, DOWN = 3, LOST = 4, FULL = 0, EASY = 1, SHOWN = 2;
const finger = matchMedia('(pointer: coarse)').matches;
let rules, painter, gates = [], mode = EASY, playing = false, paused = false, outside = false, debt = 0, last = 0, clock = 0, was = {}, wreck = null, near = 0;
const hands = { pull: 0, roll: 0, push: 0, throttle: 0, flaps: 0, brake: 0, wheels: 1 }, held = new Set(), look = { x: 0, y: 0, back: true }, thumb = { x: 0, y: 0 }, chase = { way: null };

// The menu is a cold cockpit panel (examples/shroud/menus). If it cannot be shown, the plain buttons of the start card are there instead.
const FLIGHTS = [EASY, FULL, SHOWN], SMALL = 'A game, and nothing in it is for training. No defence force or manufacturer made or approved it. The land is made from open data.';
let front = null, cabin = null, choice = 0, noise = 7, best = 0, covered = 0;
async function panel() {
  if (front) return; cabin ||= Sound.open(); const d = new Date();
  try {
    front = await Front.show({ wasm: await got('menu-panel.wasm'), sounds: await got('menu-sounds.wasm'), sound: cabin, note: SMALL, name: 'First Solo, the cockpit', more: [['Credits', () => front && front.sheet($('credits'))]], tell: [[3, noise], [4, choice], [10, d.getHours() * 60 + d.getMinutes()], [11, best]], failed: () => { front = null; },
      on: (id, v) => { if (id === 2) choice = v; if (id === 3) { noise = v; sound.level(); } if (id === 4) front.sheet($(finger ? 'thumbs' : 'keys')); if (id === 105) { const f = front; front = null; if (painter) show(FLIGHTS[v]); else { waiting = FLIGHTS[v]; sound.start(); $('go').hidden = true; } f.close(); } } });
  } catch (e) { console.error(e); front = null; }
}

// What the page needs, from beside it, or from inside it when it has been made into one file.
async function got(name) { const inside = window.INSIDE && window.INSIDE[name]; if (inside) return Uint8Array.from(atob(inside), c => c.charCodeAt(0)); const r = await fetch(name); if (!r.ok) throw new Error(`${name}: ${r.status}`); return new Uint8Array(await r.arrayBuffer()); }
const ints = (at, n) => new Int32Array(rules.memory.buffer, at, n);
// The menu comes first, by itself; then what the first picture needs, small copies of the land with it; then, except on a phone, the land in full.
let waiting = null, come = 0; const NEEDS = ['flight.wasm', 'shapes.bin', 'land.bin', 'far', 'wide', 'field', 'runway.jpg', 'water.png'], full = !!window.INSIDE;
const picture = (b, png) => createImageBitmap(new Blob([b], { type: png ? 'image/png' : 'image/jpeg' }), { colorSpaceConversion: 'none' });
function getting() { const w = $('wait'); if (w) w.textContent = come < NEEDS.length ? `Getting the aircraft ready: ${come} of ${NEEDS.length}` : 'Getting the aircraft ready: starting her up'; }
async function alive(wasm) { const none = () => { throw new Error('the game asked for something a page has not got'); }, module = await WebAssembly.compile(wasm), needs = {}; for (const i of WebAssembly.Module.imports(module)) (needs[i.module] ||= {})[i.name] = none; return (await WebAssembly.instantiate(module, needs)).exports; }
async function open() {
  getting(); const warm = Painter.warm($('view')), seen = panel(); await Promise.race([seen, new Promise(r => setTimeout(r, 4000))]);
  const [wasm, shapes, land, ...maps] = await Promise.all(NEEDS.map(async n => { const b = await got(n.includes('.') ? n : n + (full ? '.jpg' : '_s.jpg')); come++; getting(); return b; }));
  rules = await alive(wasm); const [far, wide_, field, runway, water] = await Promise.all(maps.map((b, i) => picture(b, i === 4))), _ = Near.chart(water), solid = await unpack(shapes), country = await unpack(land); await warm;
  painter = new Painter($('view'), solid, country, { far, wide: wide_, field, runway, water }, got, finger); painter.scale = Math.min(devicePixelRatio || 1, finger ? 1.25 : 1.5); const [x0, z0, cell, wide] = painter.country.grid; const at_ = rules.g_hills(x0, z0, cell, wide, painter.country.nz); new Int16Array(rules.memory.buffer, at_, painter.country.high.length).set(painter.country.high); begin(SHOWN); playing = false; $('wait').remove(); $('go').inert = false; requestAnimationFrame(turn); Display.open();
  if (waiting !== null) show(waiting); try { await Crash.ready(await alive(await got('crash.wasm')), painter); } catch (e) { console.error(e); } await sound.fetch(); if (full || finger) return;
  for (const [n, map] of [['field', 'uField'], ['far', 'uFarMap'], ['wide', 'uWideMap']]) try { const b = await picture(await got(n + '.jpg')); painter.country.better(map, b); } catch (e) { console.error(e); }
}
function begin(m) {
  mode = m; rules.g_new(m); const s = state(); gates = []; const l = ints(rules.g_gates(), s.of * 3); for (let i = 0; i < s.of; i++) gates.push([l[i * 3], l[i * 3 + 2], l[i * 3 + 1]]);
  Object.assign(hands, { pull: 0, roll: 0, push: 0, throttle: 0, flaps: 0, brake: 0, wheels: 1 }); Object.assign(look, { x: 0, y: 0 }); debt = 0; was = { gate: 0, stage: 0 }; chase.way = null; paused = false; playing = true; wreck = null; near = 0; words = ''; sound.fresh(); if (Display.up) document.body.classList.add('drawn'); if (painter) painter.country.fallen = null;
}
function state() { const v = ints(rules.g_state(), 20); return { stage: v[0], ended: v[1], gate: v[2], of: v[3], clean: v[4], close: v[5], points: v[6], advice: v[7], seconds: v[8], touching: v[9], stalled: v[10], pull: v[11], roll: v[12], push: v[13], throttle: v[14], flaps: v[15], wheels: v[16], aside: v[17], landing: v[18], hoop: v[19] }; }
function pose() { const p = new Float32Array(rules.memory.buffer, rules.g_pose(), 25); const t = i => [p[i], p[i + 1], p[i + 2]]; return { place: t(0), speed: t(3), back: t(6), up: t(9), left: t(12), high: p[15], air: p[16], power: p[17], flaps: p[18], gear: p[19], felt: p[20], sank: p[21], pitching: p[22], rolling: p[23], yawing: p[24] }; }

// Hands.
const KEYS = { ArrowDown: 'back', KeyS: 'back', ArrowUp: 'ahead', KeyW: 'ahead', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', KeyQ: 'left foot', KeyE: 'right foot', KeyR: 'more', PageUp: 'more', Equal: 'more', KeyF: 'less', PageDown: 'less', Minus: 'less', KeyB: 'brake' };
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return; const k = KEYS[e.code]; if (k) { if (playing) e.preventDefault(); held.add(k); return; } if (e.repeat || !playing) return;
  if (e.code === 'KeyG') legs(); if (e.code === 'KeyV') flap(); if (e.code === 'KeyC') view(); if (e.code === 'KeyP' || e.code === 'Escape') pause(); if (e.code === 'KeyM') sound.hush();
});
addEventListener('keyup', e => held.delete(KEYS[e.code])); addEventListener('blur', () => { held.clear(); if (playing && !paused && !over()) pause(); });
const legs = () => { hands.wheels = hands.wheels ? 0 : 1; }, flap = () => { hands.flaps = hands.flaps >= 1000 ? 0 : hands.flaps + 500; }, view = () => { outside = !outside; look.x = look.y = 0; chase.way = null; }, over = () => state().stage >= DOWN;
function pause() { if (!playing) return; paused = !paused; $('stop').textContent = paused ? 'Go on' : 'Pause'; sound.quiet(paused); }
// A key is a hand that takes a moment to get there and back.
const ease = (v, to, by) => v < to ? Math.min(v + by, to) : Math.max(v - by, to);
function grip(dt) {
  const one = (a, b) => (held.has(a) ? 1 : 0) - (held.has(b) ? 1 : 0); let pull = one('back', 'ahead'), roll = one('right', 'left'), push = one('right foot', 'left foot'), brake = held.has('brake') || $('hold').dataset.on ? 1 : 0; hands.throttle = clamp(hands.throttle + one('more', 'less') * 620 * dt, 0, 1000);
  const pad = navigator.getGamepads && [...navigator.getGamepads()].find(p => p && p.connected); let direct = false;
  if (pad) { const dead = v => Math.abs(v) < .1 ? 0 : (v - Math.sign(v) * .1) / .9, x = dead(pad.axes[0] || 0), y = dead(pad.axes[1] || 0), b = i => pad.buttons[i] ? pad.buttons[i].value : 0; if (x || y) { roll = x; pull = y; direct = true; } push = push || dead(pad.axes[2] || 0); hands.throttle = clamp(hands.throttle + (b(7) - b(6)) * 620 * dt, 0, 1000); brake = Math.max(brake, b(0)); for (const [i, f] of [[2, legs], [3, flap], [5, view], [9, pause]]) { const on = b(i) > .5; if (on && !was['pad' + i]) f(); was['pad' + i] = on; } }
  if (thumb.x || thumb.y) { roll = thumb.x; pull = thumb.y; direct = true; } const curve = v => v * (.35 + .65 * Math.abs(v)), quick = (mode === EASY ? 3400 : 2600) * dt;
  if (direct) { hands.roll = curve(roll) * 1000; hands.pull = curve(pull) * 1000; } else { hands.roll = ease(hands.roll, roll * (mode === EASY ? 850 : 700), quick); hands.pull = ease(hands.pull, pull * (mode === EASY ? 700 : 520), quick); } hands.push = ease(hands.push, push * 700, quick); hands.brake = brake * 900;
}
// Looking round with a mouse or a finger, and thumbs on the stick and the lever.
// Two fingers, or a wheel, bring her nearer or put her further off from outside, and narrow or widen the view from the seat.
let drag = null; const canvas = $('view'), zoom = { out: 1, seat: 1 }, touching = new Map();
function nearer(k) { if (outside) zoom.out = clamp(zoom.out / k, .5, 5); else zoom.seat = clamp(zoom.seat * k, .8, 4); }
const apart = () => { const [a, b] = [...touching.values()]; return Math.max(Math.hypot(a.x - b.x, a.y - b.y), 10); };
canvas.addEventListener('pointerdown', e => { touching.set(e.pointerId, { x: e.clientX, y: e.clientY }); drag = touching.size === 1 ? { x: e.clientX, y: e.clientY } : null; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', e => {
  if (!touching.has(e.pointerId)) return; const was_ = touching.size === 2 ? apart() : 0; touching.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (was_) { nearer(apart() / was_); return; }
  if (!drag) return; const k = outside ? 1 : 1 / zoom.seat; look.x = clamp(look.x + (e.clientX - drag.x) * .0045 * k, -2.5, 2.5); look.y = clamp(look.y + (e.clientY - drag.y) * .0045 * k, -1.1, 1.2); drag = { x: e.clientX, y: e.clientY };
});
for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, e => { touching.delete(e.pointerId); const l = [...touching.values()]; drag = l.length === 1 ? { ...l[0] } : null; });
canvas.addEventListener('wheel', e => { e.preventDefault(); if (playing) nearer(Math.exp(-clamp(e.deltaY, -120, 120) * (e.ctrlKey ? .01 : .0016))); }, { passive: false }); for (const n of ['gesturestart', 'gesturechange']) addEventListener(n, e => e.preventDefault());
canvas.addEventListener('dblclick', () => { look.x = look.y = 0; zoom.out = zoom.seat = 1; });
function hold(el, move, off) { let id = null; el.addEventListener('pointerdown', e => { id = e.pointerId; el.setPointerCapture(id); move(e); e.preventDefault(); }); el.addEventListener('pointermove', e => { if (e.pointerId === id) move(e); }); for (const n of ['pointerup', 'pointercancel']) el.addEventListener(n, e => { if (e.pointerId === id) { id = null; if (off) off(); } }); }
hold($('stick'), e => { const r = $('stick').getBoundingClientRect(); let x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1; const l = Math.max(1, Math.hypot(x, y)); thumb.x = x / l || .0001; thumb.y = y / l; $('knob').style.transform = `translate(${thumb.x * 48}px, ${thumb.y * 48}px)`; }, () => { thumb.x = thumb.y = 0; hands.roll = hands.pull = 0; $('knob').style.transform = ''; });
hold($('power'), e => { const r = $('power').getBoundingClientRect(); hands.throttle = clamp((r.bottom - r.height * .045 - e.clientY) / (r.height * .809), 0, 1) * 1000; });
$('legs').onclick = legs; $('flap').onclick = flap; $('hold').onclick = () => { const h = $('hold'); if (h.dataset.on) delete h.dataset.on; else h.dataset.on = 1; h.style.color = h.dataset.on ? 'var(--hot)' : ''; };
$('eye').onclick = e => { view(); e.target.blur(); }; $('stop').onclick = e => { pause(); e.target.blur(); }; $('hush').onclick = e => { sound.hush(); e.target.blur(); };

// Sound. The aircraft is worked out as she flies by lib/heard.cap, and played by hear.js; the two notes for a ring are struck steel bars from programs/noises.cap. Only the stall warner's tone is made here.
const LEANS = [.22, .31]; // the wing's lean to the wind, radians, where the shaking begins and where flying.cap has her stalled
const sound = {
  on: true, live: null, still: true, out: null, spare: 0,
  async fetch() {
    for (const n of ['ring', 'ring2']) try { const b = await got(n + '.wav'); cabin.add(n, new DataView(b.buffer).getUint32(24, true), false, new Int16Array(b.buffer.slice(44))); } catch (e) { console.error(e); }
    const C = window.AudioContext || window.webkitAudioContext; if (!C || !window.Worker) return; try { let c = cabin && cabin.context, rate = c && c.sampleRate; if (!rate) { c = new C(); rate = c.sampleRate; c.close().catch(() => {}); } this.live = await Hear.open(await got('heard.wasm'), rate); } catch (e) { console.error(e); }
  },
  start() { this.still = false; this.level(); },
  // Into the page's sound, through a gate of its own: it follows the menu's loudness, and closes softly.
  gate(open) { const c = cabin && cabin.context; if (!c) return null; if (!this.out) { this.out = c.createGain(); this.out.gain.value = 0; this.out.connect(c.destination); } this.out.gain.setTargetAtTime(open && this.on ? noise * noise / 70 : 0, c.currentTime, open ? .05 : .12); return c; },
  play() { const c = this.gate(true); if (c) this.live.play(c, this.out); },
  run(p, s, outer, off) {
    const c = cabin && cabin.context, t = c ? c.currentTime : 0; if (this.still) return; if (s.stalled && t > (this.next || 0)) { this.tone(420, .12, .10); this.next = t + .2; } const h = this.live; if (!h) return;
    const lean = Math.atan2(-V.dot(p.speed, p.up), Math.max(-V.dot(p.speed, p.back), 1)), torn = s.stalled ? 1 : p.air > 20 && !s.touching ? clamp((lean - LEANS[0]) / (LEANS[1] - LEANS[0]), 0, 1) * .6 : 0, ground = s.touching / 3 * clamp(1.15 - (p.air / 60) ** 2 * .8, .2, 1);
    for (const [k, v] of [['legs', p.gear], ['flaps', p.flaps]]) { const w = this[k] ?? v; if (k === 'legs' && w !== v && (v <= .001 || v >= .999)) h.hit(.5, Hear.CLUNK); this[k] = v; } // the wheels go home, or lock
    h.tell({ power: p.power, air: p.air, along: Math.hypot(p.speed[0], p.speed[2]), legs: p.gear, flaps: p.flaps, torn, ground, scrape: 0, outside: outer, off, stopped: false }); this.play();
  },
  tone(f, long, loud) { const c = cabin.context; if (!c || !this.on || c.state !== 'running') return; const o = c.createOscillator(), v = c.createGain(), t = c.currentTime, all = noise * noise / 100; o.frequency.value = f; v.gain.setValueAtTime(loud * all, t); v.gain.exponentialRampToValueAtTime(.0005, t + long); o.connect(v); v.connect(c.destination); o.start(t); o.stop(t + long); },
  // One main wheel, and then the other: apart by as long as she takes to sink through what her bank lifts it, on wheels 2.5 m apart (supposed).
  touch(sank, bank) { const h = this.live; if (!h) return; const hard = clamp(.3 + sank * .4, .3, 2), apart = clamp(Math.abs(bank) * 2.5 / Math.max(sank, .3), .03, .5); h.hit(hard, Hear.THUMP); setTimeout(() => h.hit(hard * .85, Hear.THUMP), apart * 1000); },
  // Every blow and all the scraping that the physics engine tells of. They are kept, so that the slow showing can be heard too: the same blows, further apart.
  crash({ bang, scrape }, w, off) {
    const h = this.live; if (!h) return; w.blows ||= []; const slow = w.phase !== 'live', t = slow ? w.seenat : w.t; let slide = scrape;
    if (!slow) { if (bang > 2 && t > (w.heard ?? -1) + .05) { w.heard = t; w.blows.push({ t, hard: clamp(bang / 14, .15, 6), slide }); h.hit(clamp(bang / 14, .15, 6), w.how === 7 && t < 2 ? Hear.SPLASH : Hear.CRUMPLE); } (w.slides ||= []).push([t, scrape]); }
    else { w.told ??= 0; while (w.told < w.blows.length && w.blows[w.told].t <= t) { h.hit(w.blows[w.told].hard, w.how === 7 ? Hear.SPLASH : Hear.CRUMPLE); w.told++; } const k = (w.slides || []).filter(a => a[0] <= t).at(-1); slide = k ? k[1] * .6 : 0; }
    h.tell({ power: t < 0 ? w.power : 0, air: t < 0 ? 60 : 0, along: 0, torn: 0, ground: 0, flaps: 0, legs: 0, scrape: w.phase === 'after' ? 0 : slide, outside: true, off, stopped: t >= 0 }); if (!this.still) this.play();
  },
  ring() { cabin.play('ring', { loud: .5 }); cabin.play('ring2', { loud: .55, delay: .11 }); },
  fresh() { this.legs = this.flaps = undefined; if (this.live) this.live.fresh(); },
  quiet(q) { this.still = q; if (q) { this.gate(false); if (this.live) setTimeout(() => { if (this.still) this.live.quiet(); }, 500); } }, level() { if (cabin) cabin.loudness(this.on ? noise : 0); if (this.out && !this.still) this.gate(true); }, hush() { this.on = !this.on; this.level(); $('hush').textContent = this.on ? 'Sound' : 'Silent'; },
};

// Words for what to do next, by the hands there are to do it.
// [G] is a key and *so* is stressed, in the display and on the page alike.
const K = (key, touch) => finger ? touch : key;
// Which way the next ring is, when it is not already ahead.
function where(s) { const g = gates[s.gate], p = pose(); if (!g) return ''; const d = V.add(g, p.place, -1), flat = Math.hypot(d[0], d[2]), ahead = V.unit([-p.back[0], 0, -p.back[2]]), side = (d[0] * ahead[2] - d[2] * ahead[0]) / flat, on = (d[0] * ahead[0] + d[2] * ahead[2]) / flat, turn = Math.atan2(side, on), up = d[1] / Math.max(flat, 300), l = []; if (Math.abs(turn) > .16) l.push(turn > 0 ? 'turn left' : 'turn right'); if (up > .06) l.push('climb'); if (up < -.06) l.push('go down'); return l.length ? `: ${l.join(' and ')}` : ': straight ahead'; }
const ADVICE = { 1: () => K('Hold [R] for *full power*', 'Slide *Power* right up'), 2: () => 'Let her run. Keep to the middle of the runway', 3: () => K('*Lift off*: hold [Down] or [S]', '*Lift off*: pull the stick back'), 4: () => 'Let the nose drop, and add power', 5: () => K('*Wheels up*: press [G]', '*Wheels up*: tap Wheels'), 6: () => K('*Flaps up*: press [V]', '*Flaps up*: tap Flaps'), 7: s => `Ring ${s.gate + 1} of ${s.of}${where(s)}`, 8: () => K('*Wheels down*: press [G]', '*Wheels down*: tap Wheels'), 9: () => K('*Flaps down*: press [V]', '*Flaps down*: tap Flaps'), 10: () => K('*Slow down*: hold [F]', '*Slow down*: slide Power down'), 11: () => 'Line up with the runway and come down gently. Power off over the end of it', 13: () => K('*Too high*: less power, and hold [Up] or [W]', '*Too high*: less power, and push the stick'), 14: () => '*Too low*: hold her level until the runway comes to you', 12: () => K('Down! Hold [B] for the *brakes*', 'Down! Tap *Brake*') };
const WHY = { 1: 'She came down too hard.', 2: 'She touched the ground with something other than her wheels.', 3: 'She flew into a hill.', 4: 'She came down with her wheels up.', 5: 'She flew into a tree.', 6: 'She flew into a building.', 7: 'She came down in the bay.' };
function finish(s, p) {
  if (mode !== SHOWN) best = Math.max(best, s.points);
  const good = s.stage === DOWN, home = s.gate >= s.of && s.points > 0; $('verdict').textContent = good ? (s.points > 900 ? 'Superb' : home ? 'Safely down' : 'Down, too soon') : 'Lost her'; $('why').textContent = good ? (home ? `${s.points} of 999.` : 'The flight counts when every ring has been flown and she is back on the runway.') : (WHY[s.ended] || '') + (!wreck ? '' : wreck.out ? ' The crew got out in time.' : ' The crew climbed out unhurt.');
  const rows = [['Rings through the middle', `${s.clean} of ${s.of}`], ['Rings passed close by', s.close]]; if (good && s.of > s.clean + s.close) rows.push(['Rings missed', s.of - s.clean - s.close]); if (good && home) rows.push(['Sinking at touchdown', `${p.sank.toFixed(1)} m/s`], ['From the middle line', `${(s.aside / 10).toFixed(1)} m`], ['For the landing', s.landing]); rows.push(['Time', `${Math.floor(s.seconds / 60)}:${String(s.seconds % 60).padStart(2, '0')}`], ['Points', s.points]);
  $('sums').replaceChildren(...rows.map(r => { const t = document.createElement('tr'); for (const c of r) { const d = document.createElement('td'); d.textContent = c; t.append(d); } return t; })); $('end').hidden = false; $('again').focus(); for (const i of ['said', 'corner', 'touch', 'tally']) $(i).hidden = true;
}
function show(m) { waiting = null; $('go').hidden = false; sound.start(); begin(m); $('start').hidden = $('end').hidden = true; for (const i of ['said', 'corner', 'tally']) $(i).hidden = false; $('touch').hidden = !finger || m === SHOWN; outside = false; if (document.activeElement) document.activeElement.blur(); }
$('go').addEventListener('click', e => { const m = e.target.dataset.mode; if (m !== undefined) show(+m); }); $('again').onclick = () => show(mode); $('menu').onclick = () => { $('end').hidden = true; $('start').hidden = false; begin(SHOWN); playing = false; sound.quiet(true); panel(); }; if (finger) $('keys').hidden = true;

// The rings have marks of their own in the display, and an arrow; words say the way only until that is learnt.
let words = '', shown = ''; function tell(s) {
  let t = paused ? K('*Paused.* Press [P] to go on', '*Paused.* Tap the arrow, top right, to go on') : (ADVICE[s.advice] || (() => ''))(s); if (mode === SHOWN && !paused) t = `Watching. ${s.gate < s.of ? `Ring ${s.gate + 1} of ${s.of}` : 'Coming in to land'}`;
  shown = !paused && s.advice === 7 && mode !== SHOWN ? s.gate < 3 && !/ahead/.test(t) ? t.replace(/^.*: (.)/, (_, c) => c.toUpperCase()) : '' : mode === SHOWN && !paused ? s.seconds < 6 ? 'Sit back: she flies herself' : s.gate < s.of ? '' : 'Coming in to land' : t;
  if (t !== words) { words = t; if (typeof Hud === 'undefined') $('said').textContent = t.replace(/[[\]*]/g, ''); else Hud.rich(t, $('said')); $('said').style.visibility = t ? '' : 'hidden'; } $('points').textContent = s.points; $('gates').textContent = `${s.clean + s.close} of ${s.of} rings`; $('power').firstElementChild.style.height = `${hands.throttle / 1000 * 138}px`;
}
function step(dt) {
  if (!playing || paused) return; if (wreck) { crashed(dt); return; } if (mode !== SHOWN) grip(dt); debt = Math.min(debt + dt * STEPS, 14); const n = Math.floor(debt); debt -= n; const h = hands; if (n && --near <= 0) { near = 15; Near.tell(rules, painter.country, pose()); } if (n) rules.g_tick(n, ...[h.pull, h.roll, h.push, h.throttle, h.flaps, h.brake, h.wheels].map(Math.round));
  const s = state(), p = pose(); if (s.gate > was.gate) { sound.ring(); } if (s.touching && !was.touching && s.stage > READY) sound.touch(p.sank, p.left[1]); if (s.stage === LOST && was.stage < DOWN && Crash.up) { wreck = new Crash(p, s.ended, painter.country); wreck.phase = 'live'; wreck.how = s.ended; wreck.power = p.power; for (const i of ['touch', 'corner', 'tally']) $(i).hidden = true; document.body.classList.remove('drawn'); look.x = look.y = 0; crashed(0); } else if (s.stage >= DOWN && was.stage < DOWN) { if (s.stage === LOST) sound.touch(4, .1); const st = s; setTimeout(() => { if (playing) { playing = false; sound.quiet(true); finish(st, pose()); } }, 1400); } was = { ...was, gate: s.gate, stage: s.stage, touching: s.touching };
}
// She has struck something: watched as it happens, then once more slowly, then what is left with the card over it. A tap or a key goes on to the next.
const LIVE = 8.5, AGAIN = [-.55, 1.9], SLOW = .3; let tapped = null;
addEventListener('keydown', e => { if (wreck && playing && !e.repeat && (e.code === 'Space' || e.code === 'Enter')) { e.preventDefault(); onward(); } });
$('view').addEventListener('pointerdown', e => { tapped = { x: e.clientX, y: e.clientY, t: e.timeStamp }; }); $('view').addEventListener('pointerup', e => { if (wreck && playing && tapped && e.timeStamp - tapped.t < 350 && Math.hypot(e.clientX - tapped.x, e.clientY - tapped.y) < 9) onward(); });
function onward() {
  if (wreck.phase === 'live') { wreck.phase = 'again'; wreck.seenat = AGAIN[0]; wreck.look(AGAIN[0]); wreck.look(0); wreck.post = null; } else if (wreck.phase === 'again') { wreck.phase = 'after'; wreck.calm = null; wreck.look(wreck.t); playing = false; sound.quiet(true); finish(state(), pose()); }
}
function crashed(dt) {
  const w = wreck; if (w.phase === 'live') { const h = w.run(dt); w.look(w.t); sound.crash(h, w, w.far || 17); if (w.t > 2.2 && (w.quiet || w.t > LIVE)) onward(); }
  else { w.run(dt); if (w.phase === 'again') { w.seenat += dt * SLOW; if (w.seenat > AGAIN[1]) onward(); else { w.look(w.seenat); sound.crash({ bang: 0, scrape: 0 }, w, w.far || 17); } } else w.look(w.t); }
}
function wreckage(dt) {
  const w = wreck, s = state(), p = pose(), wide = canvas.clientWidth / Math.max(canvas.clientHeight, 1); if (w.phase === 'after') { w.run(dt); w.look(w.t); } const from = w.seen(dt, look.x, zoom.out); w.far = Math.hypot(...V.add(from.eye, w.where(0), -1)); let field = w.phase === 'again' ? .66 : .74; if (wide < 1.35) field = 2 * Math.atan(Math.tan(field / 2) * Math.min(1.35 / wide, 1.7));
  painter.frame({ ...p, place: w.where(0), wreck: w, seconds: clock, outside: true, ...from, field, gates, gate: 99, hoop: s.hoop }, dt); const words = w.phase === 'again' ? 'Again, slowly' : ''; Display.tell({ ...s, stage: LOST }, { ...p, air: 0 }, { ...from, field }, true, words, dt); const said = $('said'); if (playing && said.textContent !== words) said.textContent = words; said.style.visibility = words ? '' : 'hidden';
}
function paint(dt) {
  if (wreck) { wreckage(dt); return; }
  if (front && covered++ % 30) return; // the panel covers it; now and then is enough to go on fetching the land
  const s = state(), p = pose(), v = V; let eye, way, over_ = p.up, field; const wide = canvas.clientWidth / Math.max(canvas.clientHeight, 1);
  const outer = outside || !playing && !$('start').hidden; field = outer ? .80 : 2 * Math.atan(Math.tan(.56) / zoom.seat); if (wide < 1.35) field = 2 * Math.atan(Math.tan(field / 2) * Math.min(1.35 / wide, 1.7)); if (look.x && !drag && !outer && playing && Math.abs(look.x) < .12) look.x *= .9;
  if (!outer) { const e = painter.eye, k = clamp(p.felt - 1, -2, 6); const shake = (s.stalled ? .010 : 0) + (s.touching && p.air > 4 ? Math.min(p.air, 60) * 3e-5 : 0) + Math.max(k - 3, 0) * .0012; eye = v.add(v.add(v.add(p.place, p.back, (e[0] - PIVOT[0]) / 1000), p.up, (e[1] - PIVOT[1]) / 1000 - k * .006 + Math.sin(clock * 71) * shake), p.left, Math.sin(clock * 53) * shake * .6); const a = look.x, b = look.y - .19, f = v.add([0, 0, 0], p.back, -Math.cos(a) * Math.cos(b)); way = v.unit(v.add(v.add(f, p.left, Math.sin(a) * Math.cos(b)), p.up, Math.sin(b))); }
  else if (!playing) { const a = clock * .06 + .5; eye = v.add(p.place, [Math.cos(a) * 13, 1.6 + Math.sin(clock * .11) * .8, Math.sin(a) * 13]); way = v.unit(v.add(v.add(p.place, eye, -1), v.cross([0, 1, 0], v.unit(v.add(p.place, eye, -1))), 3.4)); over_ = [0, 1, 0]; }
  else { const f = v.add([0, 0, 0], p.back, -1); chase.way = chase.way ? v.unit(v.add(chase.way, f, 1 - Math.exp(-dt * 3.2))) : f; const a = look.x, c = Math.cos(a), n = Math.sin(a), w = v.unit([chase.way[0] * c + chase.way[2] * n, chase.way[1] * .85 + look.y, chase.way[2] * c - chase.way[0] * n]); eye = v.add(v.add(p.place, w, -15.5 * zoom.out), [0, 1, 0], 3.1 * zoom.out); eye[1] = Math.max(eye[1], painter.country.height(eye[0], eye[2]) + 1.2); way = v.unit(v.add(v.add(p.place, w, 26), eye, -1)); over_ = v.unit(v.add([0, 1, 0], p.up, .25)); }
  painter.frame({ ...p, stick: [s.pull / 1000, s.roll / 1000], push: s.push / 1000, throttle: s.throttle / 1000, lever_flaps: s.flaps / 1000, wheels: s.wheels, seconds: clock, outside: outer, eye, way, over: over_, field, gates, gate: playing ? s.gate : 99, hoop: s.hoop, map: 24000, glass: i => { const at = rules.g_glass(i, 24000), n = ints(at, 1)[0]; return ints(at, n + 1); } }, dt); if (playing) { if (!paused) sound.run(p, s, outer, Math.hypot(...v.add(eye, p.place, -1))); tell(s); } Display.tell(s, p, { eye, way, over: over_, field }, outer, shown, dt);
}
// A slow machine gets a coarser picture rather than a slower flight.
let slow = 0; function pace(ms) { slow += (ms - slow) * .04; if (slow > 27 && painter.scale > .55) { painter.scale *= .85; slow = 18; } }
function turn(t) { const dt = clamp((t - last) / 1000, 0, .1); if (last && !document.hidden) pace(Math.min(t - last, 100)); last = t; clock += dt; try { step(dt); paint(dt); } catch (e) { trouble(e); return; } if (!window.HELD) requestAnimationFrame(turn); }
function trouble(e) { console.error(e); Display.gone(); const s = $('said'); s.hidden = false; s.style.visibility = ''; $('start').hidden = true; s.textContent = /WebGL/.test(e.message) ? 'This browser cannot draw it: it needs WebGL 2.' : `Something went wrong: ${e.message}. Load the page again.`; }
open().catch(trouble);
