// What a crash looks like. How everything moves, how far each end is crushed and what comes off the rails is worked out in Capstan (lib/wreck.cap, lib/pileup.cap); this only shows it:
// where each carriage lies, its crushed ends folded up, dust, sparks and bits, a car on a crossing, and the same again slowly. It decides nothing.
// SUPPOSED: the folds in the metal, the dust and the bits, which stand for what the sums leave out. Nobody is shown being hurt: once a crash is hard, the carriages are drawn empty.
'use strict';
const WRECK = 4, HARD = 2.5, CROSSING = 3975, STEP_ = 11, HEAD_ = 9;         // HARD: m/s, above which more than couplers give way. CROSSING: metres; there is no such crossing on the real line
const CAR_LONG = 4.375, CAR_OFF = .5;
const luck_ = seed => () => { seed = Math.imul(seed ^ seed >>> 15, seed | 1); seed ^= seed + Math.imul(seed ^ seed >>> 7, seed | 61); return ((seed ^ seed >>> 14) >>> 0) / 4294967296; };
// The numbers of one moment, given names. They come from r_wreck in web/rail_web.c.
class Moment {
  constructor(f) { this.f = f; [this.what, this.over, this.t, this.closing, this.energy, this.taken, this.ours, this.theirs, this.n] = f; }
  thing(c) { const [x, y, z, yaw, pitch, roll, front, back, off1, off0, v] = this.f.subarray(HEAD_ + c * STEP_, HEAD_ + (c + 1) * STEP_); return { x, y, z, yaw, pitch, roll, front, back, off: off1 + off0, v }; }
}
class Crash {
  constructor(world, first, lead) { this.world = world; this.all = []; this.bits = []; this.luck = luck_(20261226); this.hard = first.closing > HARD; this.lead = lead; this.what = first.what; this.t = 0; this.power = 0; this.add(first); }
  // One more moment. What is thrown up is worked out from how much energy went into the metal since the last, and from bogies that plough.
  add(m) {
    const was = this.all[this.all.length - 1]; this.all.push(m); this.t = m.t; if (!was || m.t <= was.t) return; const dt = m.t - was.t, L = this.luck, W = this.world; this.power = Math.max(0, m.taken - was.taken) / dt; if (this.bits.length > 1400) return;
    for (let c = 0; c + 1 < m.n; c++) { const a = m.thing(c), b = m.thing(c + 1), A = was.thing(c), B = was.thing(c + 1), more = Math.max(0, a.front - A.front) + Math.max(0, b.back - B.back); if (more < .002) continue; const q = W.on(a.x + this.half(m, c) - a.front), car = m.what === 2 && c + 2 === m.n;
      for (let i = Math.min(16, Math.ceil(more * (car ? 160 : 90))); i > 0; i--) { const u = (L() - .5) * 2.4, h = car ? .4 + L() * .8 : .7 + L() * 2.6, k = L(), v = a.v, out = (L() - .5) * 11, p = VEC.add(VEC.add(q.p, q.r, a.y + u * .8), [0, h, 0]), kind = k < .30 ? 3 : k < .62 ? 1 : k < .84 ? 0 : 2; this.bits.push({ t: m.t, p, v: VEC.add(VEC.add(VEC.add([0, 1.5 + L() * 5, 0], q.d, v * (.35 + .5 * L()) + (L() - .5) * 5), q.r, out + u * 1.5), [0, 0, 0]), low: q.p[1] - .42, kind, size: kind === 0 ? .5 + L() * .7 : kind === 1 ? .015 + L() * .035 : kind === 2 ? (L() < .07 ? .2 + L() * .35 : .03 + L() * .08) : .015, life: kind === 0 ? 2.2 + L() * 3 : kind === 3 ? .25 + L() * .5 : 60, spin: L() * 6.28 }); } }
    for (let c = 0; c < m.n; c++) { const a = m.thing(c); if (!a.off || Math.abs(a.v) < 1.5 || c >= 12 || m.what === 2 && c + 1 === m.n) continue; for (let i = 0; i < 2; i++) { if (L() > Math.min(1, Math.abs(a.v) / 14)) continue; const e = L() < .5 ? -1 : 1, q = W.on(a.x + e * 7.8 + (L() - .5) * 2), stone = L() < .4; this.bits.push({ t: m.t, p: VEC.add(VEC.add(q.p, q.r, a.y + e * 7.8 * Math.sin(a.yaw) + (L() - .5) * 2.6), [0, -.3, 0]), v: VEC.add(VEC.add([0, stone ? 1.5 + 3 * L() : .5 + L(), 0], q.d, a.v * .35), q.r, (L() - .5) * 5), low: q.p[1] - .42, kind: stone ? 2 : 0, size: stone ? .03 + .04 * L() : .6 + L() * .9, life: stone ? 60 : 3 + L() * 4, spin: L() * 6.28 }); } }
  }
  half(m, c) { return m.what === 2 && c + 1 === m.n ? .9 : [12.23, 11.38, 12.23][c % 3]; }
  at(t) { const l = this.all; let a = 0, b = l.length - 1; while (a < b) { const m = a + b + 1 >> 1; if (l[m].t <= t) a = m; else b = m - 1; } return l[a]; }
  // Where they touched, along the line.
  spot(m) { const a = m.thing(5); return a.x + 12.23 - a.front; }
  // Where the carriages c and c + 1 press further into each other than their ends are crushed and their couplers give, 0.7 m: half of that, by which each is drawn shorter still.
  pressed(m, c) {
    if (c < 0 || c + 1 >= m.n || m.what === 2 && c + 2 === m.n) return 0; const a = m.thing(c), b = m.thing(c + 1), p = this.half(m, c), q = this.half(m, c + 1); if (Math.abs(a.y + p * a.yaw - b.y + q * b.yaw) > 1.5) return 0;
    return Math.max(0, a.x + p - a.front - (b.x - q + b.back) - .7) / 2;
  }
  // The carriage c of a moment as draw.js wants it: hung on the line where its middle is, then turned, pitched and leant as the sums have it. It is lifted so that its lowest corner lies where its wheels were.
  body(m, c, eye, own) {
    const a = m.thing(c); a.front += this.pressed(m, c); a.back += this.pressed(m, c - 1); const i = 5 - c % 6, [shape, long, t] = CONSIST[i], h = carriage(this.world.way, a.x + long / 2, long, 0, [0, 0, 0]), cy = Math.cos(a.yaw), sy = Math.sin(a.yaw), cp = Math.cos(a.pitch), sp = Math.sin(a.pitch), cr = Math.cos(a.roll), sr = Math.sin(a.roll), mix = (p, x, q, y) => p.map((v, k) => v * x + q[k] * y);
    const d1 = mix(h.d, cy, h.r, sy), r1 = mix(h.r, cy, h.d, -sy), d = mix(d1, cp, h.u, sp), u2 = mix(h.u, cp, d1, -sp), u = mix(u2, cr, r1, sr), r = mix(r1, cr, u2, -sr), low = Math.min(0, -.75 * Math.abs(sr), ...[-1.45, 1.45].flatMap(k => [1.0, 3.8].map(y => y * cr - k * sr))), mid = VEC.add(VEC.add(h.o, h.d, -long / 2), h.r, a.y);
    const M = VEC.add(mid, [0, a.z - low + (Math.abs(a.y) > 1.6 ? Math.max(-1.2, Math.min(0, this.world.ground(mid[0], mid[2]) + .4 - mid[1])) * Math.min(1, (Math.abs(a.y) - 1.6) / 2) : 0), 0]), o = VEC.add(M, d, t ? -long / 2 : long / 2), x = t ? d : d.map(v => -v), z = t ? r : r.map(v => -v);
    return { shape: G.bendable && (a.front > .02 || a.back > .02) ? shape + '_bent' : shape, own, part: MAT.basis(x, u, z, VEC.add(o, eye, -1)), d, r, u, o, bent: t ? [a.back, a.front] : [a.front, a.back], long, bare: this.hard, doors: null };
  }
  bodies(m, eye, inside) { const l = []; for (let c = 5; c >= 0; c--) l.push(this.body(m, c, eye, inside && c === 5)); if (m.what === 1) for (let c = 6; c < 12; c++) l.push(this.body(m, c, eye, false)); return l; }
  car(m, eye) { const a = m.thing(m.n - 1); return car_part(this.world, a.x, a.y, a.yaw, eye, a.back); }
  // What has come off, as numbers for the page's picture: place from the eye, size; colour, sort; how faint, how it is turned.
  dirt(t, eye) {
    const o = []; for (const b of this.bits) { const s = t - b.t; if (s < 0 || s > b.life) continue; let p, size = b.size, fade = 1; if (b.kind === 0) { const k = 1.4, e = (1 - Math.exp(-k * s)) / k; p = [b.p[0] + b.v[0] * e, b.p[1] + b.v[1] * e * .5 + .22 * s, b.p[2] + b.v[2] * e]; size = b.size * (1 + 1.9 * Math.sqrt(s)); fade = .15 * Math.min(1, s * 9) * (1 - s / b.life) ** 1.3; }
      else { const y = b.p[1] + b.v[1] * s - 4.9 * s * s, land = (b.v[1] + Math.sqrt(b.v[1] ** 2 + 19.6 * Math.max(0, b.p[1] - b.low))) / 9.8, e = Math.min(s, land + Math.max(0, 1 - Math.exp(-3 * Math.max(0, s - land))) * .22); p = [b.p[0] + b.v[0] * e, Math.max(y, b.low + b.size * .4), b.p[2] + b.v[2] * e]; if (b.kind === 3) fade = 1 - s / b.life; }
      o.push(p[0] - eye[0], p[1] - eye[1], p[2] - eye[2], size, b.kind, fade, b.spin + (b.kind && b.kind < 3 ? Math.min(s, 1.4) * 14 : s * .2), b.spin * 7 % 1); } return new Float32Array(o);
  }
}
// ---- the crossing ----
// Its car, across the line, nose to the right: along the line, off it, and how far it has been turned.
function car_part(world, x, y, yaw, eye, dent = 0) { const q = world.on(x), c = Math.cos(yaw), s = Math.sin(yaw), side = q.r.map((v, k) => v * c - q.d[k] * s), fore = q.d.map((v, k) => v * c + q.r[k] * s), mid = VEC.add(q.p, q.r, y); return { shape: 'hatch', part: MAT.basis(side.map(v => -v), [0, 1, 0], fore.map(v => -v), VEC.add(VEC.add(VEC.add(mid, side, CAR_LONG / 2), [0, .02, 0]), eye, -1)), dent: [dent, CAR_LONG / 2 + CAR_OFF], long: CAR_LONG }; }
// The road over the rails, its crosses, lamps and arms. The arms are down and the lamps lit, by turns; or, where no trains run, up.
// half: half the road's width; way: how the road runs, if not square to the rails.
function crossing_piles(world, s, half = 4.2, way = null) {
  const q0 = world.on(s), slant = way === null ? 1 : Math.cos(way) * q0.r[0] + Math.sin(way) * q0.r[2], q = way === null || Math.abs(slant) < .45 ? q0 : { ...q0, r: [Math.cos(way) / slant, 0, Math.sin(way) / slant] }, p = new Pile(), arms = new Pile(), up = new Pile(), lamps = [new Pile(), new Pile()], at = (a, o, y) => [q.p[0] + q.d[0] * a + q.r[0] * o, q.p[1] + y, q.p[2] + q.d[2] * a + q.r[2] * o], rails = []; for (let o = -14; o <= 18; o += .1) { const c = at(0, o, 0); if (world.track_near(c[0], c[2]) < .16) rails.push(o); }
  const lines = rails.filter((o, i) => !i || o - rails[i - 1] > .5).map(o => o + .05), first = Math.min(...lines, 0), last = Math.max(...lines, 0), W = half, slab = (a, b, y0, y1, h = 0x7C7A78) => { const n = Math.ceil((b - a) / 3); for (let i = 0; i < n; i++) { const u = a + (b - a) * i / n, v = a + (b - a) * (i + 1) / n, Y = f => y0 + (y1 - y0) * f; p.face(at(-W, u, Y(i / n)), at(W, u, Y(i / n)), at(W, v, Y((i + 1) / n)), at(-W, v, Y((i + 1) / n)), OF.asphalt, h, 0, u, [0, 1, 0]); for (const e of [-W, W]) p.face(at(e, u, Y(i / n)), at(e, v, Y((i + 1) / n)), at(e, v, -.8), at(e, u, -.8), OF.concrete, 0x74726E, 0, 0, q.d.map(k => k * Math.sign(e))); } };
  let from = first - 2.4; const gaps = lines.flatMap(o => [o - .80, o + .80]).sort((a, b) => a - b); for (const g of [...gaps, last + 2.4]) { const e = g === last + 2.4; slab(from, e ? g : g - .06, -.015, -.015, 0x6A6866); from = g + .06; }
  const out = (o, e) => { const c = at(0, o + e * 13, 0); return Math.max(-1.1, Math.min(1.1, world.ground(c[0], c[2]) + .05 - q.p[1])); }, a = first - 2.4, b = last + 2.4; for (const [o, e] of [[a, -1], [b, 1]]) { const y = out(o, e); if (e < 0) slab(o - 13, o, y, -.015); else slab(o, o + 13, -.015, y); }
  for (const e of [-1, 1]) { const o = e < 0 ? a - 1.6 : b + 1.6, g = -.7; for (const k of [-2.6, 2.6]) for (let i = 0; i < 1; i++) { const u = e < 0 ? o - 1.2 : o + 1.2; p.face(at(k - .1, u - 2, .02), at(k + .1, u - 2, .02), at(k + .1, u, .02), at(k - .1, u, .02), OF.paint, 0xD8D8D0, 0, 0, [0, 1, 0]); }
    for (const k of [-1, 1]) { const x = k * (W + .7); p.pipe(at(x, o, g), at(x, o, 3.5), .055, OF.steel, 0x9A9EA0, 10); p.box(...at(x, o, 2.35), q.d[0], q.d[2], .95, .1, .06, OF.paint, 0x141618); const X = (f, t, y0, y1) => p.pipe(at(x + f, o + e * .07, y0), at(x + t, o + e * .07, y1), .062, OF.paint, 0xEFEDE6, 6); X(-.52, .52, 2.85, 3.45); X(-.52, .52, 3.45, 2.85);
      for (const [j, d] of [[0, -.32], [1, .32]]) for (const f of [-1, 1]) { const c = at(x + d, o + f * .06, 2.40); p.pipe(c, at(x + d, o + f * .10, 2.40), .15, OF.paint, 0x0C0D0E, 14); const face = at(x + d, o + f * .11, 2.40), n = q.r.map(v => v * f), i0 = lamps[j].put(face, n, 0, 0, 0xFF1808, OF.lamp); let was = null; for (let i = 0; i <= 14; i++) { const t = i / 14 * 6.283, w = lamps[j].put(at(x + d + .10 * Math.cos(t), o + f * .11, 2.40 + .10 * Math.sin(t)), n, 0, 0, 0xFF1808, OF.lamp); if (was !== null) lamps[j].tri(i0, was, w); was = w; } }
      if (k === e) { p.box(...at(x, o + e * .3, -.6), q.d[0], q.d[2], .5, 1.6, .45, OF.paint, 0xB8BAB4); const arm = (half + .9) / 6; for (let i = 0; i < 12; i++) { const hue = i % 2 ? 0xF0EEE8 : 0xC01C14, f = .2 + i * arm; arms.pipe(at(x - k * f, o + e * .55, .98), at(x - k * (f + arm), o + e * .55, .98), .05, OF.paint, hue, 8); up.pipe(at(x - k * (.2 + f * .12), o + e * .55, .98 + f), at(x - k * (.2 + (f + arm) * .12), o + e * .55, .98 + f + arm), .05, OF.paint, hue, 8); } } } }
  return { road: p, arms, up, lamps };
}
// ---- the picture's part ----
const BIT_V = TOP_ + `
layout(location=0) in vec4 aSpot; layout(location=1) in vec4 aSort; uniform mat4 uView; uniform vec3 uOver, uAcross; out vec2 vP; out vec3 vAt; flat out vec3 vKind; const vec2 C[4] = vec2[4](vec2(-1, -1), vec2(1, -1), vec2(-1, 1), vec2(1, 1));
void main() { vec2 c = C[gl_VertexID]; float a = aSort.z, k = aSort.x; if (k > .5 && k < 2.5) c *= vec2(1., .25 + .75 * abs(cos(a * 1.7 + aSort.w * 5.))); vec2 r = vec2(c.x * cos(a) - c.y * sin(a), c.x * sin(a) + c.y * cos(a)); vP = c; vKind = vec3(k, aSort.y, aSort.w); vAt = aSpot.xyz + (uAcross * r.x + uOver * r.y) * aSpot.w; gl_Position = uView * vec4(vAt, 1.); }`;
const BIT_F = TOP_ + LIGHT_ + `
in vec2 vP; in vec3 vAt; flat in vec3 vKind; out vec4 oOut;
void main() { vec3 sky = sky_light(vec3(0, 1, 0)); float k = vKind.x, a = vKind.y; vec3 c;
  if (k < .5) { float r = length(vP); a *= smoothstep(1., .25, r) * (.55 + .9 * drift(vP * 1.7 + vKind.z * 40.)); c = vec3(.33, .29, .24) * (uSunlight * .32 * shade(vAt, uSun) + sky * .8); if (a < .004) discard; }
  else if (k < 1.5) { if (abs(vP.x) + abs(vP.y) * (.6 + vKind.z) > .9) discard; float g = pow(fract(vKind.z * 37.), 6.); c = mix(vec3(.10, .13, .12), vec3(.55), .3) * (sky + uSunlight * .12) + uSunlight * g * 1.6; a = .85; }
  else if (k < 2.5) { if (abs(vP.x) * (1. + vKind.z * .6) + abs(vP.y) * .5 > .95) discard; c = mix(vec3(.05), vec3(.36, .38, .38), step(.5, vKind.z)) * (uSunlight * .3 * shade(vAt, uSun) + sky * .7); a = 1.; }
  else { float r = length(vP); if (r > 1.) discard; c = vec3(14., 6.5, 1.8) * a; a *= 1. - r * .5; }
  oOut = vec4(hazed(c, vAt), a); }`;
