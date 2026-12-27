// Says where everything in First Solo is, sixty times a second, and hands it to the shared renderer: draw.wasm (lib/drawn.cap over research/keel-draw) writes
// the orders and screen.js gives them to the card. In place of light.js, land.js and draw.js, for a page whose play.js and crash.js are otherwise as they were.
// It knows shapes and places, and no look of anything and no rule of the game. World: metres, x south, y up, z west. The aeroplane is given by where it is and three directions: back, up, left.
'use strict';
const COMMON = '', HIGH = '', TILE = 2048, PIVOT = [4350, 1450, 0];
// crash.js names these in what drawn_crash.js puts something else in place of.
const HOUSE_F = '', UNIT = {};
const INSIDE_ = 0, OUTSIDE_ = 1, AFAR = 2, WRECK = 3, GLASS = 4, WRECK_GLASS = 5, RING = 6, DISC = 7, MAP = 8, PANE = 9, HEAD_UP = 10;
const sixteenths = v => Math.round(v * 16000), turned_ = v => Math.round(v * 16777216), thousandths = v => Math.round(v * 1000), told_ = v => v.map(thousandths);

// 4 by 4 matrices, by columns.
const M = {
  mul(a, b) { const o = new Float64Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; },
  basis(x, y, z, o) { return new Float64Array([x[0], x[1], x[2], 0, y[0], y[1], y[2], 0, z[0], z[1], z[2], 0, o[0], o[1], o[2], 1]); },
  move(x, y, z) { return new Float64Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]); },
  // A turn about an axis through a pin.
  turn(a, axis, pin) { const c = Math.cos(a), s = Math.sin(a), k = 1 - c, [x, y, z] = axis; const m = new Float64Array([c + x * x * k, y * x * k + z * s, z * x * k - y * s, 0, x * y * k - z * s, c + y * y * k, z * y * k + x * s, 0, x * z * k + y * s, y * z * k - x * s, c + z * z * k, 0, 0, 0, 0, 1]); return M.mul(M.move(...pin), M.mul(m, M.move(-pin[0], -pin[1], -pin[2]))); },
  // As lib/drawn.cap takes it: three ways, then where it is.
  told(m) { return [0, 1, 2, 4, 5, 6, 8, 9, 10].map(i => turned_(m[i])).concat([12, 13, 14].map(i => sixteenths(m[i]))); },
};
const V = { add: (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit(a) { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; } };

async function unpack(bytes) {
  const all = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const end = all.indexOf(10), index = JSON.parse(new TextDecoder().decode(all.subarray(0, end))), base = end + 1; return { index, base, buffer: all.buffer };
}
class Painter {
  static async warm() { const w = await WebAssembly.compile(await got('draw.wasm')); this.made = (await WebAssembly.instantiate(w, {})).exports; if (this.made._initialize) this.made._initialize(); }
  constructor(canvas, pack, land, pictures, got, small) {
    this.canvas = canvas; this.pack = pack; this.shapes = {}; this.scale = 1; this.small = small; this.door = Painter.made; this.screen = Screen.open(canvas); this.gl = this.screen.gl; this.blocks = 0; this.size_ = [0, 0];
    this.country = new Country(this, land, pictures, got, small);
    for (const [n, e] of Object.entries(pack.index)) if (e[0] === 'shape') this.shapes[n] = this.shape(e);
    this.pylon = this.mast(); this.ring = this.hoop(); this.whole = this.square();
    this.panes = []; const p = this.list('panes'); for (let i = 0; i < p.length; i += 12) this.panes.push({ at: [p[i], p[i + 1], p[i + 2]], right: [p[i + 3] / 65536, p[i + 4] / 65536, p[i + 5] / 65536], up: [p[i + 6] / 65536, p[i + 7] / 65536, p[i + 8] / 65536] }); this.eye = Array.from(this.list('eye'));
    this.limbs = {}; for (const n of ['pilot', 'mate']) if (pack.index[n + '_line']) this.limbs[n] = Array.from(this.list(n + '_line')); this.pins = {}; for (const n of ['stick', 'lever', 'wheel_lever', 'flap_lever', 'left_pedal', 'right_pedal', 'left_leg', 'right_leg', 'nose_leg', 'whirl0']) this.pins[n] = Array.from(this.list(n + '_pin')).slice(0, 3);
  }
  give(i, l) { const D = this.door; if (l.length > D.most()) throw new Error('A list is too long to draw.'); new Int32Array(D.memory.buffer, D.in_(i), l.length).set(l); return l.length; }
  send() { const D = this.door, p = D.told(), b = D.memory.buffer; this.screen.do_(new Int32Array(b, p + 4, new Int32Array(b, p, 1)[0])); }
  list(n) { const [, many, size, at] = this.pack.index[n]; const T = size === 2 ? Int16Array : Int32Array; const o = this.pack.base + at; return new T(this.pack.buffer.slice(o, o + many * size)); }
  // A shape's corners, 20 bytes each: where, in 1/16000 m; which way it faces, two numbers of two bytes each; colour and stuff.
  laid(corners, at, look, hue, order) {
    const d = new ArrayBuffer(corners * 20 + order.length * 4), whole = new Int32Array(d), byte = new Int8Array(d), bare = new Uint8Array(d);
    for (let i = 0; i < corners; i++) { for (let k = 0; k < 3; k++) whole[i * 5 + k] = at(i, k); for (let k = 0; k < 2; k++) { const v = look(i, k) * 127, high = Math.round(v); byte[i * 20 + 12 + k * 2] = high; byte[i * 20 + 13 + k * 2] = Math.round((v - high) * 127); } for (let k = 0; k < 4; k++) bare[i * 20 + 16 + k] = hue(i, k); }
    whole.set(order, corners * 5); const s = { corners, n: order.length, order, at, block: ++this.blocks, data: bare }; this.load(s); return s;
  }
  load(s) { this.screen.block(s.block, 4, s.data); s.number = this.door.shape(s.block, s.corners, s.n); this.send(); this.screen.block(s.block, 4, new Uint8Array(0)); }
  shape([, corners, n, size, wide, at, look, paint, index]) {
    const b = this.pack.base, d = this.pack.buffer, p = size === 4 ? new Float32Array(d.slice(b + at, b + at + corners * 12)) : new Int16Array(d.slice(b + at, b + at + corners * 6)), by = size === 4 ? 16000 : 16, w = new Int16Array(d.slice(b + look, b + look + corners * 4)), h = new Uint8Array(d, b + paint, corners * 4), T = wide === 4 ? Uint32Array : Uint16Array;
    return this.laid(corners, (i, k) => Math.round(p[i * 3 + k] * by), (i, k) => Math.max(w[i * 2 + k] / 32767, -1), (i, k) => h[i * 4 + k], Uint32Array.from(new T(d.slice(b + index, b + index + n * wide))));
  }
  // Puts a shape's triangles in the order of the parts they belong to, so that each part can be drawn by itself. of(x, y, z) says which, from a place in mm; s.runs is then [part, first, how many].
  sorted(s, of) {
    const o = s.order, n = s.n / 3, part = new Uint8Array(n), many = []; for (let t = 0; t < n; t++) { const m = k => Math.round((s.at(o[t * 3], k) + s.at(o[t * 3 + 1], k) + s.at(o[t * 3 + 2], k)) / 48); part[t] = of(m(0), m(1), m(2)); many[part[t]] = (many[part[t]] || 0) + 1; }
    s.runs = []; const next = []; let k = 0; many.forEach((c, i) => { s.runs.push([i, k * 3, c * 3]); next[i] = k; k += c; }); const l = new Uint32Array(s.n); for (let t = 0; t < n; t++) { const q = next[part[t]]++ * 3; l[q] = o[t * 3]; l[q + 1] = o[t * 3 + 1]; l[q + 2] = o[t * 3 + 2]; }
    s.order = l; new Int32Array(s.data.buffer).set(l, s.corners * 5); this.load(s);
  }
  // A shape made here: corners as x y z, look (x y z), colour and stuff.
  made(rows, order) {
    const look = rows.map(r => { const [x, y, z] = r.slice(3, 6), s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let a = x / s, b = z / s; if (y < 0) { const c = (1 - Math.abs(b)) * (a < 0 ? -1 : 1); b = (1 - Math.abs(a)) * (b < 0 ? -1 : 1); a = c; } return [a, b]; });
    return this.laid(rows.length, (i, k) => sixteenths(rows[i][k]), (i, k) => look[i][k], (i, k) => k === 3 ? rows[i][7] : rows[i][6] >> 16 - k * 8 & 255, Uint32Array.from(order));
  }
  // A lattice tower for power lines, metres: four legs drawn together, and three arms.
  mast() { const r = [], o = [], bar = (a, b, w) => { const d = V.unit(V.add(b, a, -1)), u = V.unit(V.cross(d, Math.abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), v = V.cross(d, u), k = r.length; for (const [p, q] of [[u, 1], [v, 1], [u, -1], [v, -1]]) { const n = p.map(x => x * q); r.push([...V.add(a, n, w), ...n, 0x9AA09F, 6], [...V.add(b, n, w), ...n, 0x9AA09F, 6]); } for (let i = 0; i < 4; i++) { const a = k + i * 2, b = k + (i + 1) % 4 * 2; o.push(a, a + 1, b, b, a + 1, b + 1); } };
    for (const x of [-1, 1]) for (const z of [-1, 1]) { bar([x * 3.4, -1, z * 3.4], [x * .8, 26, z * .8], .11); bar([x * .8, 26, z * .8], [0, 44, 0], .09); for (let i = 0; i < 5; i++) { const w = y => 3.4 - 2.6 * y / 26, y = i * 5.2, y2 = y + 5.2; bar([x * w(y), y, z * w(y)], [-x * w(y2), y2, z * w(y2)], .05); bar([x * w(y), y, z * w(y)], [x * w(y2), y2, -z * w(y2)], .05); } } for (const [y, l] of [[27, 7], [33, 6], [39, 5]]) { bar([0, y, -l], [0, y, l], .10); bar([0, y + 2, 0], [0, y, l], .06); bar([0, y + 2, 0], [0, y, -l], .06); } return this.made(r, o); }
  hoop() { const r = [], o = [], n = 64, m = 6; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i / n * 2 * Math.PI, b = j / m * 2 * Math.PI, w = 100 + 2.6 * Math.cos(b); r.push([2.6 * Math.sin(b), Math.cos(a) * w, Math.sin(a) * w, Math.sin(b), Math.cos(a) * Math.cos(b), Math.sin(a) * Math.cos(b), 0, 0]); const k = i * m + j, l = (i + 1) % n * m; o.push(k, l + j, i * m + (j + 1) % m, i * m + (j + 1) % m, l + j, l + (j + 1) % m); } return this.made(r, o); }
  square() { return this.made([[0, -1.25, -1.25], [0, 1.25, -1.25], [0, 1.25, 1.25], [0, -1.25, 1.25]].map(p => [...p, 1, 0, 0, 0, 0]), [0, 1, 2, 0, 2, 3]); }

  // One thing: what sort, its shape, where it is, four numbers for its sort, which run of its triangles, how what it holds has moved, and its dents.
  put(kind, s, m, sort = [0, 0, 0, 0], run = null, hold = null, dents = null) {
    const n = dents ? Math.min(dents.at.length / 4, 10) : 0, l = this.things; this.many++; l.push(kind, s ? s.number : -1, run ? run[1] : 0, run ? run[2] : 0, ...sort, ...M.told(m), hold ? 1 : 0, n);
    if (hold) l.push(...M.told(hold.by), ...hold.from.concat(hold.to).map(v => Math.round(v * 16))); for (let i = 0; i < n; i++) l.push(...told_(dents.at.slice(i * 4, i * 4 + 4)), ...told_(dents.push.slice(i * 3, i * 3 + 3)));
  }
  // Triangles as Capstan gives them, seven numbers each, onto a plane: the first says how many numbers follow.
  flat(kind, l, o, r, u, sort) { const n = l[0] / 7, first = this.flats.length / 7; for (let i = 1; i <= n * 7; i++) this.flats.push(l[i]); this.put(kind, null, M.basis(r, u, [0, 0, 0], o), sort, [0, first, n]); }

  /* One picture. s: { place, back, up, left, gear, flaps, stick:[pull, roll], push, throttle, lever_flaps, wheels, spin, seconds, outside, eye:[x y z], way:[x y z], over:[x y z], field, gates, gate, glass(which), map } */
  frame(s, dt = 0) {
    const c = this.canvas, D = this.door, w = Math.max(2, Math.round(c.clientWidth * this.scale)), h = Math.max(2, Math.round(c.clientHeight * this.scale)); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } if (this.size_[0] !== w || this.size_[1] !== h) { this.size_ = [w, h]; D.size(w, h); this.send(); }
    const eye = s.eye, C = this.country, wreck = s.wreck, from = V.add(s.place, eye, -1), her = M.mul(M.basis(s.back, s.up, s.left, from), M.move(-PIVOT[0] / 1000, -PIVOT[1] / 1000, 0)), off = v => V.add(v, eye, -1), near = Math.hypot(eye[0], eye[2]); C.attend(eye, s.way, dt); this.things = []; this.flats = []; this.many = 0;
    if (near < 14000) { const still = M.move(...off([0, 0, 0])); this.put(AFAR, this.shapes.paint, still, [1, 0, 0, 0]); this.put(AFAR, this.shapes.building0, still); if (near < 4000 && this.shapes.building1) this.put(AFAR, this.shapes.building1, still); }
    for (const [x, z] of C.pylons) if (Math.hypot(x - eye[0], z - eye[2]) < 4500) this.put(AFAR, this.pylon, M.move(...off([x, C.height(x, z), z])));
    this.rings(s, off); let sheets = [0, 0], puffs = [], fallen = [], broken = [];
    if (wreck) {
      for (const clear of [false, true]) for (const [shape, m, inside, run, dents, hurt, glass] of wreck.parts(this, eye)) if (!!glass === clear) this.put(glass ? WRECK_GLASS : inside ? INSIDE_ : hurt < 0 ? OUTSIDE_ : WRECK, shape, m, [0, Math.max(thousandths(hurt), 0), glass ? 200 : 0, 0], run, null, dents);
      sheets = wreck.sheeted(eye).concat(wreck.felled(eye)); puffs = wreck.dust(this, s); broken = wreck.broken; if (C.fallen) fallen = [...C.fallen];
    } else {
      for (const [shape, m, inside, hold] of this.parts(s, her)) this.put(inside ? INSIDE_ : OUTSIDE_, shape, m, undefined, null, hold); if (!s.outside) this.screens(s, her);
      const hub = this.pins.whirl0; this.put(DISC, this.whole, M.mul(her, M.move(hub[0] / 1000, hub[1] / 1000, 0)), [0, 0, s.outside ? 550 : 55, 0]); this.put(GLASS, s.outside ? this.shapes.lid : this.shapes.clear, her, [0, 0, s.outside ? 200 : 12, 0]); if (!s.outside) this.head_up(s);
    }
    const l = [...eye.map(sixteenths), ...V.unit(s.way).map(turned_), ...V.unit(s.over).map(turned_), Math.round(Math.tan(s.field / 2) * 1e6), (s.outside ? 1 : 0) | (wreck ? 2 : 0), thousandths(s.seconds), Math.round((eye[1] - C.height(eye[0], eye[2])) * 100), ...s.place.map(sixteenths), broken[0] ?? -1, broken[1] ?? -1, ...V.unit(s.back).map(turned_), ...V.unit(s.up).map(turned_), fallen.length, ...fallen, this.many].concat(this.things, [this.flats.length / 7], this.flats, [puffs.length / 10], puffs, sheets);
    D.picture(w, h, this.give(0, l)); this.send(); if (D.stopped()) throw new Error('the picture stopped itself at ' + D.stopped());
  }
  // The gates: the next one bright, the one after it faint; and little rings that lead to it.
  rings(s, off) {
    for (let i = Math.min(s.gate + 1, s.gates.length - 1); i >= s.gate && i >= 0; i--) { const q = s.gates[i], p = i ? s.gates[i - 1] : [1500, 0, 0], d = V.unit([q[0] - p[0], 0, q[2] - p[2]]), a = s.gates[i + 1] ? V.unit(V.add(d, V.unit([s.gates[i + 1][0] - q[0], 0, s.gates[i + 1][2] - q[2]]))) : d; this.hooped(a, off(q), s.hoop / 100, i === s.gate ? [950, 1000, 300, 30] : [300, 1000, 600, 250]); }
    if (s.gate < s.gates.length) for (const [q, d] of this.trail(s.gates, s.gate)) { const r = off(q), far = Math.hypot(...r); if (far < 40 || far > 3200 || V.dot(d, V.add(q, s.place, -1)) < 0) continue; this.hooped(d, r, .05 + far * 2e-5, [750, 250, 850, 1000]); }
  }
  hooped(a, at, k, hue) { this.put(RING, this.ring, M.basis(a.map(v => v * k), [0, k, 0], V.cross(a, [0, k, 0]), at), hue); }
  // Figures on the glass, far off so that they lie on what they speak of. Twice over: first in dark, a little to one side, so that the green can be read against a bright sky.
  head_up(s) {
    const k = 1e-4 * 40, o = V.add(V.add(V.add([0, 0, 0], s.back, -40), s.left, 1900 * k), s.up, -1700 * k), lines = s.glass(6);
    for (const [aside, down, glow, alpha] of [[9, 9, 0, .5], [-5, 0, 1.6, 1], [5, 0, 1.6, 1]]) this.flat(HEAD_UP, lines, V.add(V.add(o, s.left, -aside * k), s.up, -down * k), s.left.map(v => -v * k), s.up.map(v => v * k), [0, thousandths(glow), thousandths(alpha), 0]);
  }
  // Little rings to follow from one gate to the next, on a smooth curve through them all, every 160 m or so.
  trail(gates, i) {
    if (this.trail_ && this.trail_.i === i && this.trail_.of === gates) return this.trail_.l; const g = [[900, 6, 0], [-900, 60, 0], ...gates, [1300, 10, 0]], k = i + 2, [a, b, c, d] = [g[k - 2], g[k - 1], g[k], g[k + 1]], l = [], n = Math.round(Math.hypot(...V.add(c, b, -1)) / 160);
    const at = t => [0, 1, 2].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t)); for (let q = 1; q < n; q++) { const p = at(q / n), e = at(q / n + .01); p[1] = Math.max(p[1], this.country.height(p[0], p[2]) + 60); l.push([p, V.unit(V.add(e, p, -1))]); } this.trail_ = { i, of: gates, l }; return l;
  }
  // Everything solid of the aeroplane, each with where it has moved to, whether it is inside, and for a limb how what it holds has moved: { by: a matrix, from, to }, mm.
  parts(s, her) {
    const S = this.shapes, P = this.pins, l = [], at = n => P[n].map(v => v / 1000), put = (n, m, inside, hold) => { if (S[n]) l.push([S[n], m ? M.mul(her, m) : her, inside, hold]); };
    put('skin'); put('fine'); put('cockpit', null, true); put('rear', null, true); const [pull, roll] = s.stick;
    const stick = p => M.mul(M.turn(-pull * .20, [0, 0, 1], p), M.turn(roll * .20, [1, 0, 0], p)); put('stick', stick(at('stick')), true); if (S.rear_stick) put('rear_stick', stick(V.add(at('stick'), [1.42, .09, 0])), true);
    put('lever', M.turn(.42 - s.throttle * .95, [0, 0, -1], at('lever')), true); put('flap_lever', M.turn(.30 - s.lever_flaps * .6, [0, 0, 1], at('flap_lever')), true); put('wheel_lever', M.turn(s.wheels ? -.42 : .42, [0, 0, 1], at('wheel_lever')), true);
    put('left_pedal', M.move(s.push * .06, 0, 0), true); put('right_pedal', M.move(-s.push * .06, 0, 0), true);
    if (s.gear > .02) { const up = 1 - s.gear; put('left_leg', M.turn(up * 1.5, [1, 0, 0], at('left_leg'))); put('right_leg', M.turn(-up * 1.5, [1, 0, 0], at('right_leg'))); put('nose_leg', M.turn(up * 1.5, [0, 0, 1], at('nose_leg'))); }
    // The pilot from the seat is what a pilot sees: arms, legs and lap, and not the head it is seen from.
    const both = pull || roll ? 1 : 0, lever = M.turn(.42 - s.throttle * .95, [0, 0, -1], at('lever')), feet = [M.move(s.push * .06, 0, 0), M.move(-s.push * .06, 0, 0)]; for (const [who, x, y] of [['pilot', 0, 0], ['mate', 1.42, .09]]) { const q = this.limbs[who], aft = n => V.add(at(n), [x, y, 0]); if (!q) continue; put(who, null, true); if (who !== 'pilot' || s.outside) put(who + '_head', null, true);
      [who === 'pilot' ? lever : null, both ? stick(aft('stick')) : null, ...(who === 'pilot' ? feet : [null, null])].forEach((by, i) => put(`${who}_${i}`, null, true, by && { by, from: q.slice(i * 6, i * 6 + 3), to: q.slice(i * 6 + 3, i * 6 + 6) })); }
    if (s.outside) put('cord'); return l;
  }
  screens(s, her) {
    const into = p => [0, 1, 2].map(r => (her[r] * p[0] + her[4 + r] * p[1] + her[8 + r] * p[2]) / 1000), from = [her[12], her[13], her[14]];
    this.panes.forEach((p, i) => { const o = V.add(into(p.at), from), r = into(p.right), u = into(p.up); if (i === 0) this.flat(MAP, [14, 0, 0, 1520, 0, 1520, 2030, 0, 0, 0, 1520, 2030, 0, 2030, 0], o, r, u, [sixteenths(s.place[0]), 1150, sixteenths(s.place[2]), (Math.floor(s.map / 1520) + 1) * 1000]); this.flat(PANE, s.glass(i), o, r, u, [i === 0 ? 4 : 3, 1150, 1000, 0]); });
  }
}

