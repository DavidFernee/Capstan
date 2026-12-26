// The two nets: cords knotted in diamonds, hung from the ring, each knot a small weight. Worked out as the page plays, from where the match has the ball: it pushes the cords out as it drops through and drags them down with it, and when
// it leaves they spring up and swing until the air has stilled them. By eye: how much a cord drags, how soon the swinging dies, and that the net hangs a little narrower at the foot than the ball.
'use strict';
const NET = { cords: 16, rows: 8, thick: .0024, foot: .082, drag: 60, stills: .3, gives: .3, step: .004, before: 1.6 };
class Nets {
  constructor() {
    const { cords, rows } = NET, C = COURT; this.top = C.high - C.rod; this.p = []; this.was = []; this.pairs = []; this.moves = [true, true]; const one = []; this.mid = [C.long / 2 - C.ringOut, -(C.long / 2 - C.ringOut)];
    for (let j = 0; j <= rows; j++) for (let i = 0; i < cords; i++) { const a = (i * 2 + j % 2) / (cords * 2) * 2 * Math.PI, t = j / rows, r = C.ringIn + .004 + (NET.foot - C.ringIn - .004) * Math.pow(t, .8); one.push(r * Math.sin(a), this.top - C.netDeep * t, r * Math.cos(a)); }
    for (let j = 0; j < rows; j++) for (let i = 0; i < cords; i++) for (const w of [1, -1]) { const k = i * 2 + j % 2 + w, a = j * cords + i, b = (j + 1) * cords + (Math.floor((k - (j + 1) % 2) / 2) + cords) % cords, l = Math.hypot(one[a * 3] - one[b * 3], one[a * 3 + 1] - one[b * 3 + 1], one[a * 3 + 2] - one[b * 3 + 2]); this.pairs.push([a * 3, b * 3, l]); }
    this.one = one; for (let e = 0; e < 2; e++) { const q = new Float32Array(one); for (let i = 2; i < q.length; i += 3) q[i] += this.mid[e]; this.p.push(q); this.was.push(q.slice()); }
    this.at = null; this.load();
  }
  hung(e) { for (let i = 0; i < this.one.length; i++) { this.p[e][i] = this.one[i] + (i % 3 === 2 ? this.mid[e] : 0); this.was[e][i] = this.p[e][i]; } }
  // To moment `f` of the match. After a leap in time the nets are hung still a little earlier, and brought up to it.
  to(f, places, step) {
    const from = this.at, second = 1000 / step; if (from === null || f < from || f - from > second * .6) { this.hung(0); this.hung(1); this.at = Math.max(0, f - NET.before * second); } const b = [0, 0, 0], c = [0, 0, 0], by = NET.step * second; let any = from !== f;
    while (this.at + by <= f) { places(this.at, c); this.at += by; places(this.at, b); for (let e = 0; e < 2; e++) { const near = Math.abs(b[2] - this.mid[e]) < .9 && Math.abs(b[0]) < .9 && b[1] > 2 && b[1] < 3.8; if (near) this.moves[e] = true; if (this.moves[e] || near) this.pulled(e, b, c); } }
    if (any) this.drawn(); }
  pulled(e, b, c) {
    const p = this.p[e], w = this.was[e], h = NET.step, slow = Math.exp(-h * NET.stills), n = NET.cords * 3, R = .1114 + NET.thick, drag = 1 - Math.exp(-h * NET.drag); let quick = 0;
    for (let i = n; i < p.length; i += 3) { let vx = (p[i] - w[i]) * slow, vy = (p[i + 1] - w[i + 1]) * slow, vz = (p[i + 2] - w[i + 2]) * slow; const x = p[i] - b[0], y = p[i + 1] - b[1], z = p[i + 2] - b[2]; if (x * x + y * y + z * z < (R + .006) ** 2) { vx += (b[0] - c[0] - vx) * drag; vy += (b[1] - c[1] - vy) * drag; vz += (b[2] - c[2] - vz) * drag; }
      quick = Math.max(quick, Math.abs(vx) + Math.abs(vy) + Math.abs(vz)); w[i] = p[i]; w[i + 1] = p[i + 1]; w[i + 2] = p[i + 2]; p[i] += vx; p[i + 1] += vy - 9.807 * h * h; p[i + 2] += vz; }
    for (let k = 0; k < 7; k++) { for (const [i, j, l] of this.pairs) { const x = p[j] - p[i], y = p[j + 1] - p[i + 1], z = p[j + 2] - p[i + 2], d = Math.hypot(x, y, z) || 1e-6, off = d - l; if (off < 0) continue; const g = off / d * (i < n ? 1 : .5) * NET.gives; p[j] -= x * g; p[j + 1] -= y * g; p[j + 2] -= z * g; if (i >= n) { p[i] += x * g; p[i + 1] += y * g; p[i + 2] += z * g; } }
      // Cords are kept outside the ball, and a net's own cords are stiff enough to keep it open.
      for (let i = n; i < p.length; i += 3) { const x = p[i] - b[0], y = p[i + 1] - b[1], z = p[i + 2] - b[2], d = Math.hypot(x, y, z); if (d < R) { const g = R / (d || 1e-6); p[i] = b[0] + x * g; p[i + 1] = b[1] + y * g; p[i + 2] = b[2] + z * g; } } }
    for (let j = 1; j <= NET.rows; j++) { let mx = 0, mz = 0; const o = j * n, r = Math.hypot(this.one[o], this.one[o + 2]); for (let i = 0; i < n; i += 3) { mx += p[o + i]; mz += p[o + i + 2]; } mx /= NET.cords; mz /= NET.cords; for (let i = 0; i < n; i += 3) { const wx = mx + this.one[o + i], wz = mz + this.one[o + i + 2], k = .004; p[o + i] += (wx - p[o + i]) * k; p[o + i + 2] += (wz - p[o + i + 2]) * k; } }
    if (quick < 2e-5) { if (++this.quiet > 150) { this.moves[e] = false; this.quiet = 0; } } else this.quiet = 0; }
  load() { const s = new Soup(), white = ink(0xf7f7f4), many = this.pairs.length * 2; for (let k = 0; k < many; k++) for (let i = 0; i < 8; i++) s.corner([0, 0, 0], [0, 1, 0], white, 0); for (let k = 0; k < many; k++) for (let i = 0; i < 4; i++) { const o = k * 8, a = i * 2, b = (i * 2 + 2) % 8; s.i.push(o + a, o + a + 1, o + b + 1, o + a, o + b + 1, o + b); }
    this.v = new Float32Array(s.v); this.g = soupLoaded(s, true); this.drawn(); }
  drawn() { const v = this.v, r = NET.thick; let o = 0; for (let e = 0; e < 2; e++) { const p = this.p[e]; for (const [i, j] of this.pairs) { let x = p[j] - p[i], y = p[j + 1] - p[i + 1], z = p[j + 2] - p[i + 2]; const l = Math.hypot(x, y, z) || 1; x /= l; y /= l; z /= l; let ax = -z, az = x, m = Math.hypot(ax, az); if (m < .01) { ax = 1; az = 0; m = 1; } ax /= m; az /= m; const bx = y * az, by = z * ax - x * az, bz = -y * ax;
        for (let q = 0; q < 4; q++) { const c = q === 0 ? 1 : q === 2 ? -1 : 0, s = q === 1 ? 1 : q === 3 ? -1 : 0, nx = ax * c + bx * s, ny = by * s, nz = az * c + bz * s; for (const t of [i, j]) { v[o] = p[t] + nx * r; v[o + 1] = p[t + 1] + ny * r; v[o + 2] = p[t + 2] + nz * r; v[o + 3] = nx; v[o + 4] = ny; v[o + 5] = nz; o += 10; } } } }
    gl.bindBuffer(gl.ARRAY_BUFFER, this.g.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, v); }
}
