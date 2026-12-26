// The people of the line: who stands where, who gets on and off, and how they are drawn. Eight invented people (people/passengers.cap), each in clothes of many colours and several heights.
// Nobody is ever on the tracks: a place to stand is at least EDGE from the platform's edge, and those who board go in at an open door. Nobody walks through a post, a bench or somebody else.
'use strict';
const PEOPLE_V = TOP_ + `
layout(location=0) in vec4 aPlace; layout(location=1) in vec4 aLook; layout(location=2) in uvec4 aBone; layout(location=3) in vec4 aRgb;
layout(location=4) in vec4 aWhere; layout(location=5) in vec4 aPose; layout(location=6) in vec4 aTint; layout(location=7) in vec4 aMore;   // place beside the eye and heading; two rows of the table, how far between, height; the top's colour and a chance; the other clothes' colour
uniform mat4 uView; uniform sampler2D uBones; out vec3 vAt, vLook, vRest; out vec3 vHue; flat out int vStuff; flat out float vLuck;
mat4x3 bone(uint b, int row) { vec4 x = texelFetch(uBones, ivec2(int(b) * 3, row), 0), y = texelFetch(uBones, ivec2(int(b) * 3 + 1, row), 0), z = texelFetch(uBones, ivec2(int(b) * 3 + 2, row), 0); return transpose(mat3x4(x, y, z)); }
void main() {
  vec3 p = aPlace.xyz / 16000.; float k = float(aBone.z) / 255.; int a = int(aPose.x + .5), b = int(aPose.y + .5); mat4x3 m = (bone(aBone.x, a) * (1. - k) + bone(aBone.y, a) * k) * (1. - aPose.z) + (bone(aBone.x, b) * (1. - k) + bone(aBone.y, b) * k) * aPose.z;
  vec3 q = m * vec4(p, 1.) * aPose.w, n = mat3(m) * aLook.xyz; float c = cos(aWhere.w), s = sin(aWhere.w); mat3 t = mat3(-c, 0., -s, 0., 1., 0., s, 0., -c);                    // they are made facing -x
  vAt = aWhere.xyz + t * q; vLook = t * n; vRest = p; vStuff = int(aBone.w); vLuck = aTint.w; vec3 h = aRgb.rgb; if (vStuff == 27) h = aTint.rgb * mix(.8, 1., dot(h, vec3(.4))); if (vStuff == 28) h = mix(h, aMore.rgb, aMore.w); vHue = h; gl_Position = uView * vec4(vAt, 1.); }`;
