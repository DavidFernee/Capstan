// Where a train's carriages stand on the line, and what else is added to the world: signals, boards and the names of stations. It draws nothing itself.
'use strict';
// A six-car train: which shape each carriage is, how long it is over its couplings, and whether it is turned about. x in a shape runs from its outer end.
const CONSIST = [['lead', 24.46, 0], ['middle', 22.76, 0], ['lead', 24.46, 1], ['lead', 24.46, 0], ['middle', 22.76, 0], ['lead', 24.46, 1]];
const OLD_SET = CONSIST.map(([n, l, t]) => [n === 'lead' ? 'old_lead' : 'old_middle', n === 'lead' ? 24.0 : 23.2, t]);
// A carriage whose outer end is at s on a line, going the way of the line, hung between its two bogies. Its part is given beside the eye.
function carriage(line, s, long, turned, eye, flip = 1) {
  const at = k => World.along(line, s - flip * k).p, a = at(long * .17), b = at(long * .83), d = VEC.unit(VEC.add(a, b, -1)), r = VEC.unit([-d[2], 0, d[0]]), u = VEC.cross(r, d), f = VEC.add(a, d, long * .17), o = turned ? VEC.add(f, d, -long) : f, x = turned ? d : d.map(v => -v), z = turned ? r : r.map(v => -v);
  return { part: MAT.basis(x, u, z, VEC.add(o, eye, -1)), d, r, u, o };
}
// doors: which side's are open, 1 the right, -1 the left, and how far.
function train_(line, front, set, eye, own, doors) { const l = []; let s = front; set.forEach(([shape, long, t], i) => { l.push({ shape, own: own && i === 0, doors: doors && doors[1] > 0 ? ((doors[0] > 0) === !!t ? [doors[1], 0] : [0, doors[1]]) : null, ...carriage(line, s, long, t, eye) }); s -= long + .02; }); return l; }
// The station building's corner is where Swanston Street meets Flinders Street; its x runs along Flinders Street, its front is the street's side.
const HOUSE = { corner_x: 220, front_z: -62.927, rail: .64 };
function house_part(world, eye) { if (!world.i.grand) return null; const [x, z, a, back = 0] = world.i.grand, d = [Math.cos(a), 0, Math.sin(a)], out = [-d[2], 0, d[0]], y = world.on(250).p[1] - HOUSE.rail; let o = [x - d[0] * HOUSE.corner_x - out[0] * HOUSE.front_z, y, z - d[2] * HOUSE.corner_x - out[2] * HOUSE.front_z].map((v, k) => v - out[k] * back); return MAT.basis(d, [0, 1, 0], out, VEC.add(o, eye, -1)); }
// The page's one sheet of signs: the names of the stops, and figures for speed boards. Plain letters of our own, no railway's mark.
const PLATES = [50, 65, 80, 40, 95];
function sign_sheet(names) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 2048; const x = c.getContext('2d'); x.clearRect(0, 0, 1024, 2048); x.textBaseline = 'middle';
  names.forEach((n, i) => { x.fillStyle = '#10284a'; x.fillRect(0, i * 128, 1024, 128); x.fillStyle = '#f4f4f0'; x.textAlign = 'center'; let k = 88; do { x.font = `600 ${k}px "Helvetica Neue", Arial, sans-serif`; k -= 4; } while (x.measureText(n).width > 940); x.fillText(n, 512, i * 128 + 68); });
  PLATES.forEach((v, i) => { x.fillStyle = '#f2c81c'; x.fillRect(i * 204, 1840, 204, 204); x.strokeStyle = '#141414'; x.lineWidth = 9; x.strokeRect(i * 204 + 10, 1850, 184, 184); x.fillStyle = '#141414'; x.textAlign = 'center'; x.font = '700 120px "Helvetica Neue", Arial, sans-serif'; x.fillText(v, i * 204 + 102, 1949); });
  return c;
}
// Signals and speed boards beside the line. A signal has two heads, one above the other, each with one round light that changes colour, after Melbourne's practice: green over red, clear;
// yellow over red, be ready to stop at the next; red over red, stop. Every signal keeps a little pile for each of the three, and only the one that is lit is drawn.
class Posts {
  constructor(world, painter, table) {
    this.lit = []; const p = new Pile(), LAMP = { r: 0xFF1808, y: 0xFFA010, g: 0x18F080 }, side = (s, want) => { const q = world.on(s); let best = want, m = 0; for (const o of [want, -want]) for (const k of [2.9, 2.6, 2.3, 2.05]) { const a = Math.sign(o) * k, d = world.track_near(q.p[0] + q.r[0] * a, q.p[2] + q.r[2] * a); if (d > 1.98 && d > m + .15) { m = d; best = a; } } return { q, o: m ? best : Math.sign(want) * 1.98 }; };
    const disc = (P, c, n, r, u, m, h) => { const k = P.put(c, n, 0, 0, h, m), v = [0, 1, 0]; let was = null; for (let i = 0; i <= 18; i++) { const a = i / 18 * 6.283, w = P.put([0, 1, 2].map(j => c[j] + (u[j] * Math.cos(a) + v[j] * Math.sin(a)) * r), n, 0, 0, h, m); if (was !== null) P.tri(k, was, w); was = w; } };
    for (const s of table.signals) { const { q, o } = side(s, -2.6), at = (y, b = 0) => [q.p[0] + q.r[0] * o - q.d[0] * b, q.p[1] + y, q.p[2] + q.r[2] * o - q.d[2] * b], face = q.d.map(v => -v), g = Math.min(world.ground(at(0)[0], at(0)[2]), q.p[1] - .5) - q.p[1]; p.pipe(at(g - .2), at(4.75), .06, OF.steel, 0x8A8F90, 10); const states = [new Pile(), new Pile(), new Pile()];
      for (const [k, y] of [[0, 4.35], [1, 3.35]]) { disc(p, at(y, .13), face, .27, q.r, OF.paint, 0x0C0D0E); disc(p, at(y, .12), q.d, .27, q.r, OF.paint, 0x1A1C1E); p.pipe(at(y, 0), at(y, .14), .12, OF.paint, 0x141618, 12); for (let i = 0; i < 9; i++) { const a = -.35 + i / 8 * 3.84, b = -.35 + (i + 1) / 8 * 3.84, e = (t, d) => { const c = at(y + .125 * Math.sin(t), d); return VEC.add(c, q.r, .125 * Math.cos(t)); }; if (i < 8) p.face(e(a, .14), e(b, .14), e(b, .36), e(a, .40), OF.paint, 0x0C0D0E); } states.forEach((P, st) => disc(P, at(y, .15), face, .088, q.r, OF.lamp, k ? LAMP.r : [LAMP.r, LAMP.y, LAMP.g][st])); }
      p.box(...at(2.45), q.r[0], q.r[2], .34, .22, .02, OF.paint, 0xE8E8E2); this.lit.push(states.map(P => painter.pile(P))); }
    for (const [s, v] of table.limits) { if (s < 100) continue; const k = PLATES.indexOf(v), U = 204 / 1024, V0 = 1840 / 2048, V1 = 2044 / 2048; if (k < 0) continue; const { q, o } = side(s, -2.9), w = .27, at = (a, y) => [q.p[0] + q.r[0] * (o + a), q.p[1] + y, q.p[2] + q.r[2] * (o + a)], g = Math.min(world.ground(at(0, 0)[0], at(0, 0)[2]) - q.p[1], -.5); p.pipe(at(0, g), at(0, 2.4), .035, OF.steel, 0x9A9EA0, 8); const n = q.d.map(v => -v), i = p.n; for (const [a, b, u, t] of [[-1, 0, k * U, V1], [1, 0, (k + 1) * U, V1], [1, 1, (k + 1) * U, V0], [-1, 1, k * U, V0]]) p.put(VEC.add(at(a * w, 1.95 + b * 2 * w), q.d, -.05), n, u, t, 0xFFFFFF, OF.sign); p.tri(i, i + 1, i + 2); p.tri(i, i + 2, i + 3); p.box(...at(0, 1.95), q.r[0], q.r[2], 2 * w, 2 * w, .012, OF.steel, 0x9A9EA0); }
    this.body = painter.pile(p);
  }
  shown(lights) { const l = [this.body]; this.lit.forEach((s, i) => l.push(s[lights[i] || 0])); return l; }
}
