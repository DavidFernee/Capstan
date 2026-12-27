// The people of the line: who stands where, and who gets on and off. They are Keel's shared people, a dozen of them (people/passengers.txt), some in clothes of another dye; research/keel-people/web/figures.js draws them.
// Nobody is ever on the tracks: a place to stand is at least EDGE from the platform's edge, and those who board go in at an open door. Nobody walks through a post, a bench or somebody else.
'use strict';
// Rows of seats in a carriage: metres to the first row, how many rows, and which way they face, 1 towards the carriage's far end.
const SEATS = { lead: [[5.705, 4, 1], [8.865, 5, -1], [14.615, 5, 1], [18.565, 4, -1]], middle: [[3.645, 4, 1], [6.805, 5, -1], [12.795, 5, 1], [16.745, 3, -1]] };
const EDGE = 1.15, APART = .72, STEPS_ = 16;
// How people hold themselves, each way with another they change to now and then; how often each is seen. Waiting; on their feet in the train, where some hold on; and sitting.
const WAITS = [['stand', 'stand_other', 40], ['phone', 'phone_other', 26], ['hands', 'hands_other', 18], ['hip', 'hip_other', 16]], RIDES = [['strap', 'strap_other', 45], ['post', 'post', 15], ['phone', 'phone_other', 25], ['hands', 'hands_other', 15]];