const PEOPLE_F = TOP_ + LIGHT_ + `
in vec3 vAt, vLook, vRest; in vec3 vHue; flat in int vStuff; flat in float vLuck; out vec4 oOut;
float cloth(vec3 p) { return drift(p.xy * 9. + p.z * 5. + vLuck * 40.); }
void main() {
  vec3 g = normalize(vLook), e = normalize(-vAt), c = pow(vHue, vec3(2.2)), f0 = vec3(.04), n = g; float rough = .8, open = 1., d = length(vAt); if (dot(g, e) < 0.) { g = normalize(g - e * dot(g, e) * 1.05); n = g; }
  // Less sky reaches the insides of the legs, under the arms and beneath the chin.
  open *= mix(.55, 1., smoothstep(-.9, .5, g.y)) * mix(.72, 1., smoothstep(.0, .9, vRest.y));
  if (vStuff == 29) {
    // Skin: light goes in and comes out redder, so that the edge of a shadow is warm and never hard.
    float nl = dot(n, uSun), s = shade(vAt, g); vec3 soft = clamp((vec3(nl) + vec3(.34, .16, .10)) / (1. + vec3(.34, .16, .10)), 0., 1.); float mott = drift(vRest.xy * 60. + vRest.z * 40.); c *= .92 + .16 * mott; vec3 o = seen(vAt, n, g, c, .46 + .1 * mott, vec3(.028), open);
    vec2 lid = under(vAt); o += c * uSunlight * max(soft - max(nl, 0.), 0.) * s * (1. - lid.x); oOut = vec4(hazed(o, vAt), 1.); return; }
  if (vStuff == 27 || vStuff == 28) {
    // Cloth: its weave from close to, its creases, and the pale edge of threads seen aslant.
    float far = 1. - smoothstep(2., 9., d), z = cloth(vRest), z2 = cloth(vRest + vec3(.013, 0., .009)), z3 = cloth(vRest + vec3(0., .016, 0.)); n = normalize(n + vec3(z - z2, z - z3, z - z2) * (vStuff == 28 ? 1.5 : 1.1)); c *= .84 + .3 * z; if (vStuff == 28) c *= 1. + .18 * far * (chance(floor(vRest.xy * 900.)) - .5); c += c * pow(1. - max(dot(n, e), 0.), 3.) * .5; rough = .88; }
  else if (vStuff == 30) { vec3 t = normalize(vec3(.15, -1., .1) - g * dot(g, vec3(.15, -1., .1))); float z = lumps(vec2(atan(vRest.z, vRest.x + .02) * 34., vRest.y * 9.)); c *= .55 + .8 * z; vec3 h = normalize(uSun + e); float th = dot(t, h) + (z - .5) * .3; vec3 o = seen(vAt, g, g, c, .7, vec3(.03), open * .8); o += (c * 1.4 + .02) * uSunlight * pow(max(1. - th * th, 0.), 24.) * max(dot(g, uSun) * .7 + .3, 0.) * shade(vAt, g) * .35 * (1. - under(vAt).x); oOut = vec4(hazed(o, vAt), 1.); return; }
  else if (vStuff == 31) { rough = .45; }
  else if (vStuff == 32) {
    // The eye: a dark middle, a ring of colour with a darker rim, and white that greys towards the lids.
    vec2 q = (vHue.rg * 255. - 128.) / 10.; float r = length(q), z = lumps(vec2(atan(q.y, q.x) * 7., r * 1.5)); vec3 iris = mix(mix(vec3(.10, .045, .018), vec3(.17, .10, .045), step(.45, vLuck)), vec3(.13, .19, .22), step(.72, vLuck)) * (.7 + .7 * z); iris *= mix(1., .35, smoothstep(4.6, 5.9, r)); c = mix(vec3(.004), iris, smoothstep(1.7, 2.1, r)); c = mix(c, vec3(.56, .52, .48) * (1. - .05 * max(r - 6., 0.)), smoothstep(5.7, 6.2, r)); rough = .07; open *= .75; }
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, open), vAt), 1.); }`;
const TOPS = [0x23324F, 0xE9E6DF, 0x7A2A2C, 0x2F4A3C, 0x9AA3AA, 0x1E1F22, 0xC9A66B, 0x5C7FA3, 0xD8CFC0, 0x6B4E71, 0xB5583C, 0x3E5C76, 0xF2EFE8, 0x4B4F54, 0x8C9A6B, 0xC77D8E], BELOW = [0x1E2532, 0x2B3A55, 0x6E6350, 0x24262A, 0x4A4F57, 0x3A4C68, 0x8B7D63, 0x30343A];
// Rows of seats in a carriage: metres to the first row, how many rows, and which way they face, 1 towards the carriage's far end.
const SEATS = { lead: [[5.705, 4, 1], [8.865, 5, -1], [14.615, 5, 1], [18.565, 4, -1]], middle: [[3.645, 4, 1], [6.805, 5, -1], [12.795, 5, 1], [16.745, 3, -1]] }, SIT_ = 14;
const EDGE = 1.15, APART = .72, STRIDE_ = 1.36, WALK_ = 6, tint_ = h => [h >> 16 & 255, h >> 8 & 255, h & 255].map(v => v / 255);

