// What stands still: the stands and their people, the roof and its lamps, the posts. The court's measures are lib/court.cap's; the bowl's are the tennis arena's (tennis/venues/rod_laver.cap), rounded.
'use strict';
const COURT = { long: 30.5, wide: 15.25, third: 30.5 / 6, circle: 4.9, centre: .45, line: .05, ringIn: .19, rod: .015, arm: .15, high: 3.05, post: .08, pad: .04, netDeep: .42 }; COURT.ringOut = COURT.post + COURT.arm + COURT.rod + COURT.ringIn;
const FLOOR = { x: 12.75, z: 21.5, round: 3.5 };
class Soup {                                               // corners of 10 numbers: place, slope, colour, glow
  constructor() { this.v = []; this.i = []; }
  corner(p, n, c, g = 0) { this.v.push(p[0], p[1], p[2], n[0], n[1], n[2], c[0], c[1], c[2], g); return this.v.length / 10 - 1; }
  quad(a, b, c, d, n, col, g) { const o = this.corner(a, n, col, g); this.corner(b, n, col, g); this.corner(c, n, col, g); this.corner(d, n, col, g); this.i.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  box(x0, y0, z0, x1, y1, z1, c, g) { this.quad([x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], [0, 1, 0], c, g); this.quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0], c, g); this.quad([x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [0, 0, -1], c, g); this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1], c, g); this.quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0], c, g); this.quad([x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0], [1, 0, 0], c, g); }
  tube(a, b, r, n, c, g) { const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d), u = d.map(x => x / l), s = Math.abs(u[1]) > .9 ? [1, 0, 0] : [0, 1, 0]; let x = [u[1] * s[2] - u[2] * s[1], u[2] * s[0] - u[0] * s[2], u[0] * s[1] - u[1] * s[0]]; const m = Math.hypot(...x); x = x.map(e => e / m); const y = [u[1] * x[2] - u[2] * x[1], u[2] * x[0] - u[0] * x[2], u[0] * x[1] - u[1] * x[0]], o = this.v.length / 10;
    for (let i = 0; i <= n; i++) { const t = i / n * Math.PI * 2, q = [0, 1, 2].map(e => x[e] * Math.cos(t) + y[e] * Math.sin(t)); this.corner([0, 1, 2].map(e => a[e] + q[e] * r), q, c, g); this.corner([0, 1, 2].map(e => b[e] + q[e] * r), q, c, g); } for (let i = 0; i < n; i++) { const k = o + i * 2; this.i.push(k, k + 1, k + 3, k, k + 3, k + 2); } }
}
const ink = h => [h >> 16 & 255, h >> 8 & 255, h & 255].map(v => Math.pow(v / 255, 2.2));
// Round the floor, `out` metres beyond its edge: places, the way out, and how far along.
function loop(out, step) { const r = FLOOR.round + out, x = FLOOR.x - FLOOR.round, z = FLOOR.z - FLOOR.round, l = []; let far = 0; const push = (px, pz, nx, nz) => { if (l.length) far += Math.hypot(px - l[l.length - 1].x, pz - l[l.length - 1].z); l.push({ x: px, z: pz, nx, nz, far }); };
  const side = (ax, az, bx, bz, nx, nz) => { const n = Math.max(1, Math.round(Math.hypot(bx - ax, bz - az) / step)); for (let i = 0; i < n; i++) push(ax + (bx - ax) * i / n + nx * r, az + (bz - az) * i / n + nz * r, nx, nz); }, bend = (cx, cz, a) => { const n = Math.max(3, Math.round(r * Math.PI / 2 / step)); for (let i = 0; i < n; i++) { const t = a + i / n * Math.PI / 2; push(cx + Math.sin(t) * r, cz + Math.cos(t) * r, Math.sin(t), Math.cos(t)); } };
  side(x, -z, x, z, 1, 0); bend(x, z, Math.PI / 2 - Math.PI); l.length = 0; far = 0;       // begun again below, in order round
  side(-x, z, x, z, 0, 1); for (let i = 0, n = Math.max(3, Math.round(r * 1.57 / step)); i < n; i++) { const t = i / n * Math.PI / 2; push(x + Math.sin(t) * r, z + Math.cos(t) * r, Math.sin(t), Math.cos(t)); }
  side(x, z, x, -z, 1, 0); for (let i = 0, n = Math.max(3, Math.round(r * 1.57 / step)); i < n; i++) { const t = Math.PI / 2 + i / n * Math.PI / 2; push(x + Math.sin(t) * r, -z + Math.cos(t) * r, Math.sin(t), Math.cos(t)); }
  side(x, -z, -x, -z, 0, -1); for (let i = 0, n = Math.max(3, Math.round(r * 1.57 / step)); i < n; i++) { const t = Math.PI + i / n * Math.PI / 2; push(-x + Math.sin(t) * r, -z + Math.cos(t) * r, Math.sin(t), Math.cos(t)); }
  side(-x, -z, -x, z, -1, 0); for (let i = 0, n = Math.max(3, Math.round(r * 1.57 / step)); i < n; i++) { const t = Math.PI * 1.5 + i / n * Math.PI / 2; push(-x + Math.sin(t) * r, z + Math.cos(t) * r, Math.sin(t), Math.cos(t)); }
  push(l[0].x, l[0].z, l[0].nx, l[0].nz); return l; }
