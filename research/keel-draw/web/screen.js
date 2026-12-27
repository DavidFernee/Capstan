// The only JavaScript between Capstan and a graphics card. It reads a list of whole numbers that lib/orders.cap wrote and does what each
// says, out of a closed set of fourteen things; README.md lists them. It holds no rule of any game and no look of any picture.
//
//   const screen = Screen.open(canvas);     screen.do_(list);     screen.block(n, bytes);     screen.photo(id, image);
//
// No text comes from outside: a shader arrives as numbered steps, and every word of it is one of the words below. Nothing goes back: do_ returns
// nothing, and what the card drew is never read. A list that is not as it should be stops here, before the card hears the order.
const Screen = (() => {
'use strict';
const bad = why => { throw Error('A picture list was not as it should be: ' + why); };

// ---- shaders: steps to the card's own language ----
const V = (n, a, b) => `vec4(${n}(${a}.xyz,${b}.xyz))`, on = n => a => `${n}(${a})`, both = n => (a, b) => `${n}(${a},${b})`;
const WORDS = { 1: a => a, 2: (a, b) => `${a}+${b}`, 3: (a, b) => `${a}*${b}`, 4: both('min'), 5: both('max'), 6: (a, b) => V('dot', a, b), 7: (a, b) => `vec4(dot(${a},${b}))`, 8: on('floor'), 9: on('fract'),
  10: (a, b) => `vec4(lessThan(${a},${b}))`, 11: (a, b, c) => `mix(${a},${b},${c})`, 12: on('inverse_'), 13: a => `sqrt(max(${a},0.))`, 14: on('exp2'), 15: a => `log2(max(${a},1e-9))`, 16: on('sin'), 17: on('cos'),
  18: (a, b) => `pow(max(${a},0.),${b})`, 19: both('atan'), 20: a => `asin(clamp(${a},-1.,1.))`, 21: on('dice_'), 22: on('dFdx'), 23: on('dFdy'), 24: on('unit_'), 25: (a, b) => `vec4(cross(${a}.xyz,${b}.xyz),0.)`,
  26: (a, b, c, d) => `vec4(${a}.x,${b}.x,${c}.x,${d}.x)`, 27: a => `clamp(${a},0.,1.)`, 28: (a, b, x) => `smooth_(${a},${b},${x})` };
const ARGS = { 1: 1, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 1, 9: 1, 10: 2, 11: 3, 12: 1, 13: 1, 14: 1, 15: 1, 16: 1, 17: 1, 18: 2, 19: 2, 20: 1, 21: 1, 22: 1, 23: 1, 24: 1, 25: 2, 26: 4, 27: 1, 28: 3 };
const SEEN = ['sampler2D', 'sampler2DArray', 'sampler3D', 'sampler2DShadow'];
const TOP = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DArray; precision highp sampler3D; precision highp sampler2DShadow;
vec4 inverse_(vec4 a){ vec4 none=vec4(equal(a,vec4(0.))); return (1.-none)/(a+none); }
vec4 unit_(vec4 a){ float l=dot(a.xyz,a.xyz); return l>0.?vec4(a.xyz*inversesqrt(l),0.):vec4(0.); }
vec4 smooth_(vec4 a,vec4 b,vec4 x){ vec4 t=clamp((x-a)*inverse_(b-a),0.,1.); return t*t*(3.-2.*t); }
vec4 dice_(vec4 a){ uvec3 v=uvec3(ivec3(floor(a.xyz+.5)))*1664525u+1013904223u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; v^=v>>16u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; return vec4(vec3(v>>8u)/16777215.,0.); }
`;
const MOST_WORK = 400000;      // as lib/shade.cap has it: steps, each counted as often as it can be done for one pixel
const said = x => { const s = Number(x).toPrecision(10); return /[.e]/.test(s) ? s : s + '.'; }, WIDE = 2 ** -32;
// One shade, as lib/shade.cap tells it, from l[k] on; gives its words and where it ends.
function read(l, k, pixel) {
  const next = () => k < l.length ? l[k++] : bad('it ends too soon'), upto = (n, why) => { const v = next(); return v >= 0 && v <= n ? v : bad(why); };
  const inputs = upto(12, 'inputs'), outputs = upto(12, 'outputs'), constants = upto(320, 'constants'), steady = next(), seen = [], fixed = []; for (let n = upto(14, 'pictures'); n--;) seen.push(upto(3, 'a kind of picture'));
  for (let n = upto(4096, 'fixed numbers'); n--;) { const v = []; for (let j = 0; j < 4; j++) v.push(said(next() + (next() >>> 0) * WIDE)); fixed.push(`vec4(${v})`); }
  const temps = upto(6000, 'steps'), steps = upto(6000, 'steps'); if (k + steps * 6 > l.length) bad('it ends too soon'); const made = new Uint8Array(temps), out = [], blocks = []; let turns = 1, work = 0;
  const named = c => { const i = c & 65535, kind = c >> 16 & 7, order = c >> 19 & 255; if (c < 0 || c >> 29) bad('an operand'); let s; if (kind === 0) s = i < temps && made[i] ? 't' + i : bad('a step before it is made'); else if (kind === 1) s = fixed[i] || bad('a fixed number'); else if (kind === 2) s = i < constants ? i < 64 ? `F[${i}]` : `K[${i - 64}]` : bad('a constant'); else if (kind === 3) s = i < inputs ? pixel ? 'v_' + i : i < 4 ? 'a' + i : `r${i - 4}` : bad('an input'); else s = pixel ? 'gl_FragCoord' : 'vec4(float(gl_VertexID),float(gl_InstanceID),0.,0.)';
    if (order !== 228) s += '.' + [0, 2, 4, 6].map(j => 'xyzw'[order >> j & 3]).join(''); if (c >> 28 & 1) s = `abs(${s})`; return c >> 27 & 1 ? `(-${s})` : s; };
  const fresh = (i, s) => { if (i < 0 || i >= temps || made[i]) bad('a result'); made[i] = 1; out.push(`vec4 t${i}=${s};`); }, whole = (v, n) => Number.isInteger(v) && v >= 0 && v < n ? v : bad('a number too large');
  for (let n = 0; n < steps; n++, k += 6) { const [what, to, a, b, c, d] = l.subarray(k, k + 6); if ((work += turns) > MOST_WORK) bad('more work for one pixel than a shader may have');
    if (WORDS[what]) { if ((what === 22 || what === 23) && !pixel) bad('a neighbour'); fresh(to, WORDS[what](...[a, b, c, d].slice(0, ARGS[what]).map(named))); continue; }
    if (what >= 29 && what <= 33) { const i = whole(a, seen.length), kind = seen[i], p = named(b) + (kind ? '.xyz' : '.xy'), flat = kind === 2 ? 'xyz' : 'xy'; if ((what === 32) !== (kind === 3) || what === 33 && kind || what === 29 && !pixel) bad('a way of looking');
      fresh(to, what === 29 ? `texture(s${i},${p})` : what === 30 ? `textureLod(s${i},${p},${named(c)}.x)` : what === 31 ? `textureGrad(s${i},${p},${named(c)}.${flat},${named(d)}.${flat})` : what === 32 ? `vec4(textureLod(s${i},${p},0.))` : `texelFetch(s${i},clamp(ivec2(floor(${p})),ivec2(0),textureSize(s${i},0)-1),0)`); }
    else if (what === 34) { whole(b, constants); whole(c, constants - b + 1); if (!c || b < 64 && b + c > 64) bad('constants'); fresh(to, `${b < 64 ? 'F' : 'K'}[${b < 64 ? b : b - 64}+clamp(int(floor(${named(a)}.x)),0,${c - 1})]`); }
    else if (what === 35) { if (!made[whole(to, temps)]) bad('a step before it is made'); out.push(`t${to}=${named(a)};`); }
    else if (what === 36) { if (a < 1 || a > 128) bad('a repeat'); blocks.push(a); turns *= a; out.push(`for(int i${n}=0;i${n}<${whole(a, 129)};i${n}++){`); fresh(to, `vec4(float(i${n}))`); }
    else if (what === 37) { blocks.push(0); out.push(`if(${named(a)}.x>0.){`); } else if (what === 38) { if (blocks.pop() !== 0) bad('a block'); blocks.push(1); out.push('}else{'); } else if (what === 39) { if (!blocks.length) bad('a block'); turns /= blocks.pop() || 1; out.push('}'); }
    else if (what === 40 && pixel) out.push(`if(${named(a)}.x>0.) discard;`); else if (what === 41 && !pixel) out.push(`gl_Position=${named(a)};`); else if (what === 42 && !pixel) out.push(`v_${whole(to, outputs)}=${named(a)};`); else if (what === 43 && pixel) out.push(`o_=${named(a)};`); else bad('a step of no known kind'); }
  if (blocks.length) bad('a block left open'); return { k, inputs, outputs, constants, steady, seen, body: out.join('\n') };
}
const ROWS = [0, 1, 2, 3].map(i => `layout(location=${4 + i}) in vec4 r${i};`).join('');
function words(c, p) {
  if (c.outputs !== p.inputs) bad('corners and pixels that do not fit'); const own = (s, first) => s.map((kind, i) => `uniform ${SEEN[kind]} s${i + first};`).join(''), n = Math.max(c.constants, p.constants), set = `uniform vec4 F[64];uniform vec4 K[${Math.max(n - 64, 1)}];`;
  const flat = i => p.steady >> i & 1 ? 'flat ' : '', pass = way => Array.from({ length: p.inputs }, (_, i) => `${flat(i)}${way} vec4 v_${i};`).join('');
  // A picture that both look at would need two names; corners' pictures come after the pixels'.
  const shift = c.body.replace(/\bs(\d+)\b/g, (_, i) => 's' + (+i + p.seen.length)), v = TOP + set + own(c.seen, p.seen.length) + 'layout(location=0) in vec4 a0;layout(location=1) in vec4 a1;layout(location=2) in vec4 a2;layout(location=3) in vec4 a3;' + ROWS + pass('out') + `\nvoid main(){\n${shift}\n}`;
  return [v, TOP + set + own(p.seen, 0) + pass('in') + `out vec4 o_;\nvoid main(){\n${p.body}\n}`, n];
}

function open(canvas, set = {}) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' }); if (!gl) throw Error('This browser has no WebGL 2, which the picture needs.');
  gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'); gl.getExtension('OES_texture_float_linear'); const fine = gl.getExtension('EXT_texture_filter_anisotropic');
  // The formats a picture may have: how it is kept, and what a list may fill it with (0 four bytes, 1 a number in 1/65536).
  const FORMS = [[gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], [gl.RGBA16F], [gl.getExtension('EXT_color_buffer_float') ? gl.R11F_G11F_B10F : gl.RGBA16F], [gl.DEPTH_COMPONENT24], [gl.R8], [gl.R32F, gl.RED, gl.FLOAT]], KINDS = [gl.TEXTURE_2D, gl.TEXTURE_2D_ARRAY, gl.TEXTURE_3D, gl.TEXTURE_2D];
  const programs = [], shapes = [], pictures = [], rows = [], blocks = new Map(), targets = new Map(), looks = new Int32Array(16).fill(-1), held = [new Float32Array(256), new Float32Array(1024)], stamp = [1, 1]; let now = null, part = [0, 0, 0, 0], state = -1, stream = null;
  const own = (l, i, why) => l[i] || bad(why), id = (i, l) => i >= 0 && i < 4096 && !l[i] ? i : bad('a number that is taken or too large');
  function program(l, k, i) {
    const c = read(l, k, false), p = read(l, c.k, true), [v, f, n] = words(c, p), g = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(g, h); gl.deleteShader(h); } gl.linkProgram(g);
    programs[i] = { g, seen: p.seen.concat(c.seen), n, stamp: [0, 0], ready: false, c, p }; return p.k;
  }
  // Left until it is first drawn with, so that the card can make them all at once.
  function ready(q) { if (!gl.getProgramParameter(q.g, gl.LINK_STATUS) && !gl.isContextLost()) throw Error('The graphics card would not take a shader: ' + (gl.getProgramInfoLog(q.g) || '') + gl.getAttachedShaders(q.g).map(s => gl.getShaderInfoLog(s)).join('')); gl.useProgram(q.g); q.seen.forEach((_, i) => { const u = gl.getUniformLocation(q.g, 's' + i); if (u) gl.uniform1i(u, i); }); q.at = ['F', 'K'].map(n => gl.getUniformLocation(q.g, n)); q.ready = true; }
  const buffer = (kind, data, use) => { const b = gl.createBuffer(); gl.bindBuffer(kind, b); gl.bufferData(kind, data, use || gl.STATIC_DRAW); return b; };
  // How a corner is laid out (a block of kind 4 is laid out as 2): 0 as page.py packs it (place in three shorts, way in two bytes, colour and stuff), 1 the same with bones after, 2 as a list gives it, 3 one of the shared people, whose fifth thing is where a row's first would be.
  function shape(i, layout, corners, indices, bones) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); buffer(gl.ARRAY_BUFFER, corners); const at = layout === 3 ? [gl.SHORT, 24, 8, 4, 12] : layout === 2 ? [gl.INT, 20, 12, 4, 16] : [gl.SHORT, 12, 6, 2, 8]; gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, layout === 3 ? 4 : 3, at[0], false, at[1], 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, at[3], gl.BYTE, true, at[1], at[2]); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, at[1], at[4]);
    if (bones) { buffer(gl.ARRAY_BUFFER, bones); gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.UNSIGNED_BYTE, false, 4, 0); } for (let j = 4; j < 8; j++) gl.vertexAttribDivisor(j, 1);
    if (layout === 3) { gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.UNSIGNED_BYTE, false, 24, 16); gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 4, gl.UNSIGNED_BYTE, true, 24, 20); gl.vertexAttribDivisor(4, 0); }
    gl.bindVertexArray(null); const wide = indices instanceof Uint32Array; shapes[i] = { vao, index: indices.length ? buffer(gl.ELEMENT_ARRAY_BUFFER, indices) : null, n: indices.length, kind: wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, size: wide ? 4 : 2, rows: null, from: -1, layout, corners: corners.byteLength / at[1], top: indices.reduce((a, b) => Math.max(a, b), -1) };
  }
  function picture(i, kind, form, w, h, d, levels, wrap, smooth) {
    if (kind < 0 || kind > 3 || !FORMS[form] || (form === 3) !== (kind === 3 || smooth === 2) || w < 1 || h < 1 || d < 1 || w > 8192 || h > 8192 || d > 256 || levels < 1 || levels > 14) bad('a picture'); const t = gl.createTexture(), K = KINDS[kind]; gl.activeTexture(gl.TEXTURE15); gl.bindTexture(K, t); const f = FORMS[form][0];
    if (kind === 1 || kind === 2) gl.texStorage3D(K, levels, f, w, h, d); else gl.texStorage2D(K, levels, f, w, h); const near = smooth === 0 || smooth === 2, put = (a, b) => gl.texParameteri(K, a, b);
    put(gl.TEXTURE_MAG_FILTER, near ? gl.NEAREST : gl.LINEAR); put(gl.TEXTURE_MIN_FILTER, near ? gl.NEAREST : levels > 1 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); put(gl.TEXTURE_WRAP_S, wrap & 1 ? gl.REPEAT : gl.CLAMP_TO_EDGE); put(gl.TEXTURE_WRAP_T, wrap & 2 ? gl.REPEAT : gl.CLAMP_TO_EDGE); if (kind === 2) put(gl.TEXTURE_WRAP_R, wrap & 4 ? gl.REPEAT : gl.CLAMP_TO_EDGE);
    if (kind === 3) { put(gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); put(gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL); } if (smooth === 3 && fine) gl.texParameterf(K, fine.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(fine.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); pictures[i] = { t, K, kind, form, w, h, d, levels };
  }
  const tie = (point, p, sheet, level) => { if (p.kind === 1 || p.kind === 2) gl.framebufferTextureLayer(gl.FRAMEBUFFER, point, p.t, level, sheet); else gl.framebufferTexture2D(gl.FRAMEBUFFER, point, gl.TEXTURE_2D, p.t, level); };
  function target(c, sheet, level, d, samples) {
    if (c < 0 && d < 0) return { f: null, w: canvas.width, h: canvas.height }; const key = [c, sheet, level, d, samples].join(); if (targets.has(key)) return targets.get(key); const C = c < 0 ? null : own(pictures, c, 'a picture'), D = d < 0 ? null : own(pictures, d, 'a picture'), size = C || D, w = Math.max(size.w >> level, 1), h = Math.max(size.h >> level, 1), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); if (C) tie(gl.COLOR_ATTACHMENT0, C, sheet, level); else gl.drawBuffers([gl.NONE]); if (D) tie(gl.DEPTH_ATTACHMENT, D, 0, 0);
    const t = { f, w, h, uses: [c, d], kept: [] }; if (samples > 1 && C) { const most = Math.max(0, ...(gl.getInternalformatParameter(gl.RENDERBUFFER, FORMS[C.form][0], gl.SAMPLES) || [])), n = Math.min(samples, most, 8); if (n > 1) { t.soft = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, t.soft); for (const [p, a] of [[C, gl.COLOR_ATTACHMENT0], [D, gl.DEPTH_ATTACHMENT]]) if (p) { const r = gl.createRenderbuffer(); t.kept.push(r); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, n, FORMS[p.form][0], w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, a, gl.RENDERBUFFER, r); } } }
    targets.set(key, t); return t;
  }
  function forget(kind, i) {
    if (kind === 1) { const p = own(pictures, i, 'a picture'); for (const [key, t] of targets) if (t.uses.includes(i)) { gl.deleteFramebuffer(t.f); if (t.soft) gl.deleteFramebuffer(t.soft); t.kept.forEach(r => gl.deleteRenderbuffer(r)); targets.delete(key); } looks.forEach((v, j) => { if (v === i) looks[j] = -1; }); gl.deleteTexture(p.t); pictures[i] = null; }
    else { const l = kind === 0 ? shapes : rows, s = own(l, i, 'what is forgotten'); if (kind === 0) { gl.deleteVertexArray(s.vao); gl.deleteBuffer(s.index); } else { gl.deleteBuffer(s.b); for (const q of shapes) if (q && q.rows === s) q.rows = null; } l[i] = null; }
  }
  function settle() { if (!now || !now.soft) return; gl.disable(gl.SCISSOR_TEST); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, now.soft); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, now.f); for (const bit of now.kept.length > 1 ? [gl.COLOR_BUFFER_BIT, gl.DEPTH_BUFFER_BIT] : [gl.COLOR_BUFFER_BIT]) gl.blitFramebuffer(...part, ...part, bit, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, now.soft); gl.enable(gl.SCISSOR_TEST); }
  // How a thing is laid over what is there: bits 0-1 blend (none, over, add), 2 hidden by what is nearer, 3 hides what is further, 4 pushed back a little, 5 thin edges by samples, 6 held close, 7-8 triangles, a strip or lines.
  function put(s) {
    if (s === state) return; const diff = state < 0 ? 511 : s ^ state; state = s; const turn = (bit, what) => { if (diff & bit) s & bit ? gl.enable(what) : gl.disable(what); };
    if (diff & 3) { if (s & 3) { gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, (s & 3) === 1 ? gl.ONE_MINUS_SRC_ALPHA : gl.ONE, gl.ZERO, gl.ONE); } else gl.disable(gl.BLEND); } if (diff & 12) { if (s & 12) gl.enable(gl.DEPTH_TEST); else gl.disable(gl.DEPTH_TEST); gl.depthFunc(s & 4 ? gl.LEQUAL : gl.ALWAYS); gl.depthMask(!!(s & 8)); }
    turn(16, gl.POLYGON_OFFSET_FILL); if (diff & 16) gl.polygonOffset(1.5, 2); turn(32, gl.SAMPLE_ALPHA_TO_COVERAGE); if (diff & 64) gl.depthRange(0, s & 64 ? .06 : 1);
  }
  const none = gl.createVertexArray();
  function draw(p, s, x, first, n, r, from, copies, how) {
    const q = own(programs, p, 'a program'); if (!now || n < 0 || first < 0 || copies < 1 || copies > 1 << 20 || n > 1 << 24 || how < 0 || how > 511) bad('a drawing'); if (!q.ready) ready(q); else gl.useProgram(q.g);
    for (let j = 0; j < 2; j++) if (q.stamp[j] !== stamp[j]) { q.stamp[j] = stamp[j]; const m = j ? Math.max(q.n - 64, 1) : 64; if (q.at[j]) gl.uniform4fv(q.at[j], held[j], 0, m * 4); } q.seen.forEach((kind, i) => { const o = pictures[looks[i]]; if (!o || o.kind !== kind) bad('a shader that looks at a picture it was not given'); }); put(how); const mode = [gl.TRIANGLES, gl.TRIANGLE_STRIP, gl.LINES][how >> 7] ?? bad('a drawing');
    if (s < 0) { gl.bindVertexArray(none); gl.drawArraysInstanced(mode, first, n, copies); return; } const S = own(shapes, s, 'a shape'), X = own(shapes, x, 'a shape'), R = r < 0 ? null : r === 0 ? stream || bad('rows') : own(rows, r, 'rows'); if (R && S.layout === 3 || first + n > X.n || X.top >= S.corners || from < 0 || R && from + copies > R.n) bad('more than there is'); gl.bindVertexArray(S.vao);
    if (R && (S.rows !== R || S.from !== from)) { gl.bindBuffer(gl.ARRAY_BUFFER, R.b); for (let j = 0; j < 4; j++) { gl.enableVertexAttribArray(4 + j); gl.vertexAttribPointer(4 + j, 4, gl.INT, false, 64, from * 64 + j * 16); } S.rows = R; S.from = from; } gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, X.index); gl.drawElementsInstanced(mode, n, X.kind, first * X.size, copies);
  }
  const taken = (l, k, n) => { if (n < 0 || k + n > l.length) bad('it ends too soon'); return l.subarray(k, k + n); };
  // Each order: how many numbers it always has, and what is done with them, k being where what follows them begins. It gives back where the next order is.
  const ORDERS = {
    1: [1, ([i], l, k) => program(l, k, id(i, programs))], 2: [3, ([i, c, t], l, k) => { const a = Int32Array.from(taken(l, k, c * 5)), x = taken(l, k + c * 5, t); shape(id(i, shapes), 2, a, c > 65535 ? Uint32Array.from(x) : Uint16Array.from(x)); return k + c * 5 + t; }],
    3: [4, ([i, b, c, t], l, k) => { const B = blocks.get(b) || bad('a block of the page'), kind = B.kind, wide = !(kind & 2), own = !!(kind & 4), at = c * (own ? 20 : 12), end = at + t * (wide ? 4 : 2); if (own && kind & 1 || c < 1 || t < 1 || end + (kind & 1 ? c * 4 : 0) > B.data.length) bad('a block that is too short'); const x = B.data.slice(at, end); shape(id(i, shapes), own ? 2 : kind & 1, B.data.subarray(0, at), wide ? new Uint32Array(x.buffer) : new Uint16Array(x.buffer), kind & 1 ? B.data.subarray(end, end + c * 4) : null); blocks.delete(b); return k; }],
    4: [9, ([i, ...v], l, k) => { picture(id(i, pictures), ...v); return k; }], 5: [2, ([i, n], l, k) => { const p = own(pictures, i, 'a picture'), F = FORMS[p.form], v = taken(l, k, n); if (!F[1] || p.kind || n !== p.w * p.h) bad('what a picture is filled with'); gl.activeTexture(gl.TEXTURE15); gl.bindTexture(p.K, p.t); gl.texSubImage2D(p.K, 0, 0, 0, p.w, p.h, F[1], F[2], p.form ? Float32Array.from(v, a => a / 65536) : new Uint8Array(Int32Array.from(v).buffer)); return k + n; }],
    6: [1, ([i], l, k) => { const p = own(pictures, i, 'a picture'); gl.activeTexture(gl.TEXTURE15); gl.bindTexture(p.K, p.t); gl.generateMipmap(p.K); return k; }], 7: [2, ([i, n], l, k) => { const v = taken(l, k, n * 16); if (i === 0) { if (!stream) stream = { b: gl.createBuffer(), n: 0 }; gl.bindBuffer(gl.ARRAY_BUFFER, stream.b); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STREAM_DRAW); stream.n = n; } else rows[id(i, rows)] = { b: buffer(gl.ARRAY_BUFFER, v), n }; return k + n * 16; }],
    8: [2, ([kind, i], l, k) => { forget(kind, i); return k; }], 9: [10, ([c, sheet, level, d, samples, x, y, w, h, clear], l, k) => { now = target(c, sheet, level, d, samples); part = [x, y, x + w, y + h]; gl.bindFramebuffer(gl.FRAMEBUFFER, now.soft || now.f); gl.viewport(x, y, w, h); gl.enable(gl.SCISSOR_TEST); gl.scissor(x, y, w, h); if (clear) { gl.depthMask(true); state = -1; gl.depthRange(0, 1); gl.clearColor(0, 0, 0, 1); gl.clear((clear & 1 ? gl.COLOR_BUFFER_BIT : 0) | (clear & 2 ? gl.DEPTH_BUFFER_BIT : 0)); } return k; }],
    10: [0, (_, l, k) => { settle(); return k; }], 11: [2, ([first, n], l, k) => { const v = taken(l, k, n * 8), j = first < 64 ? 0 : 1, at = (first - j * 64) * 4; if (first < 0 || at + n * 4 > held[j].length) bad('constants'); for (let i = 0; i < n * 4; i++) held[j][at + i] = v[i * 2] + (v[i * 2 + 1] >>> 0) * WIDE; stamp[j]++; return k + n * 8; }],
    12: [2, ([i, p], l, k) => { if (i < 0 || i > 14) bad('a place to look'); if (p < 0) { looks[i] = -1; return k; } const o = own(pictures, p, 'a picture'); gl.activeTexture(gl.TEXTURE0 + i); if (looks[i] >= 0 && pictures[looks[i]] && pictures[looks[i]].K !== o.K) gl.bindTexture(pictures[looks[i]].K, null); gl.bindTexture(o.K, o.t); looks[i] = p; return k; }], 13: [9, (v, l, k) => { draw(...v); return k; }],
    14: [3, ([i, c, t], l, k) => { const a = Int32Array.from(taken(l, k, c * 6)), x = taken(l, k + c * 6, t); shape(id(i, shapes), 3, a, Uint16Array.from(x)); return k + c * 6 + t; }],
  };
  return { gl, canvas, block(n, kind, data) { blocks.set(n, { kind, data }); },
    // What the page brought, into a picture the list made: its size must be the picture's. A photograph, or plain numbers: four bytes a dot, or for heights one number. sheet: which, of several.
    photo(i, image, sheet = 0) {
      const p = own(pictures, i, 'a picture'), F = FORMS[p.form], plain = ArrayBuffer.isView(image), many = p.w * p.h * (p.form ? 1 : 4); if (!F[1] || p.kind > 1 || sheet < 0 || sheet >= p.d || !(plain ? image instanceof (p.form ? Float32Array : Uint8Array) && image.length === many : !p.form && image.width === p.w && image.height === p.h)) bad('a photograph');
      gl.activeTexture(gl.TEXTURE15); gl.bindTexture(p.K, p.t); const size = plain ? [p.w, p.h] : []; if (p.kind) gl.texSubImage3D(p.K, 0, 0, 0, sheet, p.w, p.h, 1, F[1], F[2], image); else gl.texSubImage2D(p.K, 0, 0, 0, ...size, F[1], F[2], image); if (p.levels > 1) gl.generateMipmap(p.K);
    },
    do_(l) { let k = 0; state = -1; now = null; while (k < l.length) { const o = ORDERS[l[k]] || bad('an order of no known kind'); k = o[1](Array.from(taken(l, k + 1, o[0])), l, k + 1 + o[0]); } gl.bindVertexArray(null); } };
}
return { open, words: (l) => { const c = read(l, 0, false), p = read(l, c.k, true); return words(c, p); } };
})();