Object.assign(Painter.prototype, {
  // Carriages whose ends can fold: near each end their faces are cut small enough to bend. Made once the page is up, a little at a time.
  bendable(name) {
    const gl = this.gl, S = this.shapes, e = S.index[name], b = S.base, d = S.buffer; if (S.index[name + '_bent']) return; const P = new Int16Array(d.slice(b + e.at[0], b + e.at[0] + e.v * 6)), N = new Int16Array(d.slice(b + e.at[1], b + e.at[1] + e.v * 4)), C = new Uint32Array(d.slice(b + e.at[2], b + e.at[2] + e.v * 4)), T = e.wide === 4 ? Uint32Array : Uint16Array, I = new T(d.slice(b + e.at[3], b + e.at[3] + e.n * e.wide)), M = new Uint8Array(C.buffer);
    const pos = Array.from(P), way = Array.from(N), hue = Array.from(C), solid = [], clear = [], long = name === 'lead' ? 24.46 : 22.76, near = x => Math.min(x, long - x), known = new Map(), X = i => pos[i * 3] * e.step + e.mid[0], far = (i, j) => Math.hypot(pos[i * 3] - pos[j * 3], pos[i * 3 + 1] - pos[j * 3 + 1], pos[i * 3 + 2] - pos[j * 3 + 2]) * e.step;
    const half = (i, j) => { const k = i < j ? i * 4194304 + j : j * 4194304 + i; let m = known.get(k); if (m === undefined) { m = pos.length / 3; for (let q = 0; q < 3; q++) pos.push(Math.round((pos[i * 3 + q] + pos[j * 3 + q]) / 2)); way.push(way[i * 2], way[i * 2 + 1]); hue.push(hue[i]); known.set(k, m); } return m; };
    const stack = []; for (let i = 0; i < I.length; i += 3) { stack.push([I[i], I[i + 1], I[i + 2]]); const m = M[I[i] * 4 + 3], to = m === CLEAR_ || m === 201 || m === 211 ? clear : solid; while (stack.length) { const [p, q, r] = stack.pop(), a = far(p, q), c = far(q, r), f = far(r, p), w = Math.min(near(X(p)), near(X(q)), near(X(r))), most = w < 3 ? .24 : w < 8.4 ? .32 : w < 9.4 ? .8 : 99; if (Math.max(a, c, f) < most) { to.push(p, q, r); continue; } if (a >= c && a >= f) { const m = half(p, q); stack.push([p, m, r], [m, q, r]); } else if (c >= f) { const m = half(q, r); stack.push([p, q, m], [p, m, r]); } else { const m = half(r, p); stack.push([p, q, m], [m, q, r]); } } }
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const put = (i, a, k, t, unit) => { this.load(gl.ARRAY_BUFFER, a); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, k, t, unit, 0, 0); }; put(0, new Int16Array(pos), 3, gl.SHORT, false); put(1, new Int16Array(way), 2, gl.SHORT, true); put(2, new Uint8Array(new Uint32Array(hue).buffer), 4, gl.UNSIGNED_BYTE, false); this.load(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(solid.concat(clear))); gl.bindVertexArray(null);
    S.index[name + '_bent'] = { ...e, vao, solid: solid.length, clear: clear.length, type: gl.UNSIGNED_INT, wide: 4 };
  },
  // Dust, glass, bits and sparks: squares that face the eye, drawn last, furthest first.
  dirt(view, s) {
    const gl = this.gl, a = s.dirt, n = a.length / 8; if (!n) return; this.bit ||= this.program(BIT_V, BIT_F); if (!this.bits_) { this.bits_ = gl.createVertexArray(); this.bits_b = gl.createBuffer(); gl.bindVertexArray(this.bits_); gl.bindBuffer(gl.ARRAY_BUFFER, this.bits_b); for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16); gl.vertexAttribDivisor(i, 1); } }
    const o = Array.from({ length: n }, (_, i) => i), far = i => a[i * 8] ** 2 + a[i * 8 + 1] ** 2 + a[i * 8 + 2] ** 2; o.sort((p, q) => far(q) - far(p)); const b = new Float32Array(a.length); o.forEach((i, k) => b.set(a.subarray(i * 8, i * 8 + 8), k * 8)); const g = this.use(this.bit, view), x = VEC.unit(VEC.cross(s.way, s.over)); gl.uniform3fv(g.u.uAcross, x); gl.uniform3fv(g.u.uOver, VEC.cross(x, s.way)); gl.bindVertexArray(this.bits_); gl.bindBuffer(gl.ARRAY_BUFFER, this.bits_b); gl.bufferData(gl.ARRAY_BUFFER, b, gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
  },
});