class People {
  static async open(bytes) { return new People(await unpack(bytes)); }
  constructor(f) { this.f = f; this.i = f.index; this.at = []; this.riders = []; }
  // Where each of them stands, once and for all, from a chance that is the same every time.
  settle(world, stops) {
    this.world = world; this.stops = stops; let seed = 20261226; const luck = () => { seed = Math.imul(seed ^ seed >>> 15, seed | 1); seed ^= seed + Math.imul(seed ^ seed >>> 7, seed | 61); return ((seed ^ seed >>> 14) >>> 0) / 4294967296; }; this.luck = luck;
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
    for (const kind of ['lead', 'middle']) { const l = this.riders[kind] = [], X = kind === 'lead' ? [3.62, 13.32, 23.02] : [1.44, 11.38, 21.32]; for (let v = 0; v < 6; v++) { const r = []; for (const x of X) { if (kind === 'lead' && x < 5) continue; const n = 1 + (luck() * 3 | 0), seats = [[-.42, -.55], [.42, .55], [.40, -.5], [-.40, .5]]; for (let k = 0; k < n; k++) { const [a, b] = seats[(k + v) % 4]; const p = this.body(luck, [x + a, 1.19, b], 0); p.turn = luck() * 6.28; if (luck() < .45) p.pose = 5; else if (luck() < .5) p.pose = 3; r.push(p); } }
      // And sitting, somewhat more than a third of the seats taken. The rows are where the carriage's shape has them; the last pair at an end of the short carriage is left empty.
      for (const [x0, n, face] of SEATS[kind]) for (let i = 0; i < n; i++) for (const b of [-1.20, -.75, .75, 1.20]) { if (luck() > .38) continue; const p = this.body(luck, [x0 + i * .79 - face * .10, 1.185, b], 0); p.turn = face > 0 ? 0 : Math.PI; p.pose = SIT_ + (luck() * 3 | 0); p.tall = .93 + luck() * .07; r.push(p); }
      l.push(r); } }
  }
  own_(near, key, p) { return (near.get(key(p.p[0], p.p[2])) || []).find(q => q[0] === p.p[0] && q[1] === p.p[2]); }
  body(luck, p, turn) { const u = luck(), who = luck() * 8 | 0; return { p, turn, who, pose: u < .5 ? u * 6 | 0 : u < .74 ? 3 : u < .88 ? 4 : 5, tall: .915 + luck() * .12, tint: [...tint_(TOPS[luck() * TOPS.length | 0]), luck()], more: [...tint_(BELOW[luck() * BELOW.length | 0]), luck() < .7 ? 1 : 0] }; }
  begin() { for (const p of this.at) p.gone = false; }
  // Everybody in sight of the eye: aboard: whether the carriage the eye is in counts; seconds; the stop where our doors stand open and for how long, or null; the trains, whose riders go with them.
  seen(eye, t, open, trains, aboard = true) {
    const l = []; for (const p of this.at) {
      const d = Math.hypot(p.p[0] - eye[0], p.p[2] - eye[2]); if (d > 420) continue; if (p.gone) continue; let at = p.p, turn = p.turn + .1 * Math.sin(t * .23 + p.tint[3] * 60), a = p.pose, b = a < 3 ? (a + 1) % 3 : a, k = a < 3 ? .5 + .5 * Math.sin(t * .31 + p.tint[3] * 90) : 0;
      if (p.trip && open && open.stop === p.trip.stop && open.t > p.trip.go) { const g = p.trip, v = 1.3, run = (open.t - g.go) * v, w = run - g.far; if (w > 1.75) { p.gone = true; continue; } const from = w < 0 ? [p.p[0], p.p[2]] : g.wait, to = w < 0 ? g.wait : g.to, f = w < 0 ? run / g.far : w / 1.75; at = [from[0] + (to[0] - from[0]) * f, w < 0 ? p.p[1] : p.p[1] + (g.y - p.p[1]) * Math.min(1, f * 1.4), from[1] + (to[1] - from[1]) * f]; const want = Math.atan2(to[1] - from[1], to[0] - from[0]); let da = (want - p.turn) % 6.2832; if (da > Math.PI) da -= 6.2832; if (da < -Math.PI) da += 6.2832; turn = w < 0 ? p.turn + da * Math.min(1, run / .7) : want; const s = run / (STRIDE_ * p.tall) * 8, i = Math.floor(s); a = WALK_ + i % 8; b = WALK_ + (i + 1) % 8; k = s - i; }
      l.push([p, [at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]], turn, a, b, k, d]); }
    let n = 0; for (const c of trains) { if (c.bare || !/lead|middle/.test(c.shape)) continue; if (!aboard && c.own) { n++; continue; } const kind = /lead/.test(c.shape) ? 'lead' : 'middle', m = c.part; n++; if (Math.hypot(m[12], m[14]) > 160) continue; const sway = Math.sin(t * 1.9 + n) * .01, head = Math.atan2(m[2], m[0]); for (const p of this.riders[kind][n % 6]) { const [x, y, z] = p.p; l.push([p, [0, 1, 2].map(i => m[i] * x + m[4 + i] * y + m[8 + i] * z + m[12 + i]), p.turn + head + sway, p.pose, p.pose, 0, 0]); const q = l[l.length - 1]; q[6] = Math.hypot(...q[1]); } } return l; }
}
// ---- drawing them ----
Object.assign(Painter.prototype, {
  people(folk) {
    const gl = this.gl, F = folk.f, i = F.index, rows = i.people.length * i.poses.length, t = this.bones_ = gl.createTexture(); this.folk = folk; this.man = this.program(PEOPLE_V, PEOPLE_F); this.man0 = this.program(PEOPLE_V, NONE_F); this.poses_ = i.poses.length;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, 39, rows); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 39, rows, gl.RGBA, gl.FLOAT, new Float32Array(F.buffer.slice(F.base + i.bones, F.base + i.bones + rows * 39 * 16))); this.tune(gl.TEXTURE_2D, gl.NEAREST, gl.CLAMP_TO_EDGE, false); gl.bindTexture(gl.TEXTURE_2D, null); this.crowd_ = gl.createBuffer();
    this.men = i.people.map(p => p.sizes.map(e => { const v = gl.createVertexArray(); gl.bindVertexArray(v); const put = (k, o, size) => this.load(gl.ARRAY_BUFFER, new Uint8Array(F.buffer, F.base + o, e.v * size)); put(0, e.at[0], 8); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.SHORT, false, 0, 0); put(1, e.at[1], 4); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 0, 0); put(2, e.at[2], 4); gl.enableVertexAttribArray(2); gl.vertexAttribIPointer(2, 4, gl.UNSIGNED_BYTE, 0, 0); put(3, e.at[3], 4); gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.UNSIGNED_BYTE, true, 0, 0);
      this.load(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(F.buffer.slice(F.base + e.at[4], F.base + e.at[4] + e.n * 2))); for (const k of [4, 5, 6, 7]) { gl.enableVertexAttribArray(k); gl.vertexAttribDivisor(k, 1); } gl.bindVertexArray(null); return { v, n: e.n }; }));
  },
  // Sorted once a picture by who they are and how near; every view then draws the same lists.
  gather(list) { const [near, mid] = this.small ? [4, 16] : [8, 30], sets = new Map(); for (const q of list || []) { const k = q[0].who * 3 + (q[6] > mid ? 2 : q[6] > near ? 1 : 0); (sets.get(k) || sets.set(k, []).get(k)).push(q); } const o = [], a = []; for (const [k, l] of sets) { o.push({ k, first: a.length / 16, n: l.length, far: k % 3 }); for (const [p, at, turn, x, y, m] of l) a.push(...at, turn, p.who * this.poses_ + x, p.who * this.poses_ + y, m, p.tall, ...p.tint, ...p.more); } this.folk_ = o; const gl = this.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.crowd_); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.DYNAMIC_DRAW); },
  folks(g, view, dark) { if (!this.folk_ || !this.folk_.length) return; const gl = this.gl; this.use(g, view); gl.activeTexture(gl.TEXTURE0 + 13); gl.bindTexture(gl.TEXTURE_2D, this.bones_); gl.uniform1i(g.u.uBones, 13); gl.activeTexture(gl.TEXTURE0); for (const s of this.folk_) { const e = this.men[s.k / 3 | 0][dark > 0 ? 2 : s.far]; gl.bindVertexArray(e.v); gl.bindBuffer(gl.ARRAY_BUFFER, this.crowd_); for (let i = 0; i < 4; i++) gl.vertexAttribPointer(4 + i, 4, gl.FLOAT, false, 64, s.first * 64 + i * 16); gl.drawElementsInstanced(gl.TRIANGLES, e.n, gl.UNSIGNED_SHORT, 0, s.n); } gl.bindVertexArray(null); },
});
