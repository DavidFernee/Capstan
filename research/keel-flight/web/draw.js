// Draws the flight: WebGL2 and nothing else. It knows shapes, light and places, and no rule of the game.
// World: metres, x south, y up, z west. She is given by where she is and three directions: back, up, left.
'use strict';
const VERT = COMMON + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec4 aPaint;
uniform mat4 uView; uniform mat4 uPart; uniform vec3 uOff; uniform float uGrow; uniform vec4 uDent[10]; uniform vec3 uPush[10]; uniform int uDents; uniform bool uHeld; uniform mat4 uHold; uniform vec3 uFrom; uniform vec3 uTo; out vec3 vAt; out vec3 vLook; out vec4 vPaint; out vec3 vOwn;
vec3 unfold(vec2 e) { vec3 n = vec3(e.x, 1. - abs(e.x) - abs(e.y), e.y); if (n.y < 0.) n.xz = (1. - abs(n.zx)) * vec2(n.x < 0. ? -1. : 1., n.z < 0. ? -1. : 1.); return normalize(n); }
// Where she has been struck the skin goes in, most at the middle of the blow, and folds round about it. How it folds is INVENTED; how deep it goes is not.
float fold(vec3 p) { vec3 q = p * vec3(5.3, 7.1, 6.7); return sin(q.x + 2. * sin(q.y * .7)) * sin(q.y + 1.7 * sin(q.z * .8)) * .6 + sin(q.z * 2.3 + q.x * 1.9) * .4; }
vec3 struck(vec3 p) { vec3 o = p; for (int i = 0; i < uDents; i++) { float near = 1. - smoothstep(.15, 1.25, length(p - uDent[i].xyz)); o += uPush[i] * uDent[i].w * near * (1. + .5 * fold(p)) + vec3(fold(p.zxy), fold(p.yzx), fold(p)) * min(uDent[i].w, .25) * near * .38; } return o; }
void main() { vec3 p = aAt, n = unfold(aLook); if (uDents > 0) p = struck(p * uGrow) / uGrow;
  // An arm or a leg goes with what is held: all the way at the hand, and not at all at the shoulder.
  if (uHeld) { vec3 l = uTo - uFrom; float k = smoothstep(.36, .92, dot(p - uFrom, l) / dot(l, l)); p = mix(p, (uHold * vec4(p * uGrow, 1.)).xyz / uGrow, k); n = normalize(mix(n, mat3(uHold) * n, k)); }
  vPaint = vec4(pow(aPaint.rgb / 255., vec3(2.2)), aPaint.a); vOwn = aAt; vec4 w = uPart * vec4(p * uGrow, 1.); vAt = w.xyz + uOff; vLook = mat3(uPart) * n; gl_Position = uView * vec4(vAt, 1.); }`;
// Things: paint, metal, cloth and glass, lit by the sun, the sky and the ground.
const FRAG = COMMON + `
in vec3 vAt; in vec3 vLook; in vec4 vPaint; in vec3 vOwn; out vec4 oOut; uniform bool uInside; uniform float uClear; uniform vec3 uHigh; uniform float uLean; uniform bool uFar; uniform float uHurt;
float shape_(float c, float a) { float d = c * c * (a * a - 1.) + 1.; return a * a / (3.1416 * d * d); }
void main() {
  vec3 n = normalize(vLook), e = normalize(-vAt); bool within = dot(n, e) < 0.; if (within) n = -n; if (uHurt >= 0.) { vec3 f = normalize(cross(dFdx(vAt), dFdy(vAt))); if (dot(f, e) < 0.) f = -f; n = normalize(mix(n, f, min(uHurt * 2.5, .8))); } int m = int(vPaint.a + .5); vec3 c = vPaint.rgb, f0 = vec3(.04);
  float rough = .55; if (m == 6 || m == 44) { rough = .34; f0 = c * .8 + .1; c *= .15; } if (m == 17) rough = .95; if (m == 8) rough = .06; if (m >= 40 && m <= 42) { rough = .20; f0 = vec3(.045); }
  if (uInside && m != 8) { float g = lumps(vOwn.xy * .9 + vOwn.z * .7) + lumps(vOwn.zy * 2.3); c *= .90 + .10 * g; if (m == 17) { vec2 w = vOwn.xy + vOwn.z * vec2(.6, .3); vec2 fine = fwidth(w); c *= .84 + .16 * sin(w.x * 2.1) * sin(w.y * 2.1) * (1. - smoothstep(.25, .9, max(fine.x, fine.y))) + .08 * lumps(w * .05); } n = normalize(n + (vec3(lumps(vOwn.xy * .8), lumps(vOwn.yz * .8), lumps(vOwn.zx * .8)) - .5) * .05); }
  // Outside: joints between the skin's sheets and rows of rivets, no finer than the picture can show. Where they run is INVENTED.
  if (!uInside && !uFar && m >= 40 && m <= 42 && uClear <= 0.) { float slant = vOwn.x - vOwn.y * .55; bool trim = vOwn.x < 799. || (vOwn.y > 2600. && vOwn.x > 9000.) || abs(vOwn.z) > 3700. || (abs(vOwn.z) < 700. && ((slant > 6700. && slant < 7150.) || (slant > 7260. && slant < 7340.))); c = trim ? vec3(.60, .085, .012) : vec3(.55, .57, .58); if (vOwn.x > 860. && vOwn.x < 3250. && vOwn.y > 1700. && abs(vOwn.z) < 215.) c = vec3(.018, .022, .026); vec2 w = abs(vOwn.z) > 700. ? vec2(vOwn.z, vOwn.x) : vec2(vOwn.x, vOwn.y); w /= vec2(620., 430.); vec2 d = abs(fract(w) - .5) * vec2(620., 430.), wide = max(fwidth(w) * vec2(620., 430.), vec2(2.)); vec2 s = (1. - smoothstep(vec2(1.5), wide + 1.5, vec2(310., 215.) - d)) * min(vec2(1.), 5. / wide); c *= 1. - .42 * max(s.x, s.y * .7); c *= .95 + .08 * dice(floor(w)); rough = .36; }
  // In a wreck: dark inside where she is torn open, and earth rubbed into what has been pushed in.
  if (uHurt >= 0. && !uInside && uClear <= 0.) { if (within) { c = vec3(.030, .033, .030) * (.6 + .8 * lumps(vOwn.xy * .02)); f0 = vec3(.03); rough = .8; } else { float g = lumps(vOwn.xz * .006 + 3.) * .6 + lumps(vOwn.xy * .021) * .4, d = smoothstep(.62 - uHurt * .55, .80 - uHurt * .3, g + .25 * (1. - smoothstep(1000., 1500., vOwn.y)) - .18 * smoothstep(1500., 1900., vOwn.y)); c = mix(c, vec3(.12, .085, .05), d * .6 * step(.02, uHurt)); rough = mix(rough, .8, d); } }
  float nl = max(dot(n, uSun), 0.), nv = max(dot(n, e), .02), dark = nl > 0. ? lit(vAt + n * (uInside ? .012 : .03 + .09 * (1. - nl)), uLean) * smoothstep(.0, uInside ? .02 : .16, nl) : 0.; if (uFar) dark = clouds_over(vAt.xz + uEye.xz);
  float open = 1.; if (uInside) { float d = clamp((uHigh.x - vOwn.y) / 900., 0., 1.); open = mix(1., .42, sqrt(d)); }
  vec3 h = normalize(uSun + e), F = f0 + (1. - f0) * pow(1. - max(dot(h, e), 0.), 5.); float a = max(rough * rough, .003), k = (rough + 1.) * (rough + 1.) / 8., vis = 1. / (4. * (nv * (1. - k) + k) * (max(nl, .001) * (1. - k) + k)); vec3 glint = F * min(shape_(max(dot(n, h), 0.), a) * vis * nl, 40.);
  vec3 r = reflect(-e, n), Fe = f0 + (max(vec3(1. - rough), f0) - f0) * pow(1. - nv, 5.); vec3 mirror = mix(vec3(.13, .115, .085) * (SUNLIGHT * uSun.y * .9 + .3), sky_seen(vec3(r.x, abs(r.y), r.z), rough * 6.), smoothstep(-.03 - rough * .3, .03 + rough * .3, r.y)); mirror *= uInside ? open * open : 1.;
  vec3 fill = sky_light(n) * open; if (uInside) fill = mix(vec3(dot(fill, vec3(.3, .5, .2))) * vec3(1.05, 1., .93), fill, .35) * 1.35; vec3 o = c * (SUNLIGHT * nl * dark + fill) + mirror * Fe + SUNLIGHT * glint * dark;
  if (uClear > 0.) { float a = clamp(uClear + Fe.x, 0., .6); oOut = vec4((mirror * Fe + SUNLIGHT * glint * dark + vec3(.02, .025, .025)) / a, a); return; }
  oOut = vec4(uFar ? hazed(o, -e, length(vAt)) : o, 1.);
}`;
const SKY_V = `#version 300 es
out vec2 vP; void main() { vP = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); gl_Position = vec4(vP, 1., 1.); }`;
const SKY_F = COMMON + `
in vec2 vP; out vec4 oOut; uniform mat4 uBack;
void main() { vec4 q = uBack * vec4(vP, 1., 1.); vec3 d = normalize(q.xyz / q.w); vec4 clear_ = textureLod(skymap, sky_at(vec3(d.x, max(d.y, .002), d.z)), 0.); float s = dot(d, uSun); oOut = vec4(clear_.rgb + SUNLIGHT * smoothstep(.99988, .99996, s) * 60. * clear_.a * clear_.a, 1.); }`;
// Flat shapes that give their own light: the screens, the head-up display, the gates.
const GLASS_V = `#version 300 es
precision highp float; layout(location=0) in vec2 aAt; layout(location=1) in vec4 aHue; uniform mat4 uView; uniform vec3 uO, uR, uU; out vec4 vHue; out vec2 vP;
void main() { vHue = aHue; vP = aAt; gl_Position = uView * vec4(uO + uR * aAt.x + uU * aAt.y, 1.); }`;
const GLASS_F = `#version 300 es
precision highp float; in vec4 vHue; in vec2 vP; out vec4 oOut; uniform float uAlpha; uniform bool uMap; uniform vec4 uHere, uFar4; uniform sampler2D uFarMap, uWaterMap; uniform float uGlow;
void main() { if (uMap) { if (vP.y < 170.) discard; vec2 p = vec2(uHere.x + (1100. - vP.y) * uHere.z, uHere.y + (760. - vP.x) * uHere.z); vec2 f = (p - uFar4.xy) / (uFar4.zw - uFar4.xy); vec3 c = texture(uFarMap, f).rgb; float wet = texture(uWaterMap, f).r; c = mix(vec3(dot(c * c, vec3(.4, .5, .1))) * vec3(.62, .82, .55), vec3(.012, .045, .10), wet); if (f.x < 0. || f.y < 0. || f.x > 1. || f.y > 1.) c = vec3(.012, .016, .014); oOut = vec4(c * uGlow, 1.); return; } oOut = vec4(pow(vHue.rgb, vec3(2.2)) * uGlow, uAlpha); }`;
const GATE_F = `#version 300 es
precision highp float; in vec3 vAt; in vec3 vLook; in vec4 vPaint; in vec3 vOwn; out vec4 oOut; uniform vec4 uHue;
void main() { float k = .55 + .45 * abs(dot(normalize(vLook), normalize(vAt))); oOut = vec4(uHue.rgb * k * 2.6, uHue.a * exp(-length(vAt) / 14000.)); }`;
const DISC_F = `#version 300 es
precision highp float; in vec3 vAt; in vec3 vLook; in vec4 vPaint; in vec3 vOwn; out vec4 oOut; uniform float uTime; uniform float uAlpha;
void main() { float r = length(vOwn.yz); if (r > 1.21 || r < .16) discard; float a = atan(vOwn.y, vOwn.z); float s = .5 + .5 * sin(a * 5. + uTime * 23.); float tip = smoothstep(1.12, 1.14, r); oOut = vec4(mix(vec3(.10), vec3(.55, .48, .2), tip), uAlpha * (.55 + .45 * s) * (1. - smoothstep(1.17, 1.21, r))); }`;
const NONE_F = `#version 300 es
precision mediump float; void main() {}`;

// 4 by 4 matrices, by columns.
const M = {
  mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; },
  lens(up, wide, near, far) { const f = 1 / Math.tan(up / 2), o = new Float32Array(16); o[0] = f / wide; o[5] = f; o[10] = (far + near) / (near - far); o[11] = -1; o[14] = 2 * far * near / (near - far); return o; },
  // Looking along f with u up, from the origin.
  look(f, u) { const r = V.unit(V.cross(f, u)); u = V.cross(r, f); return new Float32Array([r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0, 0, 0, 0, 1]); },
  box(half, near, far) { const o = new Float32Array(16); o[0] = 1 / half; o[5] = 1 / half; o[10] = -2 / (far - near); o[14] = -(far + near) / (far - near); o[15] = 1; return o; },
  basis(x, y, z, o) { return new Float32Array([x[0], x[1], x[2], 0, y[0], y[1], y[2], 0, z[0], z[1], z[2], 0, o[0], o[1], o[2], 1]); },
  move(x, y, z) { return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]); },
  // A turn about an axis through a pin.
  turn(a, axis, pin) { const c = Math.cos(a), s = Math.sin(a), k = 1 - c, [x, y, z] = axis; const m = new Float32Array([c + x * x * k, y * x * k + z * s, z * x * k - y * s, 0, x * y * k - z * s, c + y * y * k, z * y * k + x * s, 0, x * z * k + y * s, y * z * k - x * s, c + z * z * k, 0, 0, 0, 0, 1]); return M.mul(M.move(...pin), M.mul(m, M.move(-pin[0], -pin[1], -pin[2]))); },
  flip(m) { const i = new Float32Array(16), d = new DOMMatrix(Array.from(m)).inverse(); d.toFloat32Array().forEach((v, k) => { i[k] = v; }); return i; },
};
const V = { add: (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit(a) { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; } };
const SUN = V.unit([-.42, .60, .68]), FRONT = .1, PIVOT = [4350, 1450, 0];

async function unpack(bytes) {
  const all = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const end = all.indexOf(10), index = JSON.parse(new TextDecoder().decode(all.subarray(0, end))), base = end + 1; return { index, base, buffer: all.buffer };
}
class Painter {
  constructor(canvas, pack, land, pictures, got, small) {
    const gl = this.gl = Painter.context(canvas); if (!gl) throw new Error('no WebGL 2');
    this.canvas = canvas; this.pack = pack; this.shapes = {}; this.scale = 1;
    this.solid = this.program(VERT, FRAG); this.sky = this.program(SKY_V, SKY_F); this.glass = this.program(GLASS_V, GLASS_F); this.gate = this.program(VERT, GATE_F); this.disc = this.program(VERT, DISC_F); this.none = this.program(VERT, NONE_F);
    this.card = Light.card(gl); this.small = small; this.air = Light.sky(gl, this.card, small ? 1024 : 2048); this.air.paint({ sun: SUN, sunlight: [3.05, 2.72, 2.25], cover: .30, storm: .04, dust: .30, ground: [.17, .145, .10] }); this.grain = Light.grain(gl, this.card, small ? 256 : 512); this.film = Light.finish(gl, this.card, { low: small, samples: 4 });
    for (const [n, e] of Object.entries(pack.index)) if (e[0] === 'shape') this.shapes[n] = this.shape(e);
    this.country = new Country(this, land, pictures, got, small); this.pylon = this.mast(); this.ring = this.hoop(); this.whole = this.square();
    this.dark = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.dark); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, this.shade_size = small ? 1024 : 2048, this.shade_size); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.shade = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.shade); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.dark, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    this.panes = []; const p = this.list('panes'); for (let i = 0; i < p.length; i += 12) this.panes.push({ at: [p[i], p[i + 1], p[i + 2]], right: [p[i + 3] / 65536, p[i + 4] / 65536, p[i + 5] / 65536], up: [p[i + 6] / 65536, p[i + 7] / 65536, p[i + 8] / 65536] }); this.eye = Array.from(this.list('eye'));
    this.limbs = {}; for (const n of ['pilot', 'mate']) if (pack.index[n + '_line']) this.limbs[n] = Array.from(this.list(n + '_line')); this.pins = {}; for (const n of ['stick', 'lever', 'wheel_lever', 'flap_lever', 'left_pedal', 'right_pedal', 'left_leg', 'right_leg', 'nose_leg', 'whirl0']) this.pins[n] = Array.from(this.list(n + '_pin')).slice(0, 3);
    this.sheet = gl.createVertexArray(); gl.bindVertexArray(this.sheet); this.sheet_ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.sheet_); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 12, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 12, 8); gl.bindVertexArray(null);
  }
  program(v, f) {
    const gl = this.gl, { p, l } = Painter.made(gl, v, f); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(l.map(h => gl.getShaderInfoLog(h)).join('') || gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n.replace('[0]', '')] = gl.getUniformLocation(p, n); } return { p, u };
  }
  // Asking how a program came out makes the page wait for it, so all of them are set going first, while the land is still on its way, and asked later.
  static made(gl, v, f) {
    const all = gl.made_ ||= new Map(), was = all.get(v + f); if (was) return was; const p = gl.createProgram(), l = [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].map(([k, s]) => { const h = gl.createShader(k); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); return h; }); gl.linkProgram(p); const m = { p, l }; all.set(v + f, m); return m;
  }
  static async warm(canvas) {
    const gl = Painter.context(canvas); if (!gl) return; const by = gl.getExtension('KHR_parallel_shader_compile'), l = [[VERT, FRAG], [SKY_V, SKY_F], [GLASS_V, GLASS_F], [VERT, GATE_F], [VERT, DISC_F], [VERT, NONE_F], [LAND_V, LAND_F], [TREE_V, TREE_F], [NEAR_V, NEAR_F], [HOUSE_V, HOUSE_F], [TUFT_V, TUFT_F], [DUST_V, DUST_F]].map(([v, f]) => Painter.made(gl, v, f).p);
    if (by) for (let i = 0; i < 400 && !l.every(p => gl.getProgramParameter(p, by.COMPLETION_STATUS_KHR)); i++) await new Promise(r => setTimeout(r, 25));
  }
  static context(canvas) { return canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance' }); }
  list(n) { const [, many, size, at] = this.pack.index[n]; const T = size === 2 ? Int16Array : Int32Array; const o = this.pack.base + at; return new T(this.pack.buffer.slice(o, o + many * size)); }
  shape([, corners, n, size, wide, at, look, paint, index]) {
    const gl = this.gl, b = this.pack.base, d = this.pack.buffer, vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const load = (kind, data) => { gl.bindBuffer(kind, gl.createBuffer()); gl.bufferData(kind, data, gl.STATIC_DRAW); };
    load(gl.ARRAY_BUFFER, new Uint8Array(d, b + at, corners * 3 * size)); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, size === 4 ? gl.FLOAT : gl.SHORT, false, 0, 0);
    load(gl.ARRAY_BUFFER, new Uint8Array(d, b + look, corners * 4)); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.SHORT, true, 0, 0);
    load(gl.ARRAY_BUFFER, new Uint8Array(d, b + paint, corners * 4)); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, false, 0, 0);
    const order = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, order); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(d, b + index, n * wide), gl.STATIC_DRAW); gl.bindVertexArray(null); return { vao, n, type: wide === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, grow: size === 4 ? 1 : .001, wide, order, from: { at: b + at, size, index: b + index } };
  }
  // Puts a shape's triangles in the order of the parts they belong to, so that each part can be drawn by itself. of(x, y, z) says which, from a place in mm; s.runs is then [part, first, how many].
  sorted(s, of) {
    const gl = this.gl, d = this.pack.buffer, T = s.wide === 4 ? Uint32Array : Uint16Array, o = new T(d.slice(s.from.index, s.from.index + s.n * s.wide)), v = new DataView(d), one = s.from.size === 4 ? (i, k) => v.getFloat32(s.from.at + (i * 3 + k) * 4, true) * 1000 : (i, k) => v.getInt16(s.from.at + (i * 3 + k) * 2, true);
    const n = s.n / 3, part = new Uint8Array(n), many = []; for (let t = 0; t < n; t++) { const a = o[t * 3], b = o[t * 3 + 1], c = o[t * 3 + 2], m = k => Math.round((one(a, k) + one(b, k) + one(c, k)) / 3); part[t] = of(m(0), m(1), m(2)); many[part[t]] = (many[part[t]] || 0) + 1; }
    s.runs = []; const next = []; let k = 0; many.forEach((c, i) => { s.runs.push([i, k * 3, c * 3]); next[i] = k; k += c; }); const l = new T(s.n); for (let t = 0; t < n; t++) { const q = next[part[t]]++ * 3; l[q] = o[t * 3]; l[q + 1] = o[t * 3 + 1]; l[q + 2] = o[t * 3 + 2]; }
    gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, s.order); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, l, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null);
  }
  // A shape made here: corners as x y z, look (x y z), colour and stuff.
  made(rows, order) {
    const gl = this.gl, vao = gl.createVertexArray(), n = rows.length, at = new Float32Array(n * 3), look = new Int16Array(n * 2), hue = new Uint8Array(n * 4);
    rows.forEach((r, i) => { at.set(r.slice(0, 3), i * 3); let [x, y, z] = r.slice(3, 6); const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let a = x / s, b = z / s; if (y < 0) { const c = (1 - Math.abs(b)) * (a < 0 ? -1 : 1); b = (1 - Math.abs(a)) * (b < 0 ? -1 : 1); a = c; } look.set([a * 32767, b * 32767], i * 2); hue.set([r[6] >> 16 & 255, r[6] >> 8 & 255, r[6] & 255, r[7]], i * 4); });
    gl.bindVertexArray(vao); const load = (d, i, k, t, unit) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, k, t, unit, 0, 0); };
    load(at, 0, 3, gl.FLOAT, false); load(look, 1, 2, gl.SHORT, true); load(hue, 2, 4, gl.UNSIGNED_BYTE, false); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(order), gl.STATIC_DRAW); gl.bindVertexArray(null); return { vao, n: order.length, type: gl.UNSIGNED_SHORT, grow: 1 };
  }
  // A lattice tower for power lines, metres: four legs drawn together, and three arms.
  mast() { const r = [], o = [], bar = (a, b, w) => { const d = V.unit(V.add(b, a, -1)), u = V.unit(V.cross(d, Math.abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), v = V.cross(d, u), k = r.length; for (const [p, q] of [[u, 1], [v, 1], [u, -1], [v, -1]]) { const n = p.map(x => x * q); r.push([...V.add(a, n, w), ...n, 0x9AA09F, 6], [...V.add(b, n, w), ...n, 0x9AA09F, 6]); } for (let i = 0; i < 4; i++) { const a = k + i * 2, b = k + (i + 1) % 4 * 2; o.push(a, a + 1, b, b, a + 1, b + 1); } };
    for (const x of [-1, 1]) for (const z of [-1, 1]) { bar([x * 3.4, -1, z * 3.4], [x * .8, 26, z * .8], .11); bar([x * .8, 26, z * .8], [0, 44, 0], .09); for (let i = 0; i < 5; i++) { const w = y => 3.4 - 2.6 * y / 26, y = i * 5.2, y2 = y + 5.2; bar([x * w(y), y, z * w(y)], [-x * w(y2), y2, z * w(y2)], .05); bar([x * w(y), y, z * w(y)], [x * w(y2), y2, -z * w(y2)], .05); } } for (const [y, l] of [[27, 7], [33, 6], [39, 5]]) { bar([0, y, -l], [0, y, l], .10); bar([0, y + 2, 0], [0, y, l], .06); bar([0, y + 2, 0], [0, y, -l], .06); } return this.made(r, o); }
  hoop() { const r = [], o = [], n = 64, m = 6; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i / n * 2 * Math.PI, b = j / m * 2 * Math.PI, w = 100 + 2.6 * Math.cos(b); r.push([2.6 * Math.sin(b), Math.cos(a) * w, Math.sin(a) * w, Math.sin(b), Math.cos(a) * Math.cos(b), Math.sin(a) * Math.cos(b), 0, 0]); const k = i * m + j, l = (i + 1) % n * m; o.push(k, l + j, i * m + (j + 1) % m, i * m + (j + 1) % m, l + j, l + (j + 1) % m); } return this.made(r, o); }
  square() { return this.made([[0, -1.25, -1.25], [0, 1.25, -1.25], [0, 1.25, 1.25], [0, -1.25, 1.25]].map(p => [...p, 1, 0, 0, 0, 0]), [0, 1, 2, 0, 2, 3]); }

  use(g, view, part, off) { const gl = this.gl, u = g.u; if (this.now !== g) { gl.useProgram(g.p); this.now = g; if (u.uSun) gl.uniform3fv(u.uSun, SUN); if (u.uEye && this.eye_) gl.uniform3fv(u.uEye, this.eye_); if (u.uTime) gl.uniform1f(u.uTime, this.time || 0); if (u.uShade && this.shadow) gl.uniformMatrix4fv(u.uShade, false, this.shadow); for (const n in UNIT) if (u[n]) gl.uniform1i(u[n], UNIT[n]); } if (view) gl.uniformMatrix4fv(u.uView, false, view); if (part) gl.uniformMatrix4fv(u.uPart, false, part); if (off) gl.uniform3fv(u.uOff, off); }
  draw(g, s, by = 1, run = null) { const gl = this.gl; if (g.u.uGrow) gl.uniform1f(g.u.uGrow, s.grow * by); gl.bindVertexArray(s.vao); if (run) gl.drawElements(gl.TRIANGLES, run[2], s.type, run[1] * s.wide); else gl.drawElements(gl.TRIANGLES, s.n, s.type, 0); }
  // Triangles as Capstan gives them, seven numbers each, onto a plane.
  sheet_of(l) { const n = l[0] / 7, d = new ArrayBuffer(n * 36), f = new Float32Array(d), c = new Uint32Array(d); for (let i = 0; i < n; i++) { const o = i * 7 + 1, h = l[o + 6], hue = (h >> 16 & 255) | (h & 0xFF00) | ((h & 255) << 16) | 0xFF000000; for (let k = 0; k < 3; k++) { const q = (i * 3 + k) * 3; f[q] = l[o + k * 2]; f[q + 1] = l[o + k * 2 + 1]; c[q + 2] = hue; } } return { d, n: n * 3 }; }
  drawn(l, view, o, r, u) { const gl = this.gl, s = this.sheet_of(l), g = this.glass; this.use(g, view); gl.uniform3fv(g.u.uO, o); gl.uniform3fv(g.u.uR, r); gl.uniform3fv(g.u.uU, u); gl.bindVertexArray(this.sheet); gl.bindBuffer(gl.ARRAY_BUFFER, this.sheet_); gl.bufferData(gl.ARRAY_BUFFER, s.d, gl.DYNAMIC_DRAW); gl.drawArrays(gl.TRIANGLES, 0, s.n); }

  /* One picture. s: { place, back, up, left, gear, flaps, stick:[pull, roll], push, throttle, lever_flaps, wheels, spin, seconds, outside, eye:[x y z], way:[x y z], over:[x y z], field, gates, gate, glass(which), map } */
  frame(s, dt = 0) {
    const gl = this.gl, c = this.canvas, w = Math.max(2, Math.round(c.clientWidth * this.scale)), h = Math.max(2, Math.round(c.clientHeight * this.scale)); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } this.now = null; this.eye_ = s.eye; this.time = s.seconds;
    const eye = s.eye, rel = V.add(s.place, eye, -1), her = M.mul(M.basis(s.back, s.up, s.left, rel), M.move(-PIVOT[0] / 1000, -PIVOT[1] / 1000, 0)), C = this.country; C.attend(eye, s.way, dt);
    // The light's own view of her, for shadows on her, in her and under her.
    const light = M.look(V.add([0, 0, 0], SUN, -1), [0, 1, 0]); this.shadow = M.mul(M.mul(M.box(s.wreck ? 13 : 7.6, -60, 60), light), M.move(-rel[0], -rel[1], -rel[2]));
    const wreck = s.wreck, parts = wreck ? wreck.parts(this, eye) : this.parts(s, her), side = this.shade_size; gl.activeTexture(gl.TEXTURE0 + UNIT.uDark); gl.bindTexture(gl.TEXTURE_2D, null); gl.bindFramebuffer(gl.FRAMEBUFFER, this.shade); gl.viewport(0, 0, side, side); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthRange(0, 1); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT); for (const [shape, m, , run, dents, , , hold] of parts) { this.use(this.none, this.shadow, m, [0, 0, 0]); this.dented(this.none, dents); this.held(this.none, hold); this.draw(this.none, shape, 1, run); } this.held(this.none, null);
    this.film.open(w, h); gl.viewport(0, 0, w, h); C.hold(); const put = (n, kind, t) => { gl.activeTexture(gl.TEXTURE0 + UNIT[n]); gl.bindTexture(kind, t); }; put('uDark', gl.TEXTURE_2D, this.dark); put('skymap', gl.TEXTURE_2D, this.air.map); put('skysoft', gl.TEXTURE_2D, this.air.soft); put('look', gl.TEXTURE_2D_ARRAY, this.grain.look); put('feel', gl.TEXTURE_2D_ARRAY, this.grain.feel); put('uFacing', gl.TEXTURE_2D, C.pics[1]); put('uLeaves', gl.TEXTURE_2D, C.pics[0]);
    const turn = M.look(s.way, s.over), wide = w / h, view = M.mul(M.lens(s.field, wide, 1.2, 160000), turn), nearest = s.outside ? .4 : .06, close = M.mul(M.lens(s.field, wide, nearest, 160), turn), still = M.move(0, 0, 0), zero = [0, 0, 0], off = [-eye[0], -eye[1], -eye[2]];
    gl.clear(gl.DEPTH_BUFFER_BIT); gl.depthRange(FRONT, 1); C.draw(s, view); if (wreck) wreck.felled(this, view, eye);
    const t = this.solid; this.use(t, view, still, off); gl.uniform1i(t.u.uFar, 1); gl.uniform1i(t.u.uInside, 0); gl.uniform1f(t.u.uClear, 0); gl.uniform1f(t.u.uHurt, -1); this.dented(t, null);
    if (Math.hypot(eye[0], eye[2]) < 14000) { gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-3, -8); this.draw(t, this.shapes.paint); gl.disable(gl.POLYGON_OFFSET_FILL); this.draw(t, this.shapes.building0); if (Math.hypot(eye[0], eye[2]) < 4000 && this.shapes.building1) this.draw(t, this.shapes.building1); }
    for (const [x, z] of C.pylons) if (Math.hypot(x - eye[0], z - eye[2]) < 4500) { this.use(t, null, null, [x - eye[0], C.height(x, z) - eye[1], z - eye[2]]); this.draw(t, this.pylon); }
    // The sky goes where nothing has been drawn.
    gl.depthFunc(gl.LEQUAL); gl.depthMask(false); this.use(this.sky); gl.uniformMatrix4fv(this.sky.u.uBack, false, M.flip(view)); gl.bindVertexArray(this.whole.vao); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthFunc(gl.LESS);
    // The gates: the next one bright, the one after it faint.
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); for (let i = Math.min(s.gate + 1, s.gates.length - 1); i >= s.gate && i >= 0; i--) { const q = s.gates[i], p = i ? s.gates[i - 1] : [1500, 0, 0], d = V.unit([q[0] - p[0], 0, q[2] - p[2]]), a = s.gates[i + 1] ? V.unit(V.add(d, V.unit([s.gates[i + 1][0] - q[0], 0, s.gates[i + 1][2] - q[2]]))) : d; this.use(this.gate, view, M.basis(a, [0, 1, 0], V.cross(a, [0, 1, 0]), [0, 0, 0]), V.add(q, eye, -1)); gl.uniform4fv(this.gate.u.uHue, i === s.gate ? [1, .30, .03, .95] : [1, .6, .25, .30]); this.draw(this.gate, this.ring, s.hoop / 100); }
    if (s.gate < s.gates.length) { gl.uniform4f(this.gate.u.uHue, .25, .85, 1, .75); for (const [q, d] of this.trail(s.gates, s.gate)) { const r = V.add(q, eye, -1), far = Math.hypot(...r); if (far < 40 || far > 3200 || V.dot(d, V.add(q, s.place, -1)) < 0) continue; this.use(this.gate, view, M.basis(d, [0, 1, 0], V.cross(d, [0, 1, 0]), [0, 0, 0]), r); this.draw(this.gate, this.ring, .05 + far * 2e-5); } } gl.depthMask(true); gl.disable(gl.BLEND);
    if (wreck) this.wrecked(s, view, parts); else {
    // Herself, in a slice of the depths kept for what is close.
    gl.depthRange(0, FRONT); this.use(t, close, her, zero); gl.uniform1i(t.u.uFar, 0); gl.uniform1f(t.u.uLean, .0009); gl.uniform3fv(t.u.uHigh, [2100, 0, 0]);
    for (const [shape, m, inside, , , , , hold] of parts) { gl.uniform1i(t.u.uInside, inside ? 1 : 0); this.use(t, null, m); this.held(t, hold); this.draw(t, shape); } this.held(t, null);
    if (!s.outside) this.screens(s, close, her);
    gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); gl.depthMask(false);
    const hub = this.pins.whirl0, d = this.disc; this.use(d, close, M.mul(her, M.move(hub[0] / 1000, hub[1] / 1000, 0)), zero); gl.uniform1f(d.u.uAlpha, s.outside ? .55 : .055); this.draw(d, this.whole);
    this.use(t, close, her, zero); gl.uniform1i(t.u.uFar, 0); gl.uniform1i(t.u.uInside, 0); if (s.outside) { gl.uniform1f(t.u.uClear, .20); this.draw(t, this.shapes.lid); } else { gl.uniform1f(t.u.uClear, .012); this.draw(t, this.shapes.clear); } gl.uniform1f(t.u.uClear, 0);
    if (!s.outside) this.head_up(s, close, her); }
    gl.disable(gl.BLEND); gl.depthMask(true); gl.depthRange(0, 1); gl.bindVertexArray(null); const up = Math.tan(s.field / 2);
    this.film.close([{ at: [0, 0, w, h], lens: [1.2, 160000, up * wide, up] }], { front: FRONT, held: [nearest, 160], exposure: 1.0, glow: .05, grainy: s.seconds, contrast: 1.14 }); this.now = null;
  }
  // An arm or a leg, and how what it holds has moved: { by: a matrix, from, to }, mm.
  held(g, h) { const gl = this.gl; if (!g.held_ && !h) return; g.held_ = !!h; gl.uniform1i(g.u.uHeld, h ? 1 : 0); if (h) { gl.uniformMatrix4fv(g.u.uHold, false, h.by); gl.uniform3fv(g.u.uFrom, h.from); gl.uniform3fv(g.u.uTo, h.to); } }
  dented(g, l) { const gl = this.gl, n = l ? Math.min(l.at.length / 4, 10) : 0; if (g.dents_ === 0 && !n) return; g.dents_ = n; gl.uniform1i(g.u.uDents, n); if (n) { gl.uniform4fv(g.u.uDent, l.at, 0, n * 4); gl.uniform3fv(g.u.uPush, l.push, 0, n * 3); } }
  // What is left of her, among the trees and buildings and behind them; then the dust.
  wrecked(s, view, parts) {
    const gl = this.gl, t = this.solid, zero = [0, 0, 0]; this.use(t, view, null, zero); gl.uniform1i(t.u.uFar, 0); gl.uniform1f(t.u.uLean, .0012); gl.uniform3fv(t.u.uHigh, [2100, 0, 0]);
    for (const [shape, m, inside, run, dents, hurt, clear] of parts) if (!clear) { gl.uniform1i(t.u.uInside, inside ? 1 : 0); gl.uniform1f(t.u.uHurt, hurt); this.dented(t, dents); this.use(t, null, m); this.draw(t, shape, 1, run); } gl.uniform1i(t.u.uInside, 0);
    gl.enable(gl.BLEND); gl.depthMask(false); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); gl.uniform1f(t.u.uClear, .20); for (const [shape, m, , run, dents, hurt, clear] of parts) if (clear) { gl.uniform1f(t.u.uHurt, hurt); this.dented(t, dents); this.use(t, null, m); this.draw(t, shape, 1, run); } gl.uniform1f(t.u.uClear, 0); gl.uniform1f(t.u.uHurt, -1); this.dented(t, null);
    s.wreck.dust(this, s, view);
  }
  // Figures on the glass, far off so that they lie on what they speak of; seen only through the glass itself.
  head_up(s, close, her) {
    // Twice over: first in dark, a little to one side, so that the green can be read against a bright sky.
    const gl = this.gl, k = 1e-4 * 40, ahead = V.add([0, 0, 0], s.back, -40), o = V.add(V.add(ahead, s.left, 1900 * k), s.up, -1700 * k), u = this.glass.u, lines = s.glass(6); gl.disable(gl.DEPTH_TEST); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); this.use(this.glass, close); gl.uniform1i(u.uMap, 0);
    for (const [aside, down, glow, alpha] of [[9, 9, 0, .5], [-5, 0, 1.6, 1], [5, 0, 1.6, 1]]) { gl.uniform1f(u.uGlow, glow); gl.uniform1f(u.uAlpha, alpha); this.drawn(lines, close, V.add(V.add(o, s.left, -aside * k), s.up, -down * k), s.left.map(v => -v * k), s.up.map(v => v * k)); } gl.enable(gl.DEPTH_TEST);
  }
  // Little rings to follow from one gate to the next, on a smooth curve through them all, every 160 m or so.
  trail(gates, i) {
    if (this.trail_ && this.trail_.i === i && this.trail_.of === gates) return this.trail_.l; const g = [[900, 6, 0], [-900, 60, 0], ...gates, [1300, 10, 0]], k = i + 2, [a, b, c, d] = [g[k - 2], g[k - 1], g[k], g[k + 1]], l = [], n = Math.round(Math.hypot(...V.add(c, b, -1)) / 160);
    const at = t => [0, 1, 2].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t)); for (let q = 1; q < n; q++) { const p = at(q / n), e = at(q / n + .01); p[1] = Math.max(p[1], this.country.height(p[0], p[2]) + 60); l.push([p, V.unit(V.add(e, p, -1))]); } this.trail_ = { i, of: gates, l }; return l;
  }
  // Everything solid of hers, each with where it has moved to.
  parts(s, her) {
    const S = this.shapes, P = this.pins, l = [], at = n => P[n].map(v => v / 1000), put = (n, m, inside, hold) => { if (S[n]) l.push([S[n], m ? M.mul(her, m) : her, inside, null, null, 0, false, hold]); };
    put('skin'); put('fine'); put('cockpit', null, true); put('rear', null, true); const [pull, roll] = s.stick;
    const stick = p => M.mul(M.turn(-pull * .20, [0, 0, 1], p), M.turn(roll * .20, [1, 0, 0], p)); put('stick', stick(at('stick')), true); if (S.rear_stick) put('rear_stick', stick(V.add(at('stick'), [1.42, .09, 0])), true);
    put('lever', M.turn(.42 - s.throttle * .95, [0, 0, -1], at('lever')), true); put('flap_lever', M.turn(.30 - s.lever_flaps * .6, [0, 0, 1], at('flap_lever')), true); put('wheel_lever', M.turn(s.wheels ? -.42 : .42, [0, 0, 1], at('wheel_lever')), true);
    put('left_pedal', M.move(s.push * .06, 0, 0), true); put('right_pedal', M.move(-s.push * .06, 0, 0), true);
    if (s.gear > .02) { const up = 1 - s.gear; put('left_leg', M.turn(up * 1.5, [1, 0, 0], at('left_leg'))); put('right_leg', M.turn(-up * 1.5, [1, 0, 0], at('right_leg'))); put('nose_leg', M.turn(up * 1.5, [0, 0, 1], at('nose_leg'))); }
    // The pilot from the seat is what a pilot sees: arms, legs and lap, and not the head it is seen from.
    const both = pull || roll ? 1 : 0, lever = M.turn(.42 - s.throttle * .95, [0, 0, -1], at('lever')), feet = [M.move(s.push * .06, 0, 0), M.move(-s.push * .06, 0, 0)]; for (const [who, x, y] of [['pilot', 0, 0], ['mate', 1.42, .09]]) { const q = this.limbs[who], aft = n => V.add(at(n), [x, y, 0]); if (!q) continue; put(who, null, true); if (who !== 'pilot' || s.outside) put(who + '_head', null, true);
      [who === 'pilot' ? lever : null, both ? stick(aft('stick')) : null, ...(who === 'pilot' ? feet : [null, null])].forEach((by, i) => put(`${who}_${i}`, null, true, by && { by, from: q.slice(i * 6, i * 6 + 3), to: q.slice(i * 6 + 3, i * 6 + 6) })); }
    if (s.outside) put('cord'); return l;
  }
  screens(s, view, her) {
    const gl = this.gl, g = this.glass, into = p => [0, 1, 2].map(r => (her[r] * p[0] + her[4 + r] * p[1] + her[8 + r] * p[2]) / 1000), from = [her[12], her[13], her[14]]; gl.depthMask(false); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-1, -4); this.use(g, view); gl.uniform1f(g.u.uAlpha, 1); gl.uniform1f(g.u.uGlow, 1.15); gl.uniform4f(g.u.uFar4, ...this.country.box.far);
    this.panes.forEach((p, i) => { const o = V.add(into(p.at), from), r = into(p.right), u = into(p.up); if (i === 0) { gl.uniform1i(g.u.uMap, 1); gl.uniform4fv(g.u.uHere, [s.place[0], s.place[2], Math.floor(s.map / 1520) + 1, 0]); this.drawn([14, 0, 0, 1520, 0, 1520, 2030, 0, 0, 0, 1520, 2030, 0, 2030, 0], view, o, r, u); gl.uniform1i(g.u.uMap, 0); } this.drawn(s.glass(i), view, o, r, u); });
    gl.disable(gl.POLYGON_OFFSET_FILL); gl.depthMask(true);
  }
}
