// Runs a game written in Capstan in a page: its clock, its hands and its lists, drawn by the shared renderer. It is used as
// research/keel-live/live.js is, and takes its place: Live.start({canvas, wasm, scene, baked, hands, ...}), where scene is scene.wasm.
const Live = (() => {
'use strict';
const FINE = 1 / 16000, WAY = 1 / 16777216, TICK = 1000 / 60;
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

async function start(set) {
  const canvas = set.canvas, E = (await WebAssembly.instantiate(set.wasm, {})).instance.exports; if (E._initialize) E._initialize();
  const list = p => { const n = new Int32Array(E.memory.buffer, p, 1)[0]; return new Int32Array(E.memory.buffer, p + 4, n); }, text = (p, n) => new TextDecoder().decode(new Uint8Array(E.memory.buffer, p, n)), read = () => Int32Array.from(list(E.frame()));
  const scene = await Scene.open({ canvas, wasm: set.scene, light: set.light ?? set.plain, small: set.small, near: set.near || .15, far: set.far || 7000 }), sky = Object.assign({}, scene.FAIR, set.sky || {}); scene.weather(sky);
  if (set.grass !== undefined) scene.grass(set.grass, set.floors); if (set.land) scene.country(set.land.sides || [1024, 2048], set.land.half, set.land.shows || [.5, .95]); (set.baked || []).forEach(scene.packed);
  const ground = async (k, from) => { const im = new Image(); im.src = from; await im.decode(); scene.photo(k, im); };

  let was = null, now = null, time = 0, indoors = 0, eyed = 0, scale = 1, fuller = 1;
  // Where each eye's picture goes: lib/scene.cap has the same rule.
  const panes = n => { const w = canvas.width, h = canvas.height; if (n < 2) return [[0, 0, w, h]]; return w * 10 > h * 19 ? [[0, 0, (w >> 1) - 1, h], [(w >> 1) + 1, 0, (w >> 1) - 1, h]] : [[0, (h >> 1) + 1, w, (h >> 1) - 1], [0, 0, w, (h >> 1) - 1]]; };
  function draw(k) {
    const dpr = Math.min(window.devicePixelRatio || 1, set.dots || 1.5) * scale, w = Math.max(16, Math.round(canvas.clientWidth * dpr)), h = Math.max(16, Math.round(canvas.clientHeight * dpr)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    // Eyes open to the dark of a room, over a second or so.
    let dim = 0; if (set.dry) for (let i = 0; i < now[0]; i++) if (set.dry(i)) dim += 1 / now[0]; const gone = time - eyed; indoors = gone < 0 || gone > 3 ? dim : indoors + (dim - indoors) * (1 - Math.exp(-gone * 1.8)); eyed = time; scene.inside(indoors); scene.flash(sky.flash || 0);
    scene.draw(was, now, k, time);
  }

  // ---- hands: keys, fingers, a mouse and pads, all brought to thousandths on the game's own numbered channels ----
  const hands = Object.assign({ keys: [{}, {}], pad: { axes: [], buttons: [] }, channels: 8 }, set.hands || {}), held = new Set(), touch = new Map(), slid = new Map(); let players = 1, playing = false, paused = false, tape = null;
  addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; if (playing && !paused && hands.keys.some(k => e.code in k)) { e.preventDefault(); held.add(e.code); } }); addEventListener('keyup', e => held.delete(e.code)); addEventListener('blur', () => held.clear());
  function asked() {
    const pads = [...(navigator.getGamepads ? navigator.getGamepads() : [])].filter(p => p && p.connected), out = [];
    for (let p = 0; p < players; p++) { const v = new Float64Array(hands.channels); const add = (w, a) => { if (Math.abs(a) > Math.abs(v[w])) v[w] = a; };
      const sum = new Float64Array(hands.channels); hands.keys.forEach((map, i) => { if (players > 1 ? i !== p : false) return; const got = new Set(); for (const code of held) if (code in map) for (const [w, a] of Array.isArray(map[code][0]) ? map[code] : [map[code]]) { const id = w + '/' + a; if (got.has(id)) continue; got.add(id); sum[w] += a; } }); sum.forEach((a, w) => { if (a) add(w, Math.max(-1000, Math.min(1000, a))); });
      const g = pads[p]; if (g) { for (const [i, w, a] of hands.pad.axes) { const x = g.axes[i] || 0; if (Math.abs(x) > .12) add(w, Math.sign(x) * (Math.abs(x) - .12) / .88 * a); } for (const [i, w, a, seat] of hands.pad.buttons) { if (seat && api.driving && !api.driving(p)) continue; const x = g.buttons[i] ? g.buttons[i].value : 0; if (x > .05) add(w, x * a); } }
      if (p === 0) { for (const [w, a] of touch) add(w, a); for (const [w, m] of slid) { const a = Math.max(-1000, Math.min(1000, Math.trunc(m))); if (a) { add(w, a); slid.set(w, m - a); } } } out.push([...v].map(a => Math.round(a) || 0)); }
    return out;
  }
  const sent = []; function tick(given) { const all = given || asked(); all.forEach((v, p) => v.forEach((a, w) => { const i = p * hands.channels + w; if (sent[i] !== a) { sent[i] = a; E.press(p, w, a); if (tape) tape.push(ticks, p, w, a); } })); E.step(); ticks++; was = now; now = read(); if (set.told) set.told(api); }

  let ticks = 0, last = 0, owed = 0, slow = 0, quick = 0, asked_ = 0; function loop(t) {
    asked_ = requestAnimationFrame(loop); if (!playing) return; const gone = Math.min(t - last, 100); last = t; if (paused || document.hidden) return;
    owed += gone; let n = 0; while (owed >= TICK && n < 5) { tick(); owed -= TICK; n++; } if (n === 5) owed = 0; time += gone / 1000; try { draw(Math.min(owed / TICK, 1)); } catch (e) { stop(e); }
    // Fewer dots and shorter grass when the machine cannot keep up; back again, slowly, when it can.
    if (set.steady) return; if (gone > 27) { slow++; quick = 0; } else if (gone < 19) { quick++; if (slow) slow -= .2; } if (slow > 30) { slow = 0; if (scale > .55) scale *= .85; else scene.ease(fuller = Math.max(.35, fuller * .8)); } if (quick > 900) { quick = 0; if (fuller < 1) scene.ease(fuller = Math.min(1, fuller / .9)); else if (scale < 1) scale = Math.min(1, scale / .9); }
  }
  function stop(e) { cancelAnimationFrame(asked_); playing = false; if (set.failed) set.failed(e, E.stopped() || scene.stopped()); else throw e; }
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); stop(Error('The graphics card was lost. Load the page again.')); });
  let landed = 0; function open(n, seed = 7) {
    players = n; E.open(seed, n); slid.clear(); sent.length = 0; ticks = 0; owed = 0; was = now = read(); if (landed === seed) return;
    if (landed) scene.cleared(); landed = seed; const count = E.models(); for (let k = 0; k < count; k++) scene.model(k, E.reach(k), list(E.model(k))); scene.standing(list(E.scatter())); scene.settled();
  }
  const api = {
    E, canvas, get players() { return players; }, get ticks() { return ticks; }, get drawn() { return scene.triangles; }, get memory() { return scene.memory; }, screen: scene.screen, get scale() { return scale; }, touch, sky, slide(w, a) { slid.set(w, (slid.get(w) || 0) + a); }, weather(s) { Object.assign(sky, scene.FAIR, s); scene.weather(sky); }, held,
    play(n, seed) { open(n, seed); playing = true; paused = false; last = performance.now(); if (!asked_) asked_ = requestAnimationFrame(loop); }, pause(on) { paused = on; held.clear(); touch.clear(); last = performance.now(); }, get paused() { return paused; },
    // For checking: open, go so many ticks with the clock stopped, and draw once.
    open, tick, ground, bake: rows => rows.forEach(scene.packed), draw(k) { time = ticks / 60; draw(k === undefined ? 1 : k); }, record() { tape = []; return tape; }, // How one of them sees now, for marks a page lays over the picture.
    view(p) { if (!now || p >= now[0]) return null; const v = now.subarray(1 + p * 13, 14 + p * 13); const three = o => unit([v[o] * WAY, v[o + 1] * WAY, v[o + 2] * WAY]), [, , W, H] = panes(now[0])[p], asp = W / H, wide = v[12] / 1000; return { eye: [v[0] * FINE, v[1] * FINE, v[2] * FINE], right: three(3), up: three(6), fwd: three(9), fy: asp > 1.2 ? wide : wide * Math.max(asp, .62) / 1.2 * 1.25, dot }; },
    frame: () => Int32Array.from(list(E.frame())),
    get: (p, w) => E.get(p, w), say: (p, w) => { const a = E.say(p, w); return text(a, E.said_()); },
  };
  return api;
}
return { start };
})();
