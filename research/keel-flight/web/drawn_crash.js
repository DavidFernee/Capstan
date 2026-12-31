// After crash.js, for a page drawn by the shared renderer (painter.js): what of a crash is not one of the aeroplane's own parts is told in numbers here, as
// lib/drawn.cap takes them, in place of crash.js's own drawing of it. What happens, and what is kept of it to be seen again, stay in crash.js.
'use strict';
Crash.ready = async function (rules, painter) {
  this.rules = rules; const S = painter.shapes, rest = ms => new Promise(r => setTimeout(r, ms)); for (const n of ['skin', 'fine']) { painter.sorted(S[n], (x, y, z) => rules.c_part(x, y, z, x > 2950 && x < 6300 ? 1 : 0)); await rest(30); }
  this.blade = this.blades(painter); [this.dome, this.man] = this.parachute(painter); this.up = true;
};
// The buildings that are being broken, sheet by sheet: each a net that bows, with nothing where it has ripped open and ragged edges round the hole. First how many there are; then for each
// what sort of house it is (4), its colour (3), how many corners, and for each corner where it is from the eye, and where it was on the building, in centimetres, in place of a way and a colour.
// The number, 0 to 1, that the card's own dice give the house of this number while it stands: it chooses the walls and where the windows are, and they stay when the house breaks.
const luck_ = i => { const m = Math.imul, v = [i, 9, 0].map(n => m(n, 1664525) + 1013904223 | 0), mix = () => { v[0] = v[0] + m(v[1], v[2]) | 0; v[1] = v[1] + m(v[2], v[0]) | 0; v[2] = v[2] + m(v[0], v[1]) | 0; }; mix(); v.forEach((n, k) => { v[k] = n ^ n >>> 16; }); mix(); return (v[0] >>> 8) / 16777215; };
Crash.prototype.sheeted = function (eye) {
  const all = []; let count = 0; if (!this.sheets.length) return [0]; const N = PATCHES + 1;
  const bow = this.bows[this.now > 0 ? Math.min(Math.floor(this.now * KEPT / 4) + 1, this.bows.length - 1) : 0] || this.bows[0], rest = this.film[0], turn = ([w, x, y, z], [a, b, c]) => { const u = 2 * (y * c - z * b), v = 2 * (z * a - x * c), t = 2 * (x * b - y * a); return [a + w * u + y * t - z * v, b + w * v + z * u - x * t, c + w * t + x * v - y * u]; }, dice = n => { const s = Math.sin(n * 12.9898) * 43758.5453; return s - Math.floor(s); };
  const half = v => { const n = Math.max(-16000, Math.min(16000, Math.round(v * 100))), high = Math.floor(n / 128); return high & 255 | (n - high * 128) << 8; }, up = v => Math.max(0, Math.min(65535, Math.round(v * 100) + 4000));
  for (const b of this.lights) for (const roof of [0, 1]) {
    const out = []; for (let i = b.from; i < b.to; i++) {
      const [hu, hv, r] = this.sheets[i]; if (r !== roof) continue; const o = this.lie + i * EACH, q0 = Q4.of(rest, o + 4), q = Q4.toward(Q4.of(this.a, o + 4), Q4.of(this.b, o + 4), this.k), p = [1, 2, 3].map((n, j) => this.a[o + n] + (this.b[o + n] - this.a[o + n]) * this.k + this.at0[j] - eye[j]), awake = this.a[o], cell = (c, d) => c < 0 || d < 0 || c >= PATCHES || d >= PATCHES ? 0 : bow[(i * PATCHES + c) * PATCHES + d];
      const own = l => { const w = turn(q0, l), x = w[0] + rest[o + 1] - b.x, z = w[2] + rest[o + 3] - b.z; return [x * b.cs + z * b.sn, w[1] + rest[o + 2] - b.foot, -x * b.sn + z * b.cs]; }, end = !roof && Math.abs(own([hu, 0, 0])[0] - own([-hu, 0, 0])[0]) < .1 * hu, down = turn(q0, [0, 0, 1])[1] < 0, corners = [];
      for (let c = 0; c < N; c++) for (let d = 0; d < N; d++) {
        let y = 0, n = 0, holes = 0; for (const e of [c - 1, c]) for (const f of [d - 1, d]) { if (e < 0 || f < 0 || e >= PATCHES || f >= PATCHES) continue; const v = cell(e, f); if (v === 127) holes++; else { y += v / 80; n++; } } y = n ? y / n : 0; let u = (c / PATCHES * 2 - 1) * hu, v = (d / PATCHES * 2 - 1) * hv;
        // Round a hole the edge is ragged, and curls the way it was pushed.
        if (holes) { const s = i * 97 + c * 13 + d; u += (dice(s) - .5) * hu / PATCHES * 1.3; v += (dice(s + .5) - .5) * hv / PATCHES * 1.3; y = y * 1.25 + (dice(s + .7) - .3) * .3 * Math.sign(y || 1); }
        const low = down ? d === N - 1 : d === 0, high = down ? d === 0 : d === N - 1; let l = [u, y, v]; if (!roof && low && !awake) l = [u, y, v + (down ? 1.4 : -1.4)]; if (end && high) { const z = own(l)[2]; l = [u, y, v + (down ? -1 : 1) * (b.tall - b.eave) * Math.max(1 - Math.abs(z) / b.hz, 0)]; }
        const at = V.add(turn(q, l), p), seat = own([l[0], 0, l[2]]), y_ = up(seat[1]); corners.push([...at.map(sixteenths), half(seat[0]) | half(seat[2]) << 16, y_ >> 8 | (y_ & 255) << 8]);
      }
      for (let c = 0; c < PATCHES; c++) for (let d = 0; d < PATCHES; d++) if (cell(c, d) !== 127) { const k = c * N + d; for (const e of [k, k + 1, k + N, k + N, k + 1, k + N + 1]) for (const v of corners[e]) out.push(v); }
    }
    if (out.length) { count++; all.push(...told_([b.small, luck_(b.i), b.eave, roof, ...b.hue]), out.length / 5); for (const v of out) all.push(v); }
  }
  return [count, ...all];
};
// Trees that have come loose, each as it lies now; painter.js leaves them out of the wood.
Crash.prototype.felled = function (eye) {
  const l = [], C = this.land; let count = 0; this.trees.forEach((t, n) => {
    const o = (PARTED + n) * EACH, f = this.film[0]; if (!this.a[o]) { C.fallen.delete(t.i); return; } C.fallen.add(t.i); count++;
    const foot = [t.x - this.at0[0] - f[o + 1], C.height(t.x, t.z) - this.at0[1] - f[o + 2], t.z - this.at0[2] - f[o + 3]], q = Q4.toward(Q4.of(this.a, o + 4), Q4.of(this.b, o + 4), this.k), b = Q4.of(f, o + 4), un = [b[0], -b[1], -b[2], -b[3]], w = [q[0] * un[0] - q[1] * un[1] - q[2] * un[2] - q[3] * un[3], q[0] * un[1] + q[1] * un[0] + q[2] * un[3] - q[3] * un[2], q[0] * un[2] - q[1] * un[3] + q[2] * un[0] + q[3] * un[1], q[0] * un[3] + q[1] * un[2] - q[2] * un[1] + q[3] * un[0]], at = [1, 2, 3].map((c, j) => this.a[o + c] + (this.b[o + c] - this.a[o + c]) * this.k + this.at0[j] - eye[j]);
    const k = Math.abs(C.stand.xz[t.i * 2] * 7 + C.stand.xz[t.i * 2 + 1] * 13); l.push(...M.told(M.mul(Q4.matrix(w, at), M.move(...foot))), k % 4, Math.round(k * 618 % 1000), thousandths(t.tall));
  });
  return [count, ...l];
};
// Dust, spray, leaves and earth, ten numbers each: where from the eye, how old, how it went, how large, which it is in thousandths, and its kind with which bit of it this is.
Crash.prototype.dust = function (P, s) {
  const l = [], most = P.small ? 90 : 170; for (const p of this.puffs) { const age = this.now - p.t; if (age < 0 || age > 7) continue; if (age < 2 + p.size * 1.5) l.push([p, age, 0]); if (age < 6 && p.size > .9 && p.kind !== 1) for (let k = 1; k <= (P.small ? 1 : 3); k++) l.push([p, age, k]); }
  const big = l.filter(q => !q[2]).slice(-most), bits = l.filter(q => q[2]).slice(-most * 3), far = q => Math.hypot(...V.add(q[0].at, s.eye, -1)); big.sort((a, b) => far(b) - far(a));
  return [...bits, ...big].flatMap(([p, age, k]) => [...V.add(p.at, s.eye, -1).map(sixteenths), thousandths(age), ...told_(p.v), thousandths(p.size), thousandths(p.id), p.kind | k << 4]);
};
