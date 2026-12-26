// The people, fourteen who play and two who umpire, and the ball: read from far.bin, nearTP.bin, moveN.bin and ball.bin (pack.py), and their bones worked out for a moment. Metres; x to the left of whoever faces +z, y up, z from post to post.
'use strict';
async function fetched(name, told) {                      // a gzip file, opened
  const r = await fetch(name); if (!r.ok) throw new Error(name + ' could not be fetched');
  const parts = []; let n = 0; const from = r.body.getReader();
  for (;;) { const { done, value } = await from.read(); if (done) break; parts.push(value); n += value.length; if (told) told(n); }
  const b = new Uint8Array(await new Blob(parts).arrayBuffer());
  if (b[0] !== 0x1f || b[1] !== 0x8b) return b;            // a server that has opened it already
  return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}
const BONE_COUNT = 66;
// ---- one body: its rest bones, corners and triangles, from place o of a file
function bodyIn(b, o) {
  const d = new DataView(b.buffer, b.byteOffset), n = d.getUint32(o, true), t = d.getUint32(o + 4, true); o += 8;
  const rest = new Float32Array(BONE_COUNT * 3); for (let i = 0; i < BONE_COUNT * 3; i++) rest[i] = d.getInt32(o + i * 4, true) / 32000; o += BONE_COUNT * 12;
  const v = new Uint8Array(n * 32); for (let k = 0; k < 32; k++) for (let i = 0, q = o + k * n; i < n; i++) v[i * 32 + k] = b[q + i]; o += n * 32;
  const tri = new Uint32Array(b.slice(o, o + t * 12).buffer); return { n, t, rest, v, tri, end: o + t * 12 };
}
// ---- turns, as four numbers w x y z
const mulQ = (o, a, i, b, j, c) => { const w = a[i], x = a[i + 1], y = a[i + 2], z = a[i + 3], W = b[j], X = b[j + 1], Y = b[j + 2], Z = b[j + 3];
  o[c] = w * W - x * X - y * Y - z * Z; o[c + 1] = w * X + x * W + y * Z - z * Y; o[c + 2] = w * Y - x * Z + y * W + z * X; o[c + 3] = w * Z + x * Y - y * X + z * W; };
