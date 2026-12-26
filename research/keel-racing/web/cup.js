// Keel racing, the page: brings everything in, runs a race that was worked out beforehand, and draws it.
'use strict';
const $ = id => document.getElementById(id);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), ease = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const SUN = V.one([-.465, .836, -.291]);
const split = u => { let i = 0; while (u[i] !== 10) i++; return [JSON.parse(new TextDecoder().decode(u.subarray(0, i))), u.subarray(i + 1)]; };
let got = 0;
const SIZE = 40.6e6;
async function get(name) {
  const r = await fetch(name);
  if (!r.ok) throw Error(name + ' did not load');
  const all = [], q = r.body.getReader();
  for (; ;) {
    const { done, value } = await q.read();
    if (done) break;
    all.push(value); got += value.length;
    $('wait').textContent = 'Walking to the barrier, ' + Math.min(99, Math.round(got / SIZE * 100)) + '%';
  }
  const o = new Uint8Array(all.reduce((s, a) => s + a.length, 0));
  let i = 0;
  for (const a of all) { o.set(a, i); i += a.length; }
  return split(o);
}

async function begin() {
  const canvas = $('course'), gl = canvas.getContext('webgl2', { antialias: true, alpha: false, preserveDrawingBuffer: !!window.STILL });
  if (!gl) throw Error('This page needs WebGL 2, which this browser does not offer.');
  const small = Math.min(screen.width, screen.height) < 700;
  const [[C, cb], [races, rb], [fans, fb], ...rest] = await Promise.all(['course.bin', 'races.bin', 'fans.bin', 'horse0.bin', 'horse1.bin', 'horse2.bin', ...FIELD.map((_, i) => 'rider_' + i + '.bin')].map(get));
  $('wait').textContent = 'Last one going in';
  await new Promise(r => setTimeout(r, 30));
  const f32 = n => new Float32Array(cb.slice(C[n][0], C[n][0] + C[n][1]).buffer);
  const part = (b, n) => b.subarray(C[n][0], C[n][0] + C[n][1]);
  const P = {
    ground: program(gl, GROUND_VS, GROUND_FS), solid: program(gl, SOLID_VS, SOLID_FS), solidDark: program(gl, SOLID_VS, DARK_FS),
    horse: program(gl, HORSE_VS, HORSE_FS), horseDark: program(gl, HORSE_VS, HORSE_DARK), rider: program(gl, RIDER_VS, RIDER_FS), riderDark: program(gl, RIDER_VS, DARK_FS),
    fan: program(gl, FAN_VS, FAN_FS), fanDark: program(gl, FAN_VS, DARK_FS), bake: program(gl, FAN_VS, BAKE_FS), card: program(gl, CARD_VS, CARD_FS),
    cardDark: program(gl, CARD_VS, 'in vec2 U;flat in float skip;uniform sampler2D look;void main(){if(texture(look,U).a<.42)discard;}'),
    tree: program(gl, TREE_VS, TREE_FS), treeDark: program(gl, TREE_VS, TREE_DARK), blade: program(gl, BLADE_VS, BLADE_FS), clod: program(gl, CLOD_VS, CLOD_FS), sky: program(gl, SKY_VS, SKY_FS)
  };
  const FL = gl.FLOAT, B = gl.BYTE, U8 = gl.UNSIGNED_BYTE, S = gl.SHORT, A = gl.ARRAY_BUFFER, E = gl.ELEMENT_ARRAY_BUFFER;
  const made = fill => { const a = gl.createVertexArray(); gl.bindVertexArray(a); const o = fill() || {}; gl.bindVertexArray(null); return { a, ...o }; };

  // ---- what stands still ----
  const ground = made(() => { const g = f32('ground'); buffer(gl, g); feed(gl, [['pos', 4, FL, false, 0], ['uv', 1, FL, false, 16]], 20); return { n: g.length / 5 }; });
  const solid = n => made(() => { buffer(gl, part(cb, n)); feed(gl, [['pos', 3, FL, false, 0], ['nor', 4, B, true, 12], ['col', 4, U8, true, 16], ['uv', 2, S, false, 20]], 24); buffer(gl, part(cb, n + '_i'), E); return { n: C[n + '_i'][1] / 4 }; });
  const near = solid('near'), far = solid('far'), stalls = solid('gates');
  const square = made(() => { buffer(gl, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); feed(gl, [['pos', 2, FL, false, 0]], 8); });

  // One tree twelve metres high: a trunk, and sprays of leaves on a few round heads. Trees stand in many sizes, each turned its own way.
  const treeMesh = many => {
    const o = []; let seed = 7;
    const r = () => (seed = seed * 48271 % 2147483647) / 2147483647;
    const put = (p, n, u, l) => o.push(...p, ...n, l, ...u);
    const limb = (a, b, w0, w1) => {
      const d = V.one(V.less(b, a)), x = V.one(V.cross(d, [.3, .1, 1])), y = V.cross(d, x);
      for (let i = 0; i < 6; i++) {
        const c = k => { const t = k / 6 * 6.2832; return V.plus(x.map(v => v * Math.cos(t)), y, Math.sin(t)); }, p = c(i), q = c(i + 1);
        for (const [e, s] of [[a, p], [a, q], [b, p], [a, q], [b, q], [b, p]]) put(V.plus(e, s, e === a ? w0 : w1), s, [0, 0], 0);
      }
    };
    limb([0, 0, 0], [.1, 4.2, 0], .30, .20);
    const heads = [[0, 8.6, 0, 3.0], [1.9, 6.9, .8, 2.4], [-1.8, 6.6, .9, 2.3], [.3, 6.4, -2.0, 2.4], [-.9, 9.6, -.7, 2.0], [1.0, 9.4, .6, 2.0], [-.3, 5.4, 1.9, 1.9]];
    for (const h of heads) limb([.1, 3.8, 0], h, .14, .04);
    for (let i = 0; i < many; i++) {
      const h = heads[i % 7], a = r() * 6.2832, z = r() * 2 - 1, q = Math.sqrt(1 - z * z), n = [q * Math.cos(a), z, q * Math.sin(a)], k = .55 + .45 * Math.sqrt(r()), c = [h[0] + n[0] * h[3] * k, h[1] + n[1] * h[3] * k * .8, h[2] + n[2] * h[3] * k];
      const w = V.one([r() - .5, r() - .5, r() - .5]), x = V.one(V.cross(w, n)), y = V.cross(V.one(V.plus(n, w, .6)), x), s = (many > 200 ? .85 : 1.5) * (.8 + .5 * r());
      const at = (u, v) => V.plus(V.plus(c, x, (u * 2 - 1) * s), y, (v * 2 - 1) * s);
      for (const [u, v] of [[0, 0], [1, 0], [0, 1], [1, 0], [1, 1], [0, 1]]) put(at(u, v), n, [u, v], 1);
    }
    return new Float32Array(o);
  };
  const T = f32('trees'), closeT = [], farT = [], path = f32('path');
  const PATHS = path.length / 2;
  for (let i = 0; i < T.length; i += 3) {
    let d = 1e9;
    for (let k = 0; k < path.length; k += 16) d = Math.min(d, Math.hypot(path[k] - T[i], path[k + 1] - T[i + 1]));
    (d < 90 ? closeT : farT).push(T[i], 0, T[i + 1], T[i + 2]);
  }
  // Trees are kept in squares, so that those out of sight need not be drawn.
  const grove = (many, list, side) => {
    const m = treeMesh(many), shape = buffer(gl, m), o = new Map();
    for (let i = 0; i < list.length; i += 4) { const k = Math.floor(list[i] / side) + ',' + Math.floor(list[i + 2] / side); (o.get(k) || o.set(k, []).get(k)).push(...list.slice(i, i + 4)); }
    return [...o].map(([k, l]) => ({ mid: k.split(',').map(x => (+x + .5) * side), r: side * .75 + 12, ...made(() => { gl.bindBuffer(A, shape); feed(gl, [['pos', 3, FL, false, 0], ['nor', 4, FL, false, 12], ['uv', 2, FL, false, 28]], 36); buffer(gl, new Float32Array(l)); feed(gl, [['inst', 4, FL, false, 0]], 16, true); return { n: m.length / 9, m: l.length / 4 }; }) }));
  };
  const groves = [...grove(small ? 220 : 380, closeT, 200), ...grove(small ? 36 : 70, farT, 400)];

  // ---- horses and jockeys ----
  const both = b => [buffer(gl, b), (gl.bindVertexArray(null), buffer(gl, b, E))];
  const builds = rest.slice(0, 3).map(([e, b]) => {
    const [va, ea] = both(b);
    for (const g of Object.values(e)) for (const m of g.m) m.a = made(() => { gl.bindBuffer(A, va); feed(gl, [['pos', 3, S, false, m.at], ['move', 3, S, false, m.at + 6], ['nor', 2, B, true, m.at + 12], ['col', 4, U8, true, m.at + 14], ['uv', 2, U8, true, m.at + 18]], 20); gl.bindBuffer(E, ea); }).a;
    const d = new DataView(b.buffer, b.byteOffset);
    e.nose = 0;
    for (let i = 0; i < e.race.m[0].v; i++) e.nose = Math.max(e.nose, -d.getInt16(i * 20, true) / 8000);
    return e;
  });
  builds[1].off = builds[2].off = builds[0].off;
  const riders = rest.slice(3).map(([e, b]) => {
    const [va, ea] = both(b);
    const d = new DataView(b.buffer, b.byteOffset), at = e.poses[0][2];
    let n = 0; const h = [0, 0, 0];
    for (let i = 0; i < e.v; i++) if (b[e.c + i * 4] === 8) { n++; for (let k = 0; k < 3; k++) h[k] += d.getInt16(at + i * 8 + k * 2, true) / 8000; }
    e.eyes = h.map(x => x / Math.max(n, 1));
    e.a = made(() => { gl.bindBuffer(A, va); feed(gl, [['col', 4, U8, true, e.c]], 4); gl.bindBuffer(E, ea); }).a;
    e.va = va;
    return e;
  });

  // ---- the crowd ----
  const fan = made(() => 0), [fv, fe] = both(fb), cells = [64, Math.ceil(fans.length * 56 / 64), fans.length], cw = small ? 32 : 48, ch = cw * 2;
  const fanAt = (i, pose) => { const f = fans[i]; gl.bindVertexArray(fan.a); gl.bindBuffer(A, fv); feed(gl, [['pos', 3, S, false, f.poses[pose]], ['nor', 2, B, true, f.poses[pose] + 6]], 8); feed(gl, [['col', 4, U8, true, f.c]], 4); gl.bindBuffer(E, fe); return f; };
  const look = [0, 1].map(() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 4, gl.RGBA8, cw * cells[0], ch * cells[1]); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return t; });
  {
    const f = gl.createFramebuffer(), z = gl.createRenderbuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.bindRenderbuffer(gl.RENDERBUFFER, z); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, cw * cells[0], ch * cells[1]);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, z);
    look.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0));
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]); gl.clearColor(0, 0, 0, 0); gl.enable(gl.DEPTH_TEST);
    gl.viewport(0, 0, cw * cells[0], ch * cells[1]); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.useProgram(P.bake.p);
    gl.uniformMatrix4fv(P.bake.u.view, false, new Float32Array([1 / .575, 0, 0, 0, 0, 1 / 1.15, 0, 0, 0, 0, -.33, 0, 0, .12 / 1.15 - 1, 0, 1]));
    for (let i = 0; i < fans.length; i++) for (let p = 0; p < 7; p++) {
      const e = fanAt(i, p);
      for (let d = 0; d < 8; d++) {
        const a = d * Math.PI / 4, t = [-Math.sin(a), Math.cos(a)], cell = i * 56 + p * 8 + d;
        // rows are: along the card, up, and towards whoever looks
        gl.uniformMatrix4fv(P.bake.u.model, false, new Float32Array([-t[1], 0, t[0], 0, 0, 1, 0, 0, t[0], 0, t[1], 0, 0, 0, 0, 1]));
        gl.viewport(cell % 64 * cw, (cell / 64 | 0) * ch, cw, ch);
        gl.drawElements(gl.TRIANGLES, e.f, gl.UNSIGNED_SHORT, e.t);
      }
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.deleteRenderbuffer(z);
    for (const t of look) { gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D); }
  }
  const W = f32('crowd'), people = W.length / 4, worn = new Float32Array(people * 4);
  { let s = 11; const r = () => (s = s * 48271 % 2147483647) / 2147483647; for (let i = 0; i < people; i++) { const who = Math.min(fans.length - 1, r() * fans.length | 0); worn.set([r(), (who + .5) / fans.length, r(), (fans[who].woman ? .5 : 0) + .49 * r()], i * 4); } }
  const crowd = made(() => { buffer(gl, new Float32Array([-.5, 0, .5, 0, -.5, 1, .5, 1])); feed(gl, [['pos', 2, FL, false, 0]], 8); buffer(gl, W); feed(gl, [['inst', 4, FL, false, 0]], 16, true); buffer(gl, worn); feed(gl, [['inst1', 4, FL, false, 0]], 16, true); });
  const squares = new Map();
  for (let i = 0; i < people; i++) { const k = Math.floor(W[i * 4] / 8) + ',' + Math.floor(W[i * 4 + 2] / 8); (squares.get(k) || squares.set(k, []).get(k)).push(i); }

  // ---- numbers on the cloths, and the big screens ----
  const drawn = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d'); };
  const picture = (g, wrap) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, U8, g.canvas); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.generateMipmap(gl.TEXTURE_2D); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return t; };
  const dg = drawn(768, 512); dg.fillStyle = '#000'; dg.fillRect(0, 0, 768, 512); dg.fillStyle = '#fff'; dg.font = '700 116px "Arial Narrow",Arial,sans-serif'; dg.textAlign = 'center'; dg.textBaseline = 'middle';
  for (let i = 0; i < 24; i++) dg.fillText(i + 1, i % 6 * 128 + 64, (i / 6 | 0) * 128 + 70, 116);
  const digits = picture(dg), board = drawn(512, 288); let screenT = picture(board), shown = '';

  // ---- the way round, and where every horse is at any moment ----
  const along = s => {
    const x = clamp((s + C.behind) / C.step, 1, PATHS - 3), i = Math.floor(x), t = x - i, k = j => [path[2 * (i + j)], path[2 * (i + j) + 1]];
    const [a, b, c, d] = [k(-1), k(0), k(1), k(2)], w = [(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6], v = [-((1 - t) ** 2) / 2, (3 * t * t - 4 * t) / 2, (-3 * t * t + 2 * t + 1) / 2, t * t / 2], q = [1 - t, 3 * t - 2, 1 - 3 * t, t];
    const m = (w, o) => w[0] * a[o] + w[1] * b[o] + w[2] * c[o] + w[3] * d[o], p = [m(w, 0), m(w, 1)], u = [m(v, 0), m(v, 1)], z = [m(q, 0), m(q, 1)], l = Math.hypot(...u) || 1;
    return { p, u: [u[0] / l, u[1] / l], r: [-u[1] / l, u[0] / l], bend: (u[0] * z[1] - u[1] * z[0]) / l ** 3 };
  };
  const spot = (s, d, y = 0) => { const a = along(s); return [a.p[0] + a.r[0] * d, y, a.p[1] + a.r[1] * d]; };
  let race = null, day = 0;
  const load = n => { day = n; const e = races[n]; race = { ...e, q: new Uint16Array(rb.slice(e.at, e.at + e.n * 240).buffer), place: Object.fromEntries(e.home.map((h, i) => [h[0], i])) }; };
  const row = (h, t) => {
    const x = clamp(t / .2, 0, race.n - 1.001), i = Math.floor(x), k = x - i, w = [(1 - k) ** 3 / 6, (3 * k ** 3 - 6 * k * k + 4) / 6, (-3 * k ** 3 + 3 * k * k + 3 * k + 1) / 6, k ** 3 / 6], o = [0, 0, 0, 0, 0];
    for (let j = 0; j < 4; j++) { const a = clamp(i + j - 1, 0, race.n - 1) * 120 + h * 5; for (let n = 0; n < 5; n++) o[n] += w[j] * race.q[a + n]; }
    return { s: o[0] / 16, d: o[1] / 100, v: o[2] / 100, push: o[3] / 1000, e: o[4] / 1000 };
  };
  const first = along(0), STALLS = M.axes([-first.u[0], 0, -first.u[1]], [0, 1, 0], [-first.r[0], 0, -first.r[1]], [first.p[0], 0, first.p[1]]);
  const horses = FIELD.map((f, i) => ({ i, f, b: builds[i % 3], w: riders[i], coat: coatOf(i), off: i * .618 % 1, silk: linear(f.silk), mark: linear(f.mark), sleeve: linear(f.sleeve), cap: linear(f.cap), hard: 0 }));
  const seat = (m, t, n) => { const a = m[t[0]].seat, b = m[t[1]].seat; return [0, 1, 2].map(k => (a[n * 3 + k] + (b[n * 3 + k] - a[n * 3 + k]) * t[2]) / 1000); };
  const place = (h, t) => {
    Object.assign(h, row(h.i, Math.max(t, 0)));
    const next = row(h.i, Math.max(t, 0) + .3), a = along(h.s - h.b.nose), g = h.s < .02 ? 'stand' : h.v < 12.5 && t < 15 ? 'off' : 'race', gait = h.b[g], n = gait.m.length;
    const side = clamp((next.d - h.d) / .3 / Math.max(h.v, 4), -.12, .12), u = V.one([a.u[0] + a.r[0] * side, 0, a.u[1] + a.r[1] * side]);
    const x = g === 'stand' ? 0 : ((h.s / (gait.stride / 1000) + h.off * (g === 'off' ? 0 : 1)) % 1) * n, i = Math.floor(x) % n;
    h.gait = gait; h.g = g; h.phase = i; h.part = x - Math.floor(x); h.turn = x / n;
    let bend = 0; for (let k = -2; k < 3; k++) bend += along(h.s - 2 + k * 9).bend / 5;
    const lean = -Math.atan(h.v * h.v * bend / 9.8), left = [u[2], 0, -u[0]], up = [-left[0] * Math.sin(-lean), Math.cos(lean), -left[2] * Math.sin(-lean)], z = V.cross(V.one(u.map(k => -k)), up);
    h.at = [a.p[0] + a.r[0] * h.d, 0, a.p[1] + a.r[1] * h.d]; h.u = u;
    h.m = M.axes(u.map(k => -k), up, V.one(z), h.at);
    const T = 3200 - h.s, hard = T > 0 && T < 900 ? ease(.80, .97, h.push) : 0;
    h.hard = t < h.was || t - h.was > 1 || h.was === undefined ? hard : h.hard + (hard - h.hard) * (1 - Math.exp(-(t - h.was) * 1.6)); h.was = t;
    h.wind = clamp(h.v / 16, 0, 1.15);
    // the jockey: which poses, and how far the saddle is from where they were made
    if (g === 'stand') { h.poses = [16, 16, 16, 16]; h.mix = [1, 0, 0, 0]; h.shift = [0, 0, 0]; }
    else {
      const p = h.turn * 8, j = Math.floor(p) % 8, k = p - Math.floor(p), q = (j + 1) % 8, r = h.b.race.m, now = seat(gait.m, [i, (i + 1) % n, h.part], 0), then = seat(r, [j * 3, q * 3, k], 0);
      h.poses = [j, q, j + 8, q + 8]; h.mix = [(1 - k) * (1 - h.hard), k * (1 - h.hard), (1 - k) * h.hard, k * h.hard]; h.shift = V.less(now, then);
    }
    h.rm = new Float32Array(h.m); const o = M.put(h.m, h.shift); h.rm[12] = o[0]; h.rm[13] = o[1]; h.rm[14] = o[2];
  };

  // ---- turf in the air ----
  const CLODS = small ? 160 : 420, clods = Array.from({ length: CLODS }, () => ({ t: 9 })), clodData = new Float32Array(CLODS * 4), clodB = gl.createBuffer(); let turnOf = 0;
  const clodA = made(() => { buffer(gl, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); feed(gl, [['pos', 2, FL, false, 0]], 8); gl.bindBuffer(A, clodB); gl.bufferData(A, clodData, gl.DYNAMIC_DRAW); feed(gl, [['inst', 4, FL, false, 0]], 16, true); });
  const throwUp = (h, dt) => {
    if (h.v < 8 || dt <= 0) return;
    let n = h.v / 17 * dt * 15; n = Math.floor(n + Math.random());
    while (n--) { const c = clods[turnOf = (turnOf + 1) % CLODS], b = h.v * (.12 + .5 * Math.random()), r = () => Math.random() - .5; c.t = 0; c.p = M.put(h.m, [.7 + r() * 1.2, .06, r() * .5]); c.v = [h.u[0] * b + r() * 2.2, 1.6 + Math.random() * 3.0, h.u[2] * b + r() * 2.2]; c.w = Math.floor(Math.random() * 40) + .12 + .5 * Math.random() ** 2; }
  };

  // ---- where it is watched from ----
  const cam = { eye: [0, 5, 0], to: [0, 0, 0], high: .6, turn: 0, up: 0, away: 1 }; let time = -7, speed = 1, playing = true, view = 'cover', watch = -1, order = horses.slice();
  const lens = (eye, to, wide) => clamp(2 * Math.atan(wide / 2 / Math.max(V.far(eye, to), 1)), .012, 1.1);
  const orbit = (s, d, y, turn, up, r, high) => { const a = along(s), c = [a.p[0] + a.r[0] * d, y, a.p[1] + a.r[1] * d], t = turn + cam.turn, e = clamp(up + cam.up, .01, 1.5), q = r * cam.away, x = [a.u[0] * Math.cos(t) - a.r[0] * Math.sin(t), a.u[1] * Math.cos(t) - a.r[1] * Math.sin(t)]; return { eye: [c[0] + x[0] * Math.cos(e) * q, Math.max(.35, c[1] + Math.sin(e) * q), c[2] + x[1] * Math.cos(e) * q], to: c, high }; };
  const back = (a, o, y) => spot(C.before - a, o, y);
  const shots = {
    beside(F) { return orbit(F.s, F.d, 1.35, 1.75, .07, 14, .62); },
    behind(F) { return orbit(F.back, F.d, 1.5, 2.95, .20, 15, .62); },
    front(F) { return orbit(F.s + 2, F.d, 1.5, -.16, .055, 19, .42); },
    above(F) { return orbit(F.mid, F.d + 2, 0, 1.9, .62, 62, .62); },
    jockey(F) {
      const h = F.h, e = h.w.eyes, eye = M.put(h.rm, [e[0] - .13, e[1] + .11, 0]), n = -.30 + cam.up * -.7, t = -cam.turn, c = Math.cos(t), s = Math.sin(t), u = [h.u[0] * c - h.u[2] * s, 0, h.u[2] * c + h.u[0] * s];
      return { eye, to: V.plus(V.plus(eye, u, 10), [0, 1, 0], n * 10), high: 1.2 };
    },
    post(F) { const eye = spot(C.distance + 6.5, -7.5, 2.4), p = spot(clamp(F.s < C.before + 500 ? F.s : Math.max(F.s, C.distance - 260), F.s < C.before + 500 ? C.before - 260 : 0, F.s < C.before + 500 ? C.before - 2 : C.distance - 2), 3, 1.1); return { eye, to: p, high: clamp(lens(eye, p, 16) / cam.away ** -1, .1, .75) }; },
    stand(F) { const eye = back(48, 104, 21.5), to = spot(F.s - 6, F.d, 1); return { eye, to: turned(eye, to), high: clamp(lens(eye, to, 26) * cam.away, .03, .9) }; },
    gate(F) { const eye = spot(34, 9, 1.5), to = spot(Math.max(F.s - 2, 2), 13, 1.5); return { eye, to, high: clamp(lens(eye, to, 26), .3, .95) }; }
  };
  const turned = (eye, to) => { const d = V.less(to, eye), c = Math.cos(cam.turn), s = Math.sin(cam.turn); return [eye[0] + d[0] * c - d[2] * s, to[1] - cam.up * V.far(eye, to), eye[2] + d[2] * c + d[0] * s]; };
  // The coverage: what a director would cut to.
  const cover = F => {
    const g = C.distance - F.s;
    if (time < 1.6) return 'gate'; if (g > 2900) return 'front'; if (g > 2560) return 'stand'; if (g > 2330) return 'beside'; if (g > 2100) return 'behind'; if (g > 1700) return 'above'; if (g > 1250) return 'beside'; if (g > 1000) return 'front'; if (g > 700) return 'above'; if (g > 470) return 'jockey'; if (g > 300) return 'front'; if (g > 60) return 'beside'; if (g > -110 && F.h.s < C.distance + 110) return 'post'; return 'front';
  };
  const wide = shadowMap(gl, small ? 1024 : 2048), close = shadowMap(gl, small ? 1024 : 2048); let wideAt = null, wideC = [1e9, 0, 0], wideR = 0;
  const sunView = (c, r, deep) => M.mul(M.flat(r, 0, deep * 2), M.look(V.plus(c, SUN, deep), c));
  const inSight = (g, m) => { const [x, z] = g.mid, w = m[3] * x + m[11] * z + m[15], r = g.r; for (const [i, k] of [[0, 1], [0, -1], [1, 1], [1, -1]]) { const a = m[3] + k * m[i], b = m[7] + k * m[4 + i], c = m[11] + k * m[8 + i], d = m[15] + k * m[12 + i]; if (a * x + b * 6 + c * z + d < -r * Math.hypot(a, b, c)) return false; } return w > -r; };
  const treeTime = (u, m, dark) => { gl.uniform1f(u.time, clock); gl.uniform1f(u.soft_, dark ? .8 : 1); for (const g of groves) if (inSight(g, m)) { gl.bindVertexArray(g.a); gl.drawArraysInstanced(gl.TRIANGLES, 0, g.n, g.m); } };
  let clock = 0, F = null;
  const ONE = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  const mesh = (g, u, at = ONE) => { gl.uniformMatrix4fv(u.model, false, at); gl.bindVertexArray(g.a); gl.drawElements(gl.TRIANGLES, g.n, gl.UNSIGNED_INT, 0); };
  const drawHorse = (h, u, lod) => { const m = h.gait.m[h.phase]; gl.uniformMatrix4fv(u.model, false, h.m); gl.uniform1f(u.along, h.g === 'stand' ? 0 : h.part); gl.uniform1f(u.wind, h.wind); gl.bindVertexArray(m.a); gl.drawElements(gl.TRIANGLES, m.f[lod][1], gl.UNSIGNED_SHORT, m.f[lod][0]); };
  const drawRider = (h, u, lod) => {
    const w = h.w; gl.uniformMatrix4fv(u.model, false, h.rm); gl.uniform4fv(u.part, h.mix); gl.uniform1f(u.wind, h.wind); gl.bindVertexArray(w.a); gl.bindBuffer(A, w.va);
    h.poses.forEach((p, i) => { const at = w.poses[p][2]; feed(gl, [[i ? 'pos' + i : 'pos', 3, S, false, at], [i ? 'nor' + i : 'nor', 2, B, true, at + 6]], 8); });
    gl.drawElements(gl.TRIANGLES, w.f[lod][1], gl.UNSIGNED_SHORT, w.f[lod][0]);
  };
  const cards = (p, eye, cheer) => { gl.uniform3fv(p.u.eye, eye); gl.uniform1f(p.u.time, clock); gl.uniform4fv(p.u.cheer, cheer); gl.uniform3fv(p.u.cells, cells); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, look[0]); gl.uniform1i(p.u.look, 2); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, look[1]); if (p.u.way) gl.uniform1i(p.u.way, 3); gl.bindVertexArray(crowd.a); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, people); };

  function draw(dt) {
    for (const h of horses) place(h, time);
    order = horses.slice().sort((a, b) => race && time * 1000 > race.home[23][1] ? race.place[a.i + 1] - race.place[b.i + 1] : (a.s > C.distance || b.s > C.distance) ? (b.s > C.distance) - (a.s > C.distance) || race.place[a.i + 1] - race.place[b.i + 1] : b.s - a.s);
    const pack = horses.map(h => h.s).sort((a, b) => b - a), soft = pack.slice(0, 6).reduce((a, s) => a + s, 0) / 6;
    const lead = order[0], home = view === 'cover' && pack[0] > C.distance + 110, one = watch >= 0 ? horses[watch] : home ? horses[race.home[0][0] - 1] : null;
    let D = 0, k = 0; for (const h of horses) { const w = Math.exp((h.s - pack[0]) / 5); D += w * h.d; k += w; }
    F = one ? { h: one, s: one.s - 1.2, d: one.d, back: one.s - 3, mid: one.s - 2 } : { h: view === 'cover' ? horses[race.home[0][0] - 1] : lead, s: Math.min(pack[0] - 2, soft), d: D / k, back: pack[23], mid: (pack[0] + pack[14]) / 2 };
    const what = view === 'cover' ? cover(F) : view, shot = shots[what](F);
    Object.assign(cam, shot); cam.what = what;
    const w = canvas.width, hgt = canvas.height, ratio = w / hgt, high = ratio < 1 ? 2 * Math.atan(Math.tan(cam.high / 2) * Math.min(1.5, 1 / ratio)) : cam.high;
    const V_ = M.look(cam.eye, cam.to), dist = V.far(cam.eye, cam.to), VP = M.mul(M.lens(high, ratio, what === 'jockey' ? .06 : .25, 9000), V_), zoom = Math.tan(high / 2);
    if (playing) for (const h of horses) throwUp(h, dt);

    // shadows: of what stands still, drawn again only when the place has changed; and of the horses, every time
    const R = clamp(dist * zoom * 2.2, 120, 420), c = cam.to.map((x, i) => i === 1 ? 0 : Math.round(x / 30) * 30), g = [0, 0, 0];
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3);
    if (V.far(c, wideC) > R * .3 || Math.abs(R - wideR) > .25 * wideR) {
      wideC = c; wideR = R; wideAt = sunView(c, R * 1.4, 600);
      gl.bindFramebuffer(gl.FRAMEBUFFER, wide.f); gl.viewport(0, 0, wide.size, wide.size); gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.useProgram(P.solidDark.p); gl.uniformMatrix4fv(P.solidDark.u.view, false, wideAt); mesh(near, P.solidDark.u); mesh(stalls, P.solidDark.u, STALLS);
      gl.useProgram(P.treeDark.p); gl.uniformMatrix4fv(P.treeDark.u.view, false, wideAt); treeTime(P.treeDark.u, wideAt, true);
      gl.useProgram(P.cardDark.p); gl.uniformMatrix4fv(P.cardDark.u.view, false, wideAt); cards(P.cardDark, V.plus(c, SUN, 3000), [0, 0, 0, 0]);
    }
    const nr = clamp(dist * zoom * 1.7, 9, 55), nc = what === 'jockey' ? V.plus(cam.eye, F.h.u, 8) : cam.to, nearAt = sunView([nc[0], 1, nc[2]], nr, 60);
    gl.bindFramebuffer(gl.FRAMEBUFFER, close.f); gl.viewport(0, 0, close.size, close.size); gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.useProgram(P.solidDark.p); gl.uniformMatrix4fv(P.solidDark.u.view, false, nearAt); mesh(near, P.solidDark.u); if (time < 40) mesh(stalls, P.solidDark.u, STALLS);
    const by = horses.filter(h => V.far(h.at, nc) < nr * 1.6 + 4);
    gl.useProgram(P.horseDark.p); gl.uniformMatrix4fv(P.horseDark.u.view, false, nearAt); gl.uniform1f(P.horseDark.u.time, clock); for (const h of by) drawHorse(h, P.horseDark.u, 1);
    gl.useProgram(P.riderDark.p); gl.uniformMatrix4fv(P.riderDark.u.view, false, nearAt); gl.uniform1f(P.riderDark.u.time, clock); for (const h of by) drawRider(h, P.riderDark.u, 1);
    gl.disable(gl.POLYGON_OFFSET_FILL);

    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, hgt); gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, wide.t); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, close.t);
    const use = p => { gl.useProgram(p.p); const u = p.u; gl.uniformMatrix4fv(u.view, false, VP); gl.uniform3fv(u.eye, cam.eye); gl.uniform3fv(u.sun, SUN); gl.uniform1f(u.time, clock); gl.uniformMatrix4fv(u.wideAt, false, wideAt); gl.uniformMatrix4fv(u.nearAt, false, nearAt); gl.uniform1i(u.wideShade, 0); gl.uniform1i(u.nearShade, 1); return u; };
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    let u = use(P.sky); const [rx, ry, rz] = M.rays(V_, high, ratio); gl.uniform3fv(u.rx, rx); gl.uniform3fv(u.ry, ry); gl.uniform3fv(u.rz, rz); gl.bindVertexArray(square.a); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    u = use(P.ground); gl.bindVertexArray(ground.a); gl.drawArrays(gl.TRIANGLES, 0, ground.n);
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true);
    u = use(P.solid); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, screenT); gl.uniform1i(u.screen, 2); mesh(near, u); mesh(far, u); if (time < 60) mesh(stalls, u, STALLS);
    u = use(P.tree); treeTime(u, VP, false);

    const lod = h => { const px = hgt / 2 * 2.6 / (Math.max(V.far(h.at, cam.eye), 1) * zoom); return px > 260 ? 0 : px > 55 ? 1 : 2; };
    u = use(P.horse); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, digits); gl.uniform1i(u.digits, 2);
    for (const h of horses) { gl.uniform3fv(u.body, h.coat[0]); gl.uniform3fv(u.under, h.coat[1]); gl.uniform3fv(u.points, h.coat[2]); gl.uniform3f(u.cloth, .80, .79, .74); gl.uniform1f(u.number, h.i + 1); gl.uniform1f(u.sweat, clamp(1 - h.e, 0, 1)); drawHorse(h, u, lod(h)); }
    u = use(P.rider);
    for (const h of horses) { gl.uniform3fv(u.silk, h.silk); gl.uniform3fv(u.sleeve, h.sleeve); gl.uniform3fv(u.cap, h.cap); gl.uniform3fv(u.mark, h.mark); gl.uniform1i(u.pattern, h.f.pattern); gl.uniform1i(u.capped, h.f.capped); drawRider(h, u, lod(h)); }

    // the crowd: how loud it is follows the leader up the straight
    const lp = spot(Math.min(lead.s, C.distance + 30), 40), left = C.distance - lead.s, noise = left < 520 ? .55 + .45 * ease(520, 150, left) - .55 * ease(-60, -420, left) : lead.s > 500 && lead.s < 1250 ? .5 : .12;
    const found = []; let reach = small ? 9 : 16;
    if (zoom > .06) { const q = Math.ceil(reach / 8); for (let i = -q; i <= q; i++) for (let j = -q; j <= q; j++) for (const n of squares.get((Math.floor(cam.eye[0] / 8) + i) + ',' + (Math.floor(cam.eye[2] / 8) + j)) || []) { const d = V.far(cam.eye, [W[n * 4], W[n * 4 + 1], W[n * 4 + 2]]); if (d < reach) found.push([d, n]); } }
    found.sort((a, b) => a[0] - b[0]); const cap = small ? 24 : 70; if (found.length > cap) { reach = found[cap][0]; found.length = cap; }
    const cheer = [lp[0], lp[2], noise, found.length ? reach : 0];
    u = use(P.fan);
    for (const [, n] of found) {
      const [x, y, z, a] = W.subarray(n * 4, n * 4 + 4), [r, who, tall, gown] = worn.subarray(n * 4, n * 4 + 4), i = Math.floor(who * fans.length), up = a >= 999.5, t = (a % 1000) * Math.PI / 180, s = .93 + .14 * tall;
      const loud = noise * Math.exp(-((Math.hypot(x - lp[0], z - lp[2]) / 95) ** 2)), joy = (r * 91.7 + Math.floor(clock * .45 + r * 9) * .618) % 1 < loud * .96, beat = Math.floor(clock * (2.2 + 1.6 * r) + r * 17), pose = !joy ? (up ? 0 : 4) : up ? 1 + (beat + Math.floor(r * 7)) % 3 : r < .45 ? 6 : 5;
      const e = fanAt(i, pose), hop = up && joy && r > .55 ? Math.abs(Math.sin(clock * (6 + 3 * r) + r * 30)) * .13 : 0, f = [Math.cos(t), Math.sin(t)];
      gl.uniformMatrix4fv(u.model, false, M.axes([f[1] * s, 0, -f[0] * s], [0, s, 0], [f[0] * s, 0, f[1] * s], [x, y + hop, z])); gl.uniform4f(u.seed, gown, tall, r, (r * 7.13 + i * .37) % 1); gl.drawElements(gl.TRIANGLES, e.f, gl.UNSIGNED_SHORT, e.t);
    }
    use(P.card); cards(P.card, cam.eye, cheer);

    // grass and flying turf, for eyes near enough to see them
    if (dist * zoom < 14 && cam.eye[1] < 7) {
      u = use(P.blade); const s = what === 'jockey' ? .10 : clamp(dist * zoom * .016, .045, .15), q = what === 'jockey' ? V.plus(cam.eye, F.h.u, 9) : V.mix(cam.eye, cam.to, dist > 12 ? .72 : .5), a = along(F.s);
      gl.uniform4f(u.spot, q[0], q[2], s, clamp(s * 6, 0, 1)); gl.uniform4f(u.edge, a.p[0], a.p[1], a.r[0], a.r[1]); gl.bindVertexArray(square.a); gl.drawArraysInstanced(gl.TRIANGLES, 0, 3, small ? 14000 : 36100);
    }
    let n = 0;
    for (const o of clods) { if (o.t > 2) continue; o.t += dt; o.v[1] -= 9.8 * dt; for (let i = 0; i < 3; i++) o.p[i] += o.v[i] * dt; if (o.p[1] < 0) { o.t = 9; continue; } clodData.set([...o.p, o.w], n * 4); n++; }
    if (n) { gl.bindBuffer(A, clodB); gl.bufferSubData(A, 0, clodData.subarray(0, n * 4)); u = use(P.clod); gl.uniform3f(u.right, V_[0], V_[4], V_[8]); gl.uniform3f(u.above, V_[1], V_[5], V_[9]); gl.bindVertexArray(clodA.a); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); }
    gl.bindVertexArray(null);
  }

  // ---- what is said about it ----
  const mins = s => Math.floor(s / 60) + ':' + (s % 60).toFixed(1).padStart(4, '0'), hex = h => '#' + h.toString(16).padStart(6, '0');
  const lengths = s => { const l = s * 16.6 / 2.4; return l < .12 ? 'a nose' : l < .3 ? 'a head' : l < .6 ? 'half a length' : l < .9 ? 'three quarters of a length' : l < 1.4 ? 'a length' : (Math.round(l * 2) / 2).toString().replace('.5', '½').replace(/^0½/, '½') + ' lengths'; };
  const chip = h => `<i style="background:linear-gradient(90deg,${hex(h.f.silk)} 55%,${hex(h.f.mark)} 55% 78%,${hex(h.f.cap)} 78%)"></i>`;
  const tell = () => {
    const over = time * 1000 > race.home[23][1], left = Math.max(0, C.distance - order[0].s), won = race.home[0][1] / 1000, done = time > won;
    $('clock').textContent = time < 0 ? '0:00.0' : mins(done ? won : time);
    $('togo').textContent = time < 0 ? '3,200 m' : left > 0 ? Math.ceil(left / 10) * 10 >= 1000 ? (Math.ceil(left / 10) * 10).toLocaleString('en-AU') + ' m to go' : Math.ceil(left / 10) * 10 + ' m to go' : 'Finished';
    const list = (over ? race.home.slice(0, 6).map(h => horses[h[0] - 1]) : order.slice(0, 6)), html = list.map((h, i) => `<li>${chip(h)}<b>${h.i + 1}</b><span>${h.f.name}</span></li>`).join('');
    if (html !== $('places').dataset.is) { $('places').innerHTML = html; $('places').dataset.is = html; }
    const a = order[0], b = order[1], gap = lengths((a.s - b.s) / 16.6);
    const s = a.s, r = race.home, near2 = (r[1][1] - r[0][1]) / 1000;
    let say = time < -.2 ? 'The field of twenty-four is in the barrier.' : time < 5 ? 'They are racing.' : s < C.before - 60 ? `${a.f.name} goes forward in the long run past the stands.` : s < C.before + 250 ? `Past the post the first time, ${a.f.name} leads by ${gap} from ${b.f.name}.` : left > 1500 ? `Out of the straight and along the river side, ${a.f.name} leads by ${gap}.` : left > 1000 ? `Down the back, it is ${a.f.name} from ${b.f.name}, and ${order[2].f.name} is third.` : left > 480 ? `They race for the turn. ${a.f.name} is in front, and ${b.f.name} moves up.` : left > 200 ? `Into the straight, ${a.f.name} leads by ${gap} from ${b.f.name}.` : left > 0 ? `${a.f.name} and ${b.f.name}, with ${order[2].f.name} coming.` : `${horses[r[0][0] - 1].f.name} wins by ${lengths(near2)} from ${horses[r[1][0] - 1].f.name}, in ${mins(won)}.`;
    if ($('call').textContent !== say && (performance.now() - tell.at > 2600 || !(s < C.distance && time > 5))) { $('call').textContent = say; tell.at = performance.now(); }
    const key = $('clock').textContent + html;
    if (key !== shown) {
      shown = key; const g = board; g.fillStyle = '#0a1622'; g.fillRect(0, 0, 512, 288); g.fillStyle = '#f2ead2'; g.font = '700 46px "Arial Narrow",Arial,sans-serif'; g.textAlign = 'left'; g.fillText($('clock').textContent, 22, 54); g.textAlign = 'right'; g.font = '700 30px "Arial Narrow",Arial,sans-serif'; g.fillText($('togo').textContent, 490, 50); g.textAlign = 'left';
      list.slice(0, 4).forEach((h, i) => { const y = 78 + i * 51; g.fillStyle = hex(h.f.silk); g.fillRect(22, y, 44, 40); g.fillStyle = hex(h.f.mark); g.fillRect(66, y, 14, 40); g.fillStyle = '#fff'; g.font = '700 34px "Arial Narrow",Arial,sans-serif'; g.fillText(h.i + 1, 94, y + 33); g.fillText(h.f.name, 146, y + 33, 350); });
      gl.deleteTexture(screenT); screenT = picture(g);
    }
  };
  tell.at = 0;

  // ---- hands on ----
  const dial = (id, list) => { for (const [v, n] of list) { const o = document.createElement('option'); o.value = v; o.textContent = n; $(id).append(o); } };
  dial('view', [['cover', 'Race coverage'], ['stand', 'The grandstand'], ['beside', 'Beside them'], ['front', 'In front'], ['behind', 'Behind'], ['jockey', "The jockey's eyes"], ['post', 'The winning post'], ['above', 'Above']]);
  dial('watch', [[-1, 'The leaders'], ...FIELD.map((f, i) => [i, f.number + ' ' + f.name])]);
  dial('race', races.map((_, i) => [i, 'Race day ' + (i + 1)]));
  const level = () => { cam.turn = cam.up = 0; cam.away = 1; };
  $('view').onchange = e => { view = e.target.value; level(); };
  $('watch').onchange = e => { watch = +e.target.value; };
  const start = n => { load(n); time = -4; order = horses.slice(); wideC = [1e9, 0, 0]; for (const h of horses) h.was = undefined; for (const c of clods) c.t = 9; pause(true); };
  const pause = on => { playing = on; $('stop').textContent = on ? 'Pause' : 'Carry on'; };
  $('race').onchange = e => start(+e.target.value);
  $('again').onclick = () => start(day);
  $('stop').onclick = () => pause(!playing);
  $('slow').onclick = () => { speed = speed === 1 ? .2 : 1; $('slow').setAttribute('aria-pressed', speed !== 1); };
  $('turn').onclick = () => { time = (race.leads.find(l => l[0] === 2600) || [0, 165000])[1] / 1000; for (const h of horses) h.was = undefined; pause(true); };
  const down = new Map();
  canvas.onpointerdown = e => { canvas.setPointerCapture(e.pointerId); down.set(e.pointerId, [e.clientX, e.clientY]); };
  canvas.onpointerup = canvas.onpointercancel = e => down.delete(e.pointerId);
  const nearer = k => { cam.away = clamp(cam.away * k, .35, 4); };
  canvas.onpointermove = e => {
    const a = down.get(e.pointerId); if (!a) return;
    if (down.size === 2) { const q = [...down.values()], was = Math.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]); a[0] = e.clientX; a[1] = e.clientY; nearer(was / Math.max(1, Math.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]))); return; }
    const k = cam.what === 'stand' ? .0012 : .005; cam.turn += (e.clientX - a[0]) * k; cam.up = clamp(cam.up + (e.clientY - a[1]) * k * .7, -.6, 1.4); a[0] = e.clientX; a[1] = e.clientY;
  };
  canvas.addEventListener('wheel', e => { e.preventDefault(); nearer(Math.exp(e.deltaY * .001)); }, { passive: false });
  const quality = { k: Math.min(devicePixelRatio || 1, small ? 1.6 : 2), slow: 0 };
  const fit = () => { const w = Math.max(2, Math.round(canvas.clientWidth * quality.k)), h = Math.max(2, Math.round(canvas.clientHeight * quality.k)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } };
  load(new Date().getDate() % races.length); $('race').value = day;
  let last = 0;
  const frame = now => {
    const gone = Math.min((now - last) / 1000, .1); last = now;
    // a machine that cannot keep up is given fewer dots to draw
    if (gone > .045) { if (++quality.slow > 30 && quality.k > .7) { quality.k *= .82; quality.slow = 0; } } else quality.slow = Math.max(0, quality.slow - 1);
    const dt = playing ? gone * speed : 0;
    clock += dt; time += dt;
    if (time > race.n * .2 - .4) start((day + 1) % races.length, $('race').value = (day + 1) % races.length);        // the next day's race follows
    fit(); draw(dt); tell(); requestAnimationFrame(frame);
  };
  $('wait').hidden = true;
  window.CUP = { at(t, v, w = -1, n) { if (n !== undefined && n !== day) { load(n); $('race').value = n; } time = t; clock = t + 20; view = v; watch = w; for (const h of horses) h.was = undefined; tell.at = -1e9; fit(); draw(0); for (let i = 0; i < 8; i++) { for (const h of horses) throwUp(h, .05); draw(.05); } tell(); draw(0); tell.at = -1e9; tell(); return cam.what; }, cam, level, races, horses, gl };
  if (!window.STILL) requestAnimationFrame(t => { last = t; frame(t); });
}
begin().catch(e => { $('wait').hidden = false; $('wait').textContent = 'The race could not start. ' + e.message; console.error(e); });