class People {
  static async open(bytes) { return new People(await unpack(bytes)); }
  constructor(f) { this.f = f; this.i = f.index; this.at = []; this.riders = []; this.way = n => { const i = this.i.poses.indexOf(n); if (i < 0) throw Error('nobody holds themselves so: ' + n); return i; }; this.walk = this.way('walk'); }
  hold(p, l, u) { let k = 0; u *= l.reduce((a, q) => a + q[2], 0); while (u > l[k][2] && k < l.length - 1) u -= l[k++][2]; p.pose = this.way(l[k][0]); p.other = this.way(l[k][1]); return p; }
  // Where each of them stands, once and for all, from a chance that is the same every time.
  settle(world, stops) {
    this.world = world; this.stops = stops; this.at = []; this.riders = {}; let seed = 20261226; const luck = () => { seed = Math.imul(seed ^ seed >>> 15, seed | 1); seed ^= seed + Math.imul(seed ^ seed >>> 7, seed | 61); return ((seed ^ seed >>> 14) >>> 0) / 4294967296; }; this.luck = luck;
    const near = new Map(), key = (x, z) => Math.floor(x / 2) * 65536 + Math.floor(z / 2), put = (x, z, r) => { const k = key(x, z); (near.get(k) || near.set(k, []).get(k)).push([x, z, r]); }; this.free = (x, z, r, but) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const q of near.get(key(x + i * 2, z + j * 2)) || []) if (q !== but && Math.hypot(q[0] - x, q[1] - z) < q[2] + r) return false; return true; }; for (const [x, z, r] of world.blocks) put(x, z, r);
    for (const t of world.stands) {
      const long = t.s1 - t.s0, want = Math.round(long * (t.city ? .34 : t.st === 1 ? .30 : .17)); let made = 0;
      for (let tries = 0; tries < want * 9 && made < want; tries++) { const s = t.s0 + 4 + luck() * (long - 8), c = world.across(t.p, s); if (!c || c.b - c.a < 2 * EDGE + .3) continue; const w = c.b - c.a, u = luck(), o = c.a + EDGE + (w - 2 * EDGE) * (u < .36 ? u * .5 : u > .64 ? 1 - (1 - u) * .5 : u), y = t.Y(s), q = c.at(o, y); if (!this.free(q[0], q[2], APART / 2)) continue; if (Math.min(...[[.9, 0], [-.9, 0], [0, .9], [0, -.9]].map(([a, b]) => world.track_near(q[0] + a, q[2] + b))) < 1.9) continue;
        const p = this.body(luck, q, 0), left = o - c.a < c.b - o, out = Math.atan2(c.q.r[2], c.q.r[0]) + (left ? Math.PI : 0); p.turn = out + (luck() + luck() + luck() - 1.5) * 1.5; p.s = s; p.o = o; p.stand = t; put(q[0], q[2], APART / 2); made++; this.at.push(p); }
    }
    // Those the driver's own train takes up: near a door of the train as it stands, with a clear way to it.
    this.board = stops.map((stop, i) => { const mark = (stop.from + stop.to) / 2 + 71.68, doors = []; let s = mark; for (const [n, long, turned] of CONSIST) { for (const x of n === 'lead' ? [3.62, 13.32, 23.02] : [1.44, 11.38, 21.32]) { const at = s - (turned ? long - x : x), q = world.on(at); doors.push({ s: at, q, x: q.p[0] + q.r[0] * stop.side * 1.35, z: q.p[2] + q.r[2] * stop.side * 1.35, n: 0 }); } s -= long + .02; }
      for (const p of this.at) { if (p.s < stop.from - 5 || p.s > stop.to + 5) continue; const q = world.on(p.s), o = (p.p[0] - q.p[0]) * q.r[0] + (p.p[2] - q.p[2]) * q.r[2]; if (o * stop.side < 0 || o * stop.side > 7.5) continue; let best = null; for (const d of doors) { const far = Math.hypot(d.x - p.p[0], d.z - p.p[2]); if (d.n < 3 && far < 9 && (!best || far < best.far)) best = { d, far }; } if (!best) continue; const { d, far } = best, wait = [d.x + d.q.r[0] * stop.side * .55, d.z + d.q.r[2] * stop.side * .55]; let clear = true; for (let f = 0; f <= 1; f += .3 / far) if (!this.free(p.p[0] + (wait[0] - p.p[0]) * f, p.p[2] + (wait[1] - p.p[2]) * f, .26, this.own_(near, key, p))) { clear = false; break; } if (!clear) continue;
        const go = Math.max(1.2 + luck() * 1.2, (d.last || 0) + 1.5 - far / 1.3); d.last = go + far / 1.3; d.n++; p.trip = { stop: i, go, far, wait, to: [d.x - d.q.r[0] * stop.side * 1.1, d.z - d.q.r[2] * stop.side * 1.1], y: q.p[1] + 1.19 }; }
      return doors; });
    // Riders, standing by the doors of any carriage: metres along it and across it.
    for (const kind of ['lead', 'middle']) { const l = this.riders[kind] = [], X = kind === 'lead' ? [3.62, 13.32, 23.02] : [1.44, 11.38, 21.32]; for (let v = 0; v < 6; v++) { const r = []; for (const x of X) { if (kind === 'lead' && x < 5) continue; const n = 1 + (luck() * 3 | 0), seats = [[-.42, -.55], [.42, .55], [.40, -.5], [-.40, .5]]; for (let k = 0; k < n; k++) { const [a, b] = seats[(k + v) % 4]; const p = this.body(luck, [x + a, 1.19, b], 0); p.turn = luck() * 6.28; this.hold(p, RIDES, luck()); luck(); r.push(p); } }
      // And sitting, somewhat more than a third of the seats taken. The rows are where the carriage's shape has them; the last pair at an end of the short carriage is left empty.
      for (const [x0, n, face] of SEATS[kind]) for (let i = 0; i < n; i++) for (const b of [-1.20, -.75, .75, 1.20]) { if (luck() > .38) continue; const p = this.body(luck, [x0 + i * .79 - face * .10, 1.185, b], 0); p.turn = face > 0 ? 0 : Math.PI; const out = b * face < 0 ? 'sit_left' : 'sit_right'; this.hold(p, [['sit', out, 30], ['sit_phone', 'sit_phone', 30], [out, 'sit', Math.abs(b) > 1 ? 25 : 8], ['sit_hands', 'sit', 15]], luck()); p.sits = true; r.push(p); }
      l.push(r); } }
  }
  own_(near, key, p) { return (near.get(key(p.p[0], p.p[2])) || []).find(q => q[0] === p.p[0] && q[1] === p.p[2]); }
  // luck: nought is their own clothes; anything else the same clothes in another dye.
  body(luck, p, turn) { return this.hold({ p, turn, who: luck() * this.i.people.length | 0, tall: .985 + luck() * .03, luck: luck(), dye: luck() < .3 ? 0 : luck() * .99 + .005 }, WAITS, luck()); }
  // Now and then somebody changes to their other way of standing, in about a second, and turns their head.
  shifts(p, t) { const every = 9 + p.luck * 14, x = t / every + p.luck * 57, k = Math.min(1, (x - Math.floor(x)) * every / 1.3), e = k * k * (3 - 2 * k); return Math.floor(x) & 1 ? e : 1 - e; }
  looks(p, t) { const x = t / (3.1 + p.luck * 4) + p.luck * 91, i = Math.floor(x), of = n => { const v = Math.sin(n * 12.9898 + p.luck * 78.233) * 43758.5453, u = v - Math.floor(v); return u < .45 ? 0 : (u - .725) * 2.2; }, k = Math.min(1, (x - i) * 5); return of(i - 1) + (of(i) - of(i - 1)) * k * k * (3 - 2 * k); }
  begin() { for (const p of this.at) p.gone = false; }
  // Everybody in sight of the eye: aboard: whether the carriage the eye is in counts; seconds; the stop where our doors stand open and for how long, or null; the trains, whose riders go with them.
  seen(eye, t, open, trains, aboard = true) {
    const l = []; for (const p of this.at) {
      const d = Math.hypot(p.p[0] - eye[0], p.p[2] - eye[2]); if (d > 420) continue; if (p.gone) continue; let at = p.p, turn = p.turn, a = p.pose, b = p.other, k = this.shifts(p, t), look = this.looks(p, t);
      if (p.trip && open && open.stop === p.trip.stop && open.t > p.trip.go) { const g = p.trip, v = 1.3, run = (open.t - g.go) * v, w = run - g.far; if (w > 1.75) { p.gone = true; continue; } const from = w < 0 ? [p.p[0], p.p[2]] : g.wait, to = w < 0 ? g.wait : g.to, f = w < 0 ? run / g.far : w / 1.75; at = [from[0] + (to[0] - from[0]) * f, w < 0 ? p.p[1] : p.p[1] + (g.y - p.p[1]) * Math.min(1, f * 1.4), from[1] + (to[1] - from[1]) * f]; const want = Math.atan2(to[1] - from[1], to[0] - from[0]); let da = (want - p.turn) % 6.2832; if (da > Math.PI) da -= 6.2832; if (da < -Math.PI) da += 6.2832; turn = w < 0 ? p.turn + da * Math.min(1, run / .7) : want; const s = run / (this.i.people[p.who].stride / 1000 * p.tall) * STEPS_, i = Math.floor(s); a = this.walk + i % STEPS_; b = this.walk + (i + 1) % STEPS_; k = s - i; look = 0; }
      l.push([p, [at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]], turn, a, b, k, d, look]); }
    let n = 0; for (const c of trains) { if (c.bare || !/lead|middle|bus$/.test(c.shape)) continue; if (!aboard && c.own) { n++; continue; } const kind = c.shape === 'bus' ? 'bus' : /lead/.test(c.shape) ? 'lead' : 'middle', m = c.part; n++; if (Math.hypot(m[12], m[14]) > 160) continue; const sway = Math.sin(t * 1.9 + n) * .01, head = Math.atan2(m[2], m[0]); for (const p of kind === 'bus' ? [...this.riders.bus[0], ...c.own ? [] : [this.riders.driver]] : this.riders[kind][n % 6]) { const [x, y, z] = p.p; l.push([p, [0, 1, 2].map(i => m[i] * x + m[4 + i] * y + m[8 + i] * z + m[12 + i]), p.turn + head + sway, p.pose, p.other, this.shifts(p, t), 0, this.looks(p, t) * (p.sits ? .6 : 1)]); const q = l[l.length - 1]; q[6] = Math.hypot(...q[1]); } } return l; }
}
// ---- drawing them ----
// Long hair hangs as it does standing, which in a seat is through the back of it: here it goes no farther back than the cushion (keel-twin's stock.cap, `pair`: its face leans from 115 mm behind a sitter to 210), but over the top it may.
function leaning(poses) {
  const sits = poses.map((n, i) => /^sit/.test(n) ? i : -1).filter(i => i >= 0), mark = '  // Which way the axes they were at rest in go now', first = sits[0], last = sits[sits.length - 1]; if (last - first !== sits.length - 1 || !FIGURES.V.includes(mark)) throw Error('leaning: the ways of sitting, or figures.js, are not as they were');
  return FIGURES.V.replace(mark, `  int way = a % ${poses.length}; if ((int(aKind) == 2 || int(aKind) == 5) && way >= ${first} && way <= ${last}) q.x = min(q.x, mix(.135, .23, (q.y - .44) / .62) + smoothstep(1.03, 1.12, q.y) * .25);\n${mark}`);
}
Object.assign(Painter.prototype, {
  // Everybody comes with their two smallest sizes; the rest, and their pictures, once the train can be driven (`closer`).
  people(folk) {
    const gl = this.gl, F = folk.f, i = F.index, rows = i.people.length * i.poses.length, one = i.poses.length * FIGURES.BONES * 12, n = one * i.people.length; this.folk = folk; const V = leaning(i.poses); this.man = this.program(TOP_ + V, TOP_ + LIGHT_ + FIGURES.F); this.man0 = this.program(TOP_ + V, NONE_F); this.poses_ = i.poses.length; this.crowd_ = gl.createBuffer();
    this.figures = new Figures(gl, { side: this.small ? 512 : 1024, most: i.people.length, fine: this.card.fine }); for (const p of i.people) this.figures.add(Figures.read(new Uint8Array(F.buffer, F.base + p.at, p.n)));
    const packed = new Int16Array(n), low = new Uint8Array(F.buffer, F.base + i.bones, n), high = new Uint8Array(F.buffer, F.base + i.bones + n, n); for (let k = 0; k < n; k++) packed[k] = (low[k] | high[k] << 8) + (k < one ? 0 : packed[k % one]);          // everybody's ways as they differ from the first person's
    this.figures.moves(Float32Array.from(packed, (v, k) => v / (k % 4 === 3 ? 8192 : 16384)), rows); gl.bindTexture(gl.TEXTURE_2D, null);
  },
  // The whole of one person: how long the three parts are, then the shape, packed, and the two pictures (web/people.py).
  async closer(who, bytes) {
    const [a, b, c] = new Uint32Array(bytes.slice(0, 12).buffer), part = (at, n) => new Blob([bytes.subarray(at, at + n)]), pic = (at, n) => createImageBitmap(new Blob([bytes.subarray(at, at + n)], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const [shape, colour, slope] = await Promise.all([new Response(part(12, a).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), pic(12 + a, b), pic(12 + a + b, c)]); this.figures.grow(who, Figures.read(new Uint8Array(shape))); this.figures.picture(who, colour, slope); colour.close(); slope.close();
  },
  // Sorted once a picture by who they are and how near; every view then draws the same lists. They are made facing -x.
  gather(list) {
    const [d1, d2, d3] = this.small ? [2.6, 8, 24] : [4.2, 13, 40], sets = new Map(), E = this.eye, o = [], a = []; for (const q of list || []) { const k = q[0].who * 4 + (q[6] > d3 ? 3 : q[6] > d2 ? 2 : q[6] > d1 ? 1 : 0); (sets.get(k) || sets.set(k, []).get(k)).push(q); }
    for (const [k, l] of sets) { o.push({ who: k >> 2, size: k & 3, first: a.length / FIGURES.ROW, n: l.length }); for (const [p, at, turn, x, y, m, , look] of l) { const c = Math.cos(turn), s = Math.sin(turn); a.push(-c, 0, s, at[0] + E[0], 0, 1, 0, at[1] + E[1], -s, 0, -c, at[2] + E[2], p.who * this.poses_ + x, p.who * this.poses_ + y, m, p.tall, 1, 1, 1, p.dye, 1, 1, 1, 2 + look); } }
    this.folk_ = o; const gl = this.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.crowd_); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.DYNAMIC_DRAW);
  },
  folks(g, view, dark) { if (!this.folk_ || !this.folk_.length) return; const gl = this.gl; this.use(g, view); this.figures.begin(g.u, [UNIT.uMoves, UNIT.uColours, UNIT.uSlopes], dark > 0 ? this.sun.map(v => -v) : undefined); if (!(dark > 0)) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); for (const s of this.folk_) this.figures.draw(g.u, this.crowd_, s.who, dark > 0 ? Math.max(2, s.size) : s.size, s.first, s.n); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0); },
});