const mixQ = (o, a, i, b, j, t, c) => { let s = a[i] * b[j] + a[i + 1] * b[j + 1] + a[i + 2] * b[j + 2] + a[i + 3] * b[j + 3] < 0 ? -t : t, l = 0; for (let k = 0; k < 4; k++) { const v = a[i + k] * (1 - t) + b[j + k] * s; o[c + k] = v; l += v * v; } l = 1 / Math.sqrt(l); for (let k = 0; k < 4; k++) o[c + k] *= l; };
const tmpP = new Float32Array(3);
const spin = (q, i, x, y, z) => { const w = q[i], a = q[i + 1], b = q[i + 2], c = q[i + 3], tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x); tmpP[0] = x + w * tx + b * tz - c * ty; tmpP[1] = y + w * ty + c * tx - a * tz; tmpP[2] = z + w * tz + a * ty - b * tx; return tmpP; };
const BENT = [.08, .24, .43, .6, .73, .8], WRUNG = [.04, .1, .17, .24, .32, .4];
// ---- where everybody is: a minute at a time
const COLS = 73, ALL = 16;
class Moves {
  constructor(meta) { this.meta = meta; this.minutes = []; this.asked = []; const f = Uint8Array.from(atob(meta.fingers), c => c.charCodeAt(0)), u = new Uint16Array(f.buffer); this.close = new Float32Array(u.length); for (let i = 0; i < u.length; i++) this.close[i] = (u[i] - 32768) / 32768; }
  async want(k) { if (k < 0 || k * this.meta.minute >= this.meta.many || this.asked[k]) return this.asked[k]; return this.asked[k] = fetched(`${this.meta.folder || ''}move${k}.bin`).then(b => {
      const cols = ALL * COLS, n = b.length / 3 / cols, all = n * cols, a = new Int32Array(all);
      for (let c = 0; c < cols; c++) { let v = 0, d = 0; for (let i = 0; i < n; i++) { const p = c * n + i, z = b[p] | b[p + all] << 8 | b[p + 2 * all] << 16, e = z >>> 1 ^ -(z & 1); if (i === 0) v = e; else { d = i === 1 ? e : d + e; v += d; } a[i * cols + c] = v; } }
      this.minutes[k] = { a, n, cols }; }).catch(e => { this.asked[k] = null; throw e; }); }
  has(f) { return !!this.minutes[Math.floor(f / this.meta.minute)]; }
  spot(f) { const m = this.meta.minute, k = Math.min(Math.floor(f / m), Math.ceil(this.meta.many / m) - 1), g = this.minutes[k]; if (!g) return null; let i = Math.floor(f - k * m), t = f - k * m - i; if (i >= g.n - 1) { i = g.n - 2; t = 1; } return { a: g.a, o: i * g.cols, c: g.cols, t }; }
  hips(w, f, out) { const s = this.spot(f); if (!s) return false; for (let k = 0; k < 3; k++) { const p = s.o + w * COLS + k; out[k] = (s.a[p] * (1 - s.t) + s.a[p + s.c] * s.t) / 2000; } return true; }
}
// The ball, a place and a turn every 10 ms of the whole quarter.
class Flight {
  constructor(b) { const n = b.length / 21, a = this.a = new Int32Array(n * 7); this.n = n; for (let c = 0; c < 7; c++) { let v = 0, d = 0; for (let i = 0; i < n; i++) { const p = c * n + i, z = b[p] | b[p + 7 * n] << 8 | b[p + 14 * n] << 16, e = z >>> 1 ^ -(z & 1); if (i === 0) v = e; else { d = i === 1 ? e : d + e; v += d; } a[i * 7 + c] = v; } } this.q = new Float32Array(4); }
  at(f, out) { const g = Math.max(0, Math.min(this.n - 1.001, f * 4)), i = Math.floor(g), t = g - i, a = this.a, o = i * 7; for (let k = 0; k < 3; k++) out[k] = (a[o + k] * (1 - t) + a[o + 7 + k] * t) / 2000; this.o = o; this.t = t; return true; }
  turn(m) { mixQ(this.q, this.a, this.o + 3, this.a, this.o + 10, this.t, 0); const [w, x, y, z] = this.q; m[0] = 1 - 2 * (y * y + z * z); m[1] = 2 * (x * y + w * z); m[2] = 2 * (x * z - w * y); m[3] = 2 * (x * y - w * z); m[4] = 1 - 2 * (x * x + z * z); m[5] = 2 * (y * z + w * x); m[6] = 2 * (x * z + w * y); m[7] = 2 * (y * z - w * x); m[8] = 1 - 2 * (x * x + y * y); }
}
class Bones {
  constructor() { this.q = new Float32Array(BONE_COUNT * 4); this.p = new Float32Array(BONE_COUNT * 3); this.out = new Float32Array(BONE_COUNT * 12); this.s = new Float32Array(64); this.f = new Float32Array(120); this.x = new Float32Array(12); }
  // Everything for player w at moment f: BONE_COUNT rows of a turn and a shift, written to `out`.
  at(moves, w, f, rest) {
    const s = moves.spot(f), { q, p, s: m, x } = this, a = s.a, o = s.o + w * COLS, c = s.c, t = s.t, who = moves.meta.who[w], tall = who[0] / 1000, wide = tall * who[1] / 2000;
    for (let k = 0; k < 16; k++) { let l = 0, i = o + 3 + k * 4; let d = 0; for (let e = 0; e < 4; e++) d += a[i + e] * a[i + c + e]; const g = d < 0 ? -t : t; for (let e = 0; e < 4; e++) { const v = a[i + e] * (1 - t) + a[i + c + e] * g; m[k * 4 + e] = v; l += v * v; } l = 1 / Math.sqrt(l); for (let e = 0; e < 4; e++) m[k * 4 + e] *= l; }
    const put = (b, k) => { for (let e = 0; e < 4; e++) q[b * 4 + e] = m[k * 4 + e]; }, on = (b, from) => { const v = spin(q, from * 4, rest[b * 3] - rest[from * 3], rest[b * 3 + 1] - rest[from * 3 + 1], rest[b * 3 + 2] - rest[from * 3 + 2]); for (let e = 0; e < 3; e++) p[b * 3 + e] = p[from * 3 + e] + v[e]; };
    put(0, 0); for (let e = 0; e < 3; e++) p[e] = (a[o + e] * (1 - t) + a[o + c + e] * t) / 2000; put(1, 1); on(1, 0); put(2, 2); on(2, 1); put(9, 3);
    // The neck: from the chest's turn to the head's, bending and turning by the shares lib/rig gives each joint.
    x[0] = q[8]; x[1] = -q[9]; x[2] = -q[10]; x[3] = -q[11]; mulQ(x, x, 0, q, 36, 4); let l = Math.hypot(x[4], x[6]) || 1, tw = x[4] / l, ty = x[6] / l; if (tw < 0) { tw = -tw; ty = -ty; } x[8] = tw; x[9] = 0; x[10] = -ty; x[11] = 0; mulQ(x, x, 4, x, 8, 0);
    if (x[0] < 0) for (let e = 0; e < 4; e++) x[e] = -x[e]; const sa = Math.acos(Math.min(1, x[0])), si = Math.sin(sa) || 1, ta = Math.atan2(ty, tw), sx = x[1] / si, sy = x[2] / si, sz = x[3] / si;
    for (let j = 0; j < 6; j++) { const b = 3 + j, u = sa * BENT[j], v = ta * WRUNG[j]; x[0] = Math.cos(u); x[1] = sx * Math.sin(u); x[2] = sy * Math.sin(u); x[3] = sz * Math.sin(u); x[4] = Math.cos(v); x[5] = 0; x[6] = Math.sin(v); x[7] = 0; mulQ(x, x, 0, x, 4, 8); mulQ(q, q, 8, x, 8, b * 4); on(b, b - 1); }
    on(9, 8);
    for (let i = 0; i < 2; i++) { const b = 10 + i * 27, k = 4 + i * 6, side = 1 - 2 * i; for (let e = 0; e < 3; e++) { put(b + 1 + e * 2, k + e); put(b + 7 + e * 2, k + 3 + e); }
      // The shoulder rides up, in and forward as the arm rises.
      let dx = rest[b * 3 + 9] - rest[b * 3 + 3], dy = rest[b * 3 + 10] - rest[b * 3 + 4], dz = rest[b * 3 + 11] - rest[b * 3 + 5]; const dl = Math.hypot(dx, dy, dz); dx /= dl; dy /= dl; dz /= dl;
      const r0 = Math.min(1.7, Math.max(0, dy + .7)), v = spin(q, (b + 1) * 4, dx, dy, dz), ux = v[0], uy = v[1], uz = v[2]; x[0] = q[8]; x[1] = -q[9]; x[2] = -q[10]; x[3] = -q[11]; const u = spin(x, 0, ux, uy, uz), rise = Math.min(1.7, Math.max(0, u[1] + .7)) - r0, ahead = u[2] - dz;
      const h = spin(q, 8, rest[b * 3 + 3] - rest[6] - side * wide * rise * .12, rest[b * 3 + 4] - rest[7] + tall * rise * .03, rest[b * 3 + 5] - rest[8] + tall * ahead * .011); for (let e = 0; e < 3; e++) p[b * 3 + 3 + e] = p[6 + e] + h[e];
      on(b + 3, b + 1); on(b + 5, b + 3); on(b + 7, 0); on(b + 9, b + 7); on(b + 11, b + 9);
      const half = (j, one, two) => { mixQ(q, q, one * 4, q, two * 4, .5, j * 4); for (let e = 0; e < 3; e++) p[j * 3 + e] = p[two * 3 + e]; }; half(b, 2, b + 1); half(b + 2, b + 1, b + 3); half(b + 4, b + 3, b + 5); half(b + 6, 0, b + 7); half(b + 8, b + 7, b + 9); half(b + 10, b + 9, b + 11);
      this.fingers(moves, a, o + 67 + i * 2, c, t, i, b, on);
      // The toes, up about the ball of the foot, across the way it points.
      const f = b + 11, g = 64 + i, up = ((a[o + 71 + i] * (1 - t) + a[o + 71 + i + c] * t) / 2 - 32) * Math.PI / 360, zx = rest[g * 3] - rest[f * 3], zz = rest[g * 3 + 2] - rest[f * 3 + 2], zl = Math.hypot(zx, zz);
      x[0] = Math.cos(up); x[1] = -Math.sin(up) * zz / zl; x[2] = 0; x[3] = Math.sin(up) * zx / zl; mulQ(q, q, f * 4, x, 0, g * 4); on(g, f); }
    const out = this.out; for (let b = 0; b < BONE_COUNT; b++) { const i = b * 4, w = q[i], X = q[i + 1], Y = q[i + 2], Z = q[i + 3], j = b * 12, r0 = 1 - 2 * (Y * Y + Z * Z), r1 = 2 * (X * Y - w * Z), r2 = 2 * (X * Z + w * Y), r3 = 2 * (X * Y + w * Z), r4 = 1 - 2 * (X * X + Z * Z), r5 = 2 * (Y * Z - w * X), r6 = 2 * (X * Z - w * Y), r7 = 2 * (Y * Z + w * X), r8 = 1 - 2 * (X * X + Y * Y), x0 = rest[b * 3], y0 = rest[b * 3 + 1], z0 = rest[b * 3 + 2];
      out[j] = r0; out[j + 1] = r1; out[j + 2] = r2; out[j + 3] = p[b * 3] - r0 * x0 - r1 * y0 - r2 * z0; out[j + 4] = r3; out[j + 5] = r4; out[j + 6] = r5; out[j + 7] = p[b * 3 + 1] - r3 * x0 - r4 * y0 - r5 * z0; out[j + 8] = r6; out[j + 9] = r7; out[j + 10] = r8; out[j + 11] = p[b * 3 + 2] - r6 * x0 - r7 * y0 - r8 * z0; }
    return out; }
  // Six curls by three spreads were written out; between them, in proportion.
  fingers(moves, a, o, c, t, side, b, on) { const curl = (a[o] * (1 - t) + a[o + c] * t) / 255 * 1000, wide = (a[o + 1] * (1 - t) + a[o + 1 + c] * t) / 255 * 1000 / 350, at = [0, 150, 300, 500, 750, 1000]; let i = 0; while (i < 4 && at[i + 1] <= curl) i++; const u = Math.min(1, Math.max(0, (curl - at[i]) / (at[i + 1] - at[i]))), e = Math.min(1, Math.floor(wide)), v = Math.min(1, wide - e), g = moves.close, z = this.f, k = (i, e, n) => ((i * 3 + e) * 30 + side * 15 + n) * 4;
    for (let n = 0; n < 15; n++) { mixQ(z, g, k(i, e, n), g, k(i, e + 1, n), v, 0); mixQ(z, g, k(i + 1, e, n), g, k(i + 1, e + 1, n), v, 4); mixQ(z, z, 0, z, 4, u, 8); mulQ(this.q, this.q, (b + 5) * 4, z, 8, (b + 12 + n) * 4); on(b + 12 + n, n % 3 === 0 ? b + 5 : b + 11 + n); } }
}