// The land: how high it is, what stands on it, and which of the close photographs of it are wanted.
class Country {
  // pack: land.bin unpacked; pictures: {far, wide, water, field, runway}; got(name): fetches a tile; small: for a phone
  constructor(painter, pack, pictures, got, small) {
    const I = pack.index, D = painter.door; this.p = painter; this.got = got; this.small = small; const read = (n, T) => { const [, many, at] = I[n], o = pack.base + at; return new T(pack.buffer.slice(o, o + many * T.BYTES_PER_ELEMENT)); };
    const [, , , x0, z0, cell, nx, nz] = I.heights, h = read('heights', Int16Array); for (let j = 0; j < nz; j++) for (let i = 1; i < nx; i++) h[j * nx + i] += h[j * nx + i - 1]; this.high = h; this.grid = [x0, z0, cell, nx]; this.nz = nz; this.box = { far: I.far, wide: I.wide, field: I.field };
    this.seats = small ? 9 : 24; this.tiles = I.tiles.map(([x, z]) => ({ x, z, name: `g_${x}_${z}.jpg`, seat: -1, asked: false })); const xs = I.tiles.map(t => t[0]), zs = I.tiles.map(t => t[1]); this.first = [Math.min(...xs), Math.min(...zs)]; this.wide = [Math.max(...xs) - this.first[0] + 1, Math.max(...zs) - this.first[1] + 1]; this.where = new Uint8Array(this.wide[0] * this.wide[1]); this.fade = new Float32Array(32); this.free = [...Array(this.seats).keys()]; this.asking = 0;
    const tall = read('tree_high', Uint8Array), xz = read('trees', Int16Array); D.open(small ? 1 : 0, painter.give(0, [x0, z0, cell, nx, nz, ...I.far, ...I.wide, ...I.field, ...this.first, ...this.wide, this.seats, TILE, 1024, tall.length].map(Math.round)));
    const p = D.wrong(), b = new Uint8Array(D.memory.buffer), why = new TextDecoder().decode(b.subarray(p, b.indexOf(0, p))); if (why) throw new Error(why); painter.send(); const photo = (k, d, sheet) => painter.screen.photo(D.picture_of(k), d, sheet); this.photo = photo;
    photo(0, Float32Array.from(h, v => v / 10)); this.names = ['uFarMap', 'uWideMap', 'uWaterMap', 'uField', 'uRunway']; [pictures.far, pictures.wide, pictures.water, pictures.field, pictures.runway].forEach((q, i) => this.brought(i, q)); D.settled(); painter.send();
    this.trees(xz, tall); this.buildings(read('buildings', Int16Array)); const py = read('pylons', Int16Array); this.pylons = []; for (let i = 0; i < py.length; i += 2) this.pylons.push([py[i] / 2, py[i + 1] / 2]); this.told = '';
  }
  brought(i, q) { this.p.door.photograph(i, q.width, q.height); this.p.send(); this.photo(4 + i, q); }
  better(name, q) { this.brought(this.names.indexOf(name), q); q.close(); }
  height(x, z) { const [x0, z0, c, n] = this.grid, u = Math.min(n - 1.001, Math.max(0, (x - x0) / c)), v = Math.min(this.nz - 1.001, Math.max(0, (z - z0) / c)), i = u | 0, j = v | 0, a = u - i, b = v - j, h = this.high, k = j * n + i; return .1 * ((h[k] * (1 - a) + h[k + 1] * a) * (1 - b) + (h[k + n] * (1 - a) + h[k + n + 1] * a) * b); }
  // What stands in rows sorted by squares of ground, `side` metres each: the middle of each square, its first and how many.
  squares(l, step, side) { const cells = []; let key = null; for (let i = 0; i < l.length / step; i++) { const a = Math.floor(l[i * step] / 2 / side), b = Math.floor(l[i * step + 1] / 2 / side), k = a + ',' + b; if (k !== key) { cells.push({ x: (a + .5) * side, z: (b + .5) * side, at: i, n: 0 }); key = k; } cells[cells.length - 1].n++; } return cells; }
  trees(xz, tall) {
    const P = this.p, n = tall.length, rows = Math.floor(n / 256) + 1, seat = new Uint8Array(rows * 1024), foot = new Float32Array(rows * 256), l = new Int32Array(n * 2); this.stand = { xz, tall }; this.woods = this.squares(xz, 2, 512);
    for (const c of this.woods) for (let i = c.at; i < c.at + c.n; i++) { const x = xz[i * 2], z = xz[i * 2 + 1], a = x - (c.x - 256) * 2, b = z - (c.z - 256) * 2, y = this.height(x / 2, z / 2); seat.set([a & 255, b & 255, a >> 8 | b >> 8 << 2, tall[i]], i * 4); foot[i] = y; l[i * 2] = x & 65535 | z << 16; l[i * 2 + 1] = Math.round(y * 100) + 10000 << 8 | tall[i]; }
    this.photo(1, seat); this.photo(2, foot); P.door.woodland(P.give(0, l), P.give(1, this.woods.flatMap(c => [c.x, c.z, c.at, c.n]))); P.send();
  }
  buildings(l) { const P = this.p, n = l.length / 8, o = new Int32Array(n * 9); this.homes = l; this.streets = this.squares(l, 8, 1024); for (let i = 0; i < n; i++) { for (let k = 0; k < 8; k++) o[i * 9 + k] = l[i * 8 + k]; o[i * 9 + 8] = Math.round(this.height(l[i * 8] / 2, l[i * 8 + 1] / 2) * 100); } P.door.town(P.give(0, o), P.give(1, this.streets.flatMap(c => [c.x, c.z, c.at, c.n]))); P.send(); }
  // Which close pictures are wanted: the nearest, a little ahead of the aeroplane counting as nearer.
  async send(t) { t.asked = true; this.asking++; try { const b = await createImageBitmap(new Blob([await this.got(t.name)], { type: 'image/jpeg' }), { colorSpaceConversion: 'none' }); t.picture = b; } catch (e) { t.gone = true; } this.asking--; t.asked = false; }
  attend(eye, way, dt) {
    const x = eye[0] + way[0] * 900, z = eye[2] + way[2] * 900; for (const t of this.tiles) t.d = Math.hypot(Math.max(Math.abs((t.x + .5) * TILE - x) - TILE / 2, 0), Math.max(Math.abs((t.z + .5) * TILE - z) - TILE / 2, 0)); const l = [...this.tiles].sort((a, b) => a.d - b.d), want = l.slice(0, this.seats), seat = t => (t.z - this.first[1]) * this.wide[0] + t.x - this.first[0]; this.ready = want.every(t => t.seat >= 0 || t.gone);
    for (let i = 0; i < this.seats; i++) this.fade[i] = Math.min(1, this.fade[i] + dt * 1.6);
    for (const t of want) { if (t.seat >= 0 || t.gone) continue; if (!t.picture) { if (!t.asked && this.asking < 4) this.send(t); continue; } if (!this.free.length) { const o = l.slice(this.seats).reverse().find(t => t.seat >= 0); if (!o) continue; this.where[seat(o)] = 0; this.free.push(o.seat); o.seat = -1; }
      t.seat = this.free.pop(); this.fade[t.seat] = 0; this.where[seat(t)] = t.seat + 1; this.photo(3, t.picture, t.seat); t.picture.close(); t.picture = null; if (!this.hurry) break; }
    const now = Array.from(this.where).flatMap(v => [v, v ? Math.round(this.fade[v - 1] * 255) : 0]), key = now.join(); if (key !== this.told) { this.told = key; this.p.door.seated(this.p.give(0, now)); this.p.send(); }
  }
}
