// The shapes that walls are laid of: every brick, tile, length of board and lump of concrete, where the physics has it (units, from buildings.wasm), and every splinter by its own outline.
// Corners are eight numbers each: place, the way it faces, whose it is (a unit, or 100000 and a slot), and what it is (a make; 100 more for what stays behind when it comes loose; 200 more for what is seen only once its piece is broken, and 300 likewise; those of boards only where the next length is gone).
'use strict';
const Laid = (() => {
  const chance = (a, b, c = 0) => { const x = Math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453; return x - Math.floor(x); };
  const quad = (o, a, b, c, d, n, who, kind) => { for (const p of [a, b, c, a, c, d]) o.push(...p, ...n, who, kind); };
  const flat = (a, b, c) => { const u = b.map((x, i) => x - a[i]), v = c.map((x, i) => x - a[i]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1; return n.map(x => x / l); };
  // An outline, anticlockwise, from z0 to z1.
  const prism = (o, p, z0, z1, who, kind, hid) => { const n = p.length; for (let i = 1; i + 1 < n; i++) { for (const q of [p[0], p[i], p[i + 1]]) o.push(q[0], q[1], z1, 0, 0, 1, who, kind); for (const q of [p[0], p[i + 1], p[i]]) o.push(q[0], q[1], z0, 0, 0, -1, who, kind); } for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; quad(o, [a[0], a[1], z0], [b[0], b[1], z0], [b[0], b[1], z1], [a[0], a[1], z1], [(b[1] - a[1]) / l, (a[0] - b[0]) / l, 0], who, hid ? kind + 200 : kind); } };
  // What is under a line from (x0, y1) to (x1, y0).
  const under = (p, x0, y0, x1, y1) => { const at = q => (q[0] - x0) / (x1 - x0) + (q[1] - y0) / (y1 - y0) - 1, o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], s = at(a), t = at(b); if (s <= 0) o.push(a); if ((s < 0 && t > 0) || (s > 0 && t < 0)) { const k = s / (s - t); o.push([a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]); } } return o; };
  const brick = (o, u, v, su, sv, z, who, slope) => { const g = .005, cut = p => slope ? under(p, ...slope) : p, box = (a, b, c, d) => cut([[a, c], [b, c], [b, d], [a, d]]), p = box(u - su + g, u + su - g, v - sv + g, v + sv - g), m = box(u - su, u + su, v - sv, v + sv); if (p.length > 2) prism(o, p, -z, z, who, 3); if (m.length > 2) prism(o, m, .006 - z, z - .006, who, 103); };
  // pieces: from the first picture, for each piece as it was built: [form, half breadth, half height, half thickness, which of its faces looks out].
  const build = (units, pieces) => {
    const o = [], bricks = [], _ = 0; let last = null;
    for (let i = 0; i < units.length / 6; i++) {
      const [f, make, u, v, su, sv] = units.subarray(i * 6, i * 6 + 6), [form, hu, hv, hw, out] = pieces[f], slope = form ? [-hu * 2 / 3, -hv * 2 / 3, hu * 4 / 3, hv * 4 / 3] : null, x0 = form ? slope[0] : -hu, x1 = form ? slope[2] : hu, y0 = form ? slope[1] : -hv, y1 = form ? slope[3] : hv;
      if (make === 3) { if (slope) brick(o, u, v, su, sv, hw, i, slope); else bricks.push(u, v, su, sv, hw, i, chance(i, f), 0); }
      else if (make === 4) {
        // Neighbours share their corners, wherever chance has put them, so that they fit together without a gap.
        const ix = Math.round((u - x0) / (su * 2) - .5) * 2, iy = Math.round((v - y0) / (sv * 2) - .5) * 2, at = (a, b) => { const nx = Math.round((x1 - x0) / su / 2) * 2, ny = Math.round((y1 - y0) / sv / 2) * 2, x = x0 + (x1 - x0) * (ix + a) / nx, y = y0 + (y1 - y0) * (iy + b) / ny, k = .55; return [x < x0 + .01 || x > x1 - .01 ? x : x + (chance(f, ix + a, iy + b) - .5) * su * k, y < y0 + .01 || y > y1 - .01 ? y : y + (chance(f + .5, ix + a, iy + b) - .5) * sv * k]; }, p = [[0, 0], [1, 0], [2, 0], [2, 1], [2, 2], [1, 2], [0, 2], [0, 1]].map(q => at(...q)), c = slope ? under(p, ...slope) : p; if (c.length > 2) prism(o, c, -hw, hw, i, 4, true);
      } else if (make === 1) {
        // One length of weatherboard: its foot stands out over the one below, and its ends are torn where it is not at the end of the wall.
        const m = 4, row = Math.round((v - y0) / .16), torn = (x, k) => x < x0 + .01 || x > x1 - .01 ? x : x + (chance(f * 7 + row, i, k) - .5) * (k === 0 || k === m ? .05 : .13), L = [], R = []; for (let k = 0; k <= m; k++) { const y = v - sv + sv * 2 * k / m; R.push([torn(u + su, k), y]); L.push([u - su, y]); } if (last && last.f === f && last.row === row) last.R.forEach((q, k) => { L[k][0] = q[0]; L[k][1] = q[1]; }); last = { f, row, R };
        if (slope) { const c = under([...L.map((_, k) => R[k]), ...L.slice().reverse()], ...slope); if (c.length > 2) prism(o, c, -.010, .012, i, 1, true); continue; }
        const z = y => out * (.008 + .016 * (1 - (y - v + sv) / (sv * 2))), b = -out * .008, n = flat([0, 0, z(v - sv)], [out, 0, z(v - sv)], [0, sv * 2, z(v + sv)]), face = (a, c, d, e, k) => out > 0 ? quad(o, a, c, d, e, k, i, 1) : quad(o, e, d, c, a, k, i, 1);
        for (let k = 0; k < m; k++) { const a = L[k], c = R[k], d = R[k + 1], e = L[k + 1]; face([...a, z(a[1])], [...c, z(c[1])], [...d, z(d[1])], [...e, z(e[1])], n); face([...e, b], [...d, b], [...c, b], [...a, b], [0, 0, -out]); for (const [p, q, s] of [[a, e, -1], [d, c, 1]]) quad(o, [...p, b], [...q, b], [...q, z(q[1])], [...p, z(p[1])], [s, 0, 0], i, s < 0 ? 201 : 301); }
        for (const [k, s] of [[0, -1], [m, 1]]) quad(o, [...L[k], b], [...R[k], b], [...R[k], z(R[k][1])], [...L[k], z(L[k][1])], [0, s, 0], i, 1);
      } else if (make === 5) {
        // A pantile, its foot lying on the head of the one below, and the batten under it.
        const m = 6, y = v - sv - .03, t = v + sv, zz = k => .016 + .013 * Math.cos(k / m * 6.2832), at = (k, top, up) => [u - su + su * 2 * k / m, top ? t : y, out * (zz(k) + (top ? 0 : .026) + (up ? .010 : -.004))], nn = k => { const s = -Math.sin(k / m * 6.2832) * .013 * 6.2832 / (su * 2), l = Math.hypot(s, 1, .06); return [-s / l, .06 / l * -1, out / l]; };
        for (let k = 0; k < m; k++) { const a = at(k, 0, 1), b = at(k + 1, 0, 1), c = at(k + 1, 1, 1), d = at(k, 1, 1), na = nn(k), nb = nn(k + 1); for (const [p, n] of [[a, na], [b, nb], [c, nb], [a, na], [c, nb], [d, na]]) o.push(...p, ...n, i, 5); quad(o, at(k, 0, 0), at(k + 1, 0, 0), at(k + 1, 1, 0), at(k, 1, 0), [0, 0, -out], i, 5); quad(o, at(k, 0, 0), at(k + 1, 0, 0), b, a, [0, -1, 0], i, 5); quad(o, at(k, 1, 0), at(k + 1, 1, 0), c, d, [0, 1, 0], i, 5); }
        prism(o, [[u - su, v + .05], [u + su, v + .05], [u + su, v + .10], [u - su, v + .10]], out > 0 ? -.035 : .002, out > 0 ? -.002 : .035, i, 105);
      }
    }
    return { mesh: new Float32Array(o), bricks: new Float32Array(bricks) };
  };
  // One splinter in its own frame, in the slot of the loose bit that it is.
  const splinter = (slot, d) => { const [make, hn, n] = d, p = []; for (let i = 0; i < n; i++) p.push([d[3 + i * 2], d[4 + i * 2]]); let a = 0; for (let i = 0; i < n; i++) { const q = p[(i + 1) % n]; a += p[i][0] * q[1] - p[i][1] * q[0]; } if (a < 0) p.reverse(); const o = []; if (n > 2) prism(o, p, -Math.max(hn, .003), Math.max(hn, .003), 100000 + slot, make); return new Float32Array(o); };
  // One brick, for all: a box with its edges taken off, at +-1, and how far in each corner is drawn; then its bed of mortar.
  const one = () => { const o = [], C = [[0, 1, 2], [1, 2, 0], [2, 0, 1]]; const put = (s, t, n, m) => o.push(...s, ...t, ...n, m); for (const [a, b, c] of C) for (const s of [-1, 1]) { const at = (x, y) => { const p = [0, 0, 0], q = [0, 0, 0]; p[a] = s; p[b] = x; p[c] = y; q[b] = -x; q[c] = -y; return [p, q]; }, n = [0, 0, 0]; n[a] = s; const f = [at(-1, -1), at(1, -1), at(1, 1), at(-1, 1)]; for (const k of [0, 1, 2, 0, 2, 3]) put(...f[k], n, 0); for (const k of [0, 1, 2, 0, 2, 3]) if (a === 2) put(f[k][0], [0, 0, 0], n, 1);
      for (const t of [-1, 1]) if (a < 2 || true) { const n2 = [0, 0, 0]; n2[a] = s * .7071; n2[b] = t * .7071; const e = y => { const p = [0, 0, 0]; p[a] = s; p[b] = t; p[c] = y; const q1 = [0, 0, 0], q2 = [0, 0, 0]; q1[b] = -t; q1[c] = -y; q2[a] = -s; q2[c] = -y; return [[p, q1], [p, q2]]; }, A = e(-1), B = e(1); for (const v of [A[0], A[1], B[1], A[0], B[1], B[0]]) put(...v, n2, 0); } } return new Float32Array(o); };
  return { build, splinter, one, chance };
})();