const TIERS = [{ out: 1.3, up: 1.15, rows: 21, deep: .8, rise: .26, more: .009 }, { out: 18.6, up: 11.9, rows: 16, deep: .8, rise: .48, more: .004 }];
function standsBuilt() {
  const s = new Soup(), seats = [], step = [.055, .075, .1], face = [.02, .035, .06], wall = ink(0x1b3a57); let seed = 7; const roll = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const band = (o1, y1, o2, y2, c, n, g) => { const a = loop(o1, 1.2), b = loop(o2, 1.2), k = Math.min(a.length, b.length); for (let i = 0; i < k - 1; i++) { const p = a[i], q = a[i + 1], u = b[Math.round(i * (b.length - 1) / (k - 1))], v = b[Math.round((i + 1) * (b.length - 1) / (k - 1))], w = n ? [0, n, 0] : [-p.nx, 0, -p.nz]; s.quad([p.x, y1, p.z], [q.x, y1, q.z], [v.x, y2, v.z], [u.x, y2, u.z], w, c, g); } };
  band(0, 0, 0, 1.05, wall, 0, 0); band(0, 1.05, 1.3, 1.15, step, 1, 0);
  for (const t of TIERS) { let y = t.up, d = t.out; for (let k = 0; k < t.rows; k++) { const rise = t.rise + t.more * k; band(d, y, d + t.deep, y, step, 1, 0); band(d + t.deep, y, d + t.deep, y + rise, face, 0, 0);
      const l = loop(d + .42, .5); for (const p of l) { const aisle = Math.abs((p.far + 1000) % 13.2 - 6.6) < .62; if (aisle) continue; const full = roll() < .93; seats.push(p.x, y, p.z, full ? 1 : 0, roll(), roll(), roll(), Math.atan2(-p.nx, -p.nz)); } y += rise; d += t.deep; } t.top = y; t.end = d; }
  const low = TIERS[0], high = TIERS[1]; band(low.end, low.top, high.out + .3, low.top + .3, face, 1, 0); band(high.out, 8.9, high.out, high.up + .9, ink(0x0b1c30), 0, 0); band(high.out - .02, 9.6, high.out - .02, 10.3, ink(0x2f8c86), 0, .55); band(high.end, high.top, high.end, 28, [.012, .018, .03], 0, 0);
  // the roof: a dark lid, its trusses, and the lamps hung from them
  s.quad([-60, 28, -70], [60, 28, -70], [60, 28, 70], [-60, 28, 70], [0, -1, 0], [.012, .017, .028], 0);
  for (let z = -36; z <= 36; z += 9) { s.box(-44, 26.4, z - .18, 44, 26.8, z + .18, [.05, .06, .08], 0); s.box(-44, 24.6, z - .12, 44, 24.85, z + .12, [.05, .06, .08], 0); for (let x = -42; x <= 42; x += 3) s.tube([x, 24.7, z], [x + 1.5, 26.6, z], .06, 5, [.05, .06, .08], 0); }
  for (const x of LAMPS.x) for (let z = -LAMPS.z; z <= LAMPS.z; z += 2.6) s.box(x - .55, LAMPS.y, z - .8, x + .55, LAMPS.y + .25, z + .8, [1, .97, .9], 9);
  return { s, seats: new Float32Array(seats) }; }
const LAMPS = { x: [-9.5, 9.5], y: 23.6, z: 19.5 };
function postsBuilt() { const s = new Soup(), steel = ink(0xf1f3f4), C = COURT; const cord = [];
  for (const e of [-1, 1]) { const foot = e * (C.long / 2 - C.post / 2), mid = e * (C.long / 2 - C.ringOut), top = C.high - C.rod / 2, pad = ink(e > 0 ? 0x14323e : 0x5b2348);
    s.tube([0, 0, foot], [0, C.high - .19, foot], C.post / 2 + C.pad, 28, pad); s.tube([0, C.high - .19, foot], [0, C.high, foot], C.post / 2, 24, steel); s.quad([-.04, C.high, foot - .04], [.04, C.high, foot - .04], [.04, C.high, foot + .04], [-.04, C.high, foot + .04], [0, 1, 0], steel); s.tube([0, top, foot - e * C.post / 2], [0, top, mid + e * (C.ringIn + C.rod / 2)], C.rod / 2 + .001, 12, steel);
    const r = C.ringIn + C.rod / 2, at = (i, n, r, y) => [r * Math.sin(i / n * 2 * Math.PI), y, mid + r * Math.cos(i / n * 2 * Math.PI)]; for (let i = 0; i < 48; i++) s.tube(at(i, 48, r, top), at(i + 1, 48, r, top), C.rod / 2, 10, steel);
    const cords = 16, rows = 8; for (let j = 0; j < rows; j++) for (let i = 0; i < cords; i++) for (const w of [1, -1]) for (let h = 0; h < 2; h++) { const p = h / 2, q = (h + 1) / 2, y = t => top - C.rod / 2 - C.netDeep * (j + t) / rows, rr = t => C.ringIn + .006 - .055 * (j + t) / rows, k = i * 2 + j % 2; s.tube(at(k + w * p, cords * 2, rr(p), y(p)), at(k + w * q, cords * 2, rr(q), y(q)), .0021, 5, ink(0xf7f7f4), 0); } }
  return s; }
