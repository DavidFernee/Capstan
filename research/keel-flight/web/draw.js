// Draws the flight: WebGL2 and nothing else. It knows shapes, light and places, and no rule of the game.
// World: metres, x south, y up, z west. She is given by where she is and three directions: back, up, left.
'use strict';
const COMMON = `#version 300 es
precision highp float; precision highp int;
uniform vec3 uSun; uniform mat4 uShade; uniform highp sampler2D uDark;
const vec3 SUNLIGHT = vec3(3.1, 2.8, 2.35), SKYLIGHT = vec3(.50, .66, .92), BOUNCE = vec3(.34, .30, .22);
vec3 heaven(vec3 d) {
  float h = max(d.y, 0.); vec3 c = mix(vec3(.46, .62, .80), vec3(.07, .20, .52), pow(h, .50)); c = mix(c, vec3(.62, .68, .72), exp(-h * 10.) * .7);
  float s = max(dot(d, uSun), 0.); return c + vec3(1., .82, .55) * (pow(s, 6.) * .10 + pow(s, 90.) * .35);
}
vec3 shown(vec3 c) { c *= .92; c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
vec3 hazed(vec3 c, vec3 way, float far) { float k = 1. - exp(-pow(far / 26000., 1.15)); return mix(c, heaven(normalize(vec3(way.x, max(way.y, .012) , way.z))) * .97, k); }
float lit(vec3 p, float lean) {
  vec4 q = uShade * vec4(p, 1.); vec3 s = q.xyz * .5 + .5; if (s.x < .002 || s.y < .002 || s.x > .998 || s.y > .998 || s.z > 1.) return 1.;
  float one = 1. / 2048., sum = 0., near = s.z - lean; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) sum += step(near, texture(uDark, s.xy + vec2(i, j) * one).r); return sum / 9.;
}
float dice(vec2 p) { p = fract(p * vec2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float lumps(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y); }
vec3 unfold(vec2 e) { vec3 n = vec3(e.x, 1. - abs(e.x) - abs(e.y), e.y); if (n.y < 0.) n.xz = (1. - abs(n.zx)) * vec2(n.x < 0. ? -1. : 1., n.z < 0. ? -1. : 1.); return normalize(n); }
`;
const VERT = COMMON + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec4 aPaint; layout(location=3) in vec4 aPlace;
uniform mat4 uView; uniform mat4 uPart; uniform vec3 uOff; uniform float uGrow; uniform bool uMany;
out vec3 vAt; out vec3 vLook; out vec4 vPaint; out vec3 vOwn;
void main() {
  vec3 p = aAt, n = unfold(aLook); vPaint = vec4(pow(aPaint.rgb / 255., vec3(2.2)), aPaint.a);
  if (uMany) { float a = aPlace.x * 7.13 + aPlace.y * 3.7, c = cos(a), s = sin(a), k = aPlace.w; p = vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c) * k; n = vec3(n.x * c - n.z * s, n.y, n.x * s + n.z * c); p += aPlace.xzy; float t = fract(a * 1.37); vPaint.rgb *= .72 + .55 * t; vPaint.r *= .86 + .3 * fract(a * 5.1); }
  vOwn = p; vec4 w = uPart * vec4(p * uGrow, 1.); vAt = w.xyz + uOff; vLook = mat3(uPart) * n; gl_Position = uView * vec4(vAt, 1.);
}`;
// Things: paint, metal, cloth and glass, lit by the sun, the sky and the ground.
const FRAG = COMMON + `
in vec3 vAt; in vec3 vLook; in vec4 vPaint; in vec3 vOwn; out vec4 oOut; uniform bool uInside; uniform float uClear; uniform vec3 uHigh; uniform float uLean; uniform bool uFar;
void main() {
  vec3 n = normalize(vLook), e = normalize(-vAt); if (dot(n, e) < 0.) n = -n; int m = int(vPaint.a + .5); vec3 c = vPaint.rgb;
  float rough = .45, shine = .04; if (m == 6 || m == 44) { rough = .35; shine = .30; } if (m == 17) { rough = .95; shine = .015; } if (m == 8) { rough = .08; shine = .06; } if (m >= 40 && m <= 42) { rough = .28; shine = .05; } if (uFar) { rough = .9; shine = .02; }
  float sun = max(dot(n, uSun), 0.), dark = uFar ? 1. : lit(vAt + n * .012, uLean); float up = n.y * .5 + .5; vec3 sky = mix(BOUNCE, SKYLIGHT, up);
  float open = 1.; if (uInside) { float d = clamp((uHigh.x - vOwn.y) / 900., 0., 1.); open = mix(1., .46, sqrt(d)); sky = mix(sky, vec3(dot(sky, vec3(.33))), .55); }
  vec3 h = normalize(uSun + e); float g = pow(max(dot(n, h), 0.), 2. / (rough * rough + .004)) * .18 / (rough * rough + .02); float f = shine + (1. - shine) * pow(1. - max(dot(n, e), 0.), 5.) * (1. - rough);
  vec3 r = reflect(-e, n); vec3 mirror = r.y > 0. ? heaven(r) : BOUNCE * .5;
  vec3 o = c * (SUNLIGHT * sun * dark + sky * open) * (m == 6 ? .75 : 1.) + mirror * f * open + SUNLIGHT * g * shine * dark * sun * 6.;
  if (uClear > 0.) { float a = uClear + f * .8; oOut = vec4(shown(mirror * .9 + SUNLIGHT * g * .02 * dark), clamp(a, 0., .55)); return; }
  oOut = vec4(shown(uFar ? hazed(o, -e, length(vAt)) : o), 1.);
}`;
// The country: three pictures of it laid one inside another, and what is too fine for them made up on the spot.
const LAND = COMMON + `
in vec3 vAt; in vec3 vLook; in vec4 vPaint; in vec3 vOwn; out vec4 oOut; uniform vec3 uEye; uniform sampler2D uFarMap, uField, uRunway; uniform bool uFlat; uniform float uTime;
void main() {
  vec3 w = vAt + uEye; vec2 p = w.xz; float far = length(vAt); vec3 e = -vAt / far, n = normalize(vLook); if (n.y < 0.) n = -n;
  vec3 c = texture(uFarMap, (p - vec2(-18000., -16000.)) / vec2(33204., 32008.7)).rgb;
  vec2 f = (p - vec2(-3000., -2500.)) / vec2(6000., 5100.); vec2 edge = min(f, 1. - f) * 40.; float in_ = clamp(min(edge.x, edge.y), 0., 1.); vec3 c2 = texture(uField, f).rgb; c = mix(c, c2, in_);
  if (abs(p.x) < 1599.9 && abs(p.y) < 49.) { float a = p.x + 1600., row = floor(a / 800.); vec3 c3 = texture(uRunway, vec2(fract(a / 800.), (row + (p.y + 50.) / 100.) / 4.)).rgb; c = mix(c, c3, clamp((49. - abs(p.y)) * .5, 0., 1.)); }
  c *= c; float wet = smoothstep(1.02, 1.5, c.b / (c.r + .004)) * step(w.y, .5);
  // clods, tufts and stones, each size only while it can be told from a blur
  float fine = 0.; fine += (lumps(p * 9.) - .5) * .9 * (1. - smoothstep(8., 40., far)); fine += (lumps(p * 2.3) - .5) * .6 * (1. - smoothstep(40., 190., far)); fine += (lumps(p * .45) - .5) * .42 * (1. - smoothstep(200., 1300., far)); fine += (lumps(p * .06) - .5) * .30 * (1. - smoothstep(2000., 9000., far));
  bool hard = abs(p.x) < 1754. && abs(p.y) < 23.5; if (hard) fine *= .35; c *= 1. + fine * (1. - wet);
  if (w.y > 2.) c *= .75 + .5 * lumps(p * .03 + w.y * .02);
  float dark = lit(vAt + vec3(0., .01, 0.), .0006); vec3 o = c * .74 * (SUNLIGHT * max(dot(n, uSun), 0.) * dark + SKYLIGHT);
  if (wet > .01) { vec2 q = p * .09 + uTime * .25; float k = 1. - smoothstep(500., 7000., far); vec3 r = normalize(vec3((lumps(q) + lumps(q * 2.7 + 9.) - 1.) * .10 * k, 1., (lumps(q + 40.) + lumps(q * 2.7 + 70.) - 1.) * .10 * k)); vec3 d = reflect(-e, r); d.y = abs(d.y); float fr = .02 + .98 * pow(1. - max(dot(r, e), 0.), 5.); o = mix(o, mix(o * .9, heaven(d), min(fr, .75)) + SUNLIGHT * pow(max(dot(d, uSun), 0.), 180.) * .8, wet); }
  // The shadows of clouds drift over it.
  float cl = smoothstep(.52, .74, lumps((p + uTime * 9.) * .00042) * .65 + lumps((p + uTime * 9.) * .0017) * .35); o *= 1. - .34 * cl;
  oOut = vec4(shown(hazed(o, -e, far)), 1.);
}`;
const SKY_V = `#version 300 es
out vec2 vP; void main() { vP = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); gl_Position = vec4(vP, 1., 1.); }`;
const SKY_F = COMMON + `
in vec2 vP; out vec4 oOut; uniform mat4 uBack; uniform vec3 uEye; uniform float uTime;
float cloud(vec2 p) { float s = 0., a = .5; for (int i = 0; i < 5; i++) { s += a * lumps(p); p = p * 2.13 + 7.1; a *= .5; } return s; }
void main() {
  vec4 q = uBack * vec4(vP, 1., 1.); vec3 d = normalize(q.xyz / q.w); vec3 c = heaven(d); float s = dot(d, uSun); c += vec3(1., .93, .8) * smoothstep(.99990, .99997, s) * 40.;
  if (d.y > .015) { float t = (2600. - min(uEye.y, 2000.)) / d.y; vec2 p = (uEye.xz + d.xz * t + uTime * 9.) * .00042; float k = cloud(p), cover = smoothstep(.50, .72, k); float inner = smoothstep(.50, .95, cloud(p + uSun.xz * .12)); vec3 w = mix(vec3(1.12, 1.08, 1.02), vec3(.50, .56, .66), inner) + vec3(1., .8, .5) * pow(max(s, 0.), 8.) * .5; float seen = cover * exp(-t / 34000.) * smoothstep(.015, .08, d.y); c = mix(c, w, seen * .88); }
  oOut = vec4(shown(c), 1.);
}`;
// Flat shapes that give their own light: the screens, the head-up display, the gates.
const GLASS_V = `#version 300 es
precision highp float; layout(location=0) in vec2 aAt; layout(location=1) in vec4 aHue; uniform mat4 uView; uniform vec3 uO, uR, uU; out vec4 vHue; out vec2 vP;
void main() { vHue = aHue; vP = aAt; gl_Position = uView * vec4(uO + uR * aAt.x + uU * aAt.y, 1.); }`;
const GLASS_F = `#version 300 es
precision highp float; in vec4 vHue; in vec2 vP; out vec4 oOut; uniform float uAlpha; uniform bool uMap; uniform vec4 uHere; uniform sampler2D uFarMap;
void main() { if (uMap) { if (vP.y < 170.) discard; vec2 p = vec2(uHere.x + (1100. - vP.y) * uHere.z, uHere.y + (760. - vP.x) * uHere.z); vec3 c = texture(uFarMap, (p - vec2(-18000., -16000.)) / vec2(33204., 32008.7)).rgb; float wet = smoothstep(1.05, 1.4, c.b / (c.r + .01)); c = mix(vec3(dot(c, vec3(.4, .5, .1))) * vec3(.62, .78, .55), vec3(.05, .17, .30), wet); oOut = vec4(c, 1.); return; } oOut = vec4(vHue.rgb, uAlpha); }`;
const GATE_F = `#version 300 es
precision highp float; in vec3 vAt; in vec3 vLook; in vec4 vPaint; in vec3 vOwn; out vec4 oOut; uniform vec4 uHue;
void main() { float k = .55 + .45 * abs(dot(normalize(vLook), normalize(vAt))); oOut = vec4(uHue.rgb * k, uHue.a * exp(-length(vAt) / 14000.)); }`;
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
const SUN = V.unit([-.42, .60, .68]), PIVOT = [4350, 1450, 0];

async function unpack(bytes) {
  const all = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const end = all.indexOf(10), index = JSON.parse(new TextDecoder().decode(all.subarray(0, end))), base = end + 1; return { index, base, buffer: all.buffer };
}
class Painter {
  constructor(canvas, pack, pictures) {
    const gl = this.gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' }); if (!gl) throw new Error('no WebGL 2');
    this.canvas = canvas; this.pack = pack; this.shapes = {}; this.scale = 1;
    this.solid = this.program(VERT, FRAG); this.land = this.program(VERT, LAND); this.sky = this.program(SKY_V, SKY_F); this.glass = this.program(GLASS_V, GLASS_F); this.gate = this.program(VERT, GATE_F); this.disc = this.program(VERT, DISC_F); this.none = this.program(VERT, NONE_F);
    const soft = gl.getExtension('EXT_texture_filter_anisotropic'); this.maps = pictures.map((p, i) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, p); gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); const w = i === 0 ? gl.MIRRORED_REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, w); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, w); if (i === 2) gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 3); if (soft) gl.texParameterf(gl.TEXTURE_2D, soft.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(16, gl.getParameter(soft.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); return t; });
    for (const [n, e] of Object.entries(pack.index)) if (e[0] === 'shape') this.shapes[n] = this.shape(e);
    this.trees = this.many(this.list('trees'), this.tree()); this.houses = this.many(this.list('houses'), this.house()); this.plain = this.ground(); this.ring = this.hoop(); this.whole = this.square();
    this.dark = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.dark); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, 2048, 2048); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.shade = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.shade); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.dark, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    this.panes = []; const p = this.list('panes'); for (let i = 0; i < p.length; i += 12) this.panes.push({ at: [p[i], p[i + 1], p[i + 2]], right: [p[i + 3] / 65536, p[i + 4] / 65536, p[i + 5] / 65536], up: [p[i + 6] / 65536, p[i + 7] / 65536, p[i + 8] / 65536] }); this.eye = Array.from(this.list('eye'));
    this.pins = {}; for (const n of ['stick', 'lever', 'wheel_lever', 'flap_lever', 'left_pedal', 'right_pedal', 'left_leg', 'right_leg', 'nose_leg', 'whirl0']) this.pins[n] = Array.from(this.list(n + '_pin')).slice(0, 3);
    this.sheet = gl.createVertexArray(); gl.bindVertexArray(this.sheet); this.sheet_ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.sheet_); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 12, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 12, 8); gl.bindVertexArray(null);
  }
  program(v, f) {
    const gl = this.gl, p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(k); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return { p, u };
  }
  list(n) { const [, many, size, at] = this.pack.index[n]; const T = size === 2 ? Int16Array : Int32Array; const o = this.pack.base + at; return new T(this.pack.buffer.slice(o, o + many * size)); }
  shape([, corners, n, size, wide, at, look, paint, index]) {
    const gl = this.gl, b = this.pack.base, d = this.pack.buffer, vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const load = (kind, data) => { gl.bindBuffer(kind, gl.createBuffer()); gl.bufferData(kind, data, gl.STATIC_DRAW); };
    load(gl.ARRAY_BUFFER, new Uint8Array(d, b + at, corners * 3 * size)); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, size === 4 ? gl.FLOAT : gl.SHORT, false, 0, 0);
    load(gl.ARRAY_BUFFER, new Uint8Array(d, b + look, corners * 4)); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.SHORT, true, 0, 0);
    load(gl.ARRAY_BUFFER, new Uint8Array(d, b + paint, corners * 4)); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, false, 0, 0);
    load(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(d, b + index, n * wide)); gl.bindVertexArray(null); return { vao, n, type: wide === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, grow: size === 4 ? 1 : .001 };
  }
  // A shape made here: corners as x y z, look (x y z), colour and stuff.
  made(rows, order) {
    const gl = this.gl, vao = gl.createVertexArray(), n = rows.length, at = new Float32Array(n * 3), look = new Int16Array(n * 2), hue = new Uint8Array(n * 4);
    rows.forEach((r, i) => { at.set(r.slice(0, 3), i * 3); let [x, y, z] = r.slice(3, 6); const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let a = x / s, b = z / s; if (y < 0) { const c = (1 - Math.abs(b)) * (a < 0 ? -1 : 1); b = (1 - Math.abs(a)) * (b < 0 ? -1 : 1); a = c; } look.set([a * 32767, b * 32767], i * 2); hue.set([r[6] >> 16 & 255, r[6] >> 8 & 255, r[6] & 255, r[7]], i * 4); });
    gl.bindVertexArray(vao); const load = (d, i, k, t, unit) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, k, t, unit, 0, 0); };
    load(at, 0, 3, gl.FLOAT, false); load(look, 1, 2, gl.SHORT, true); load(hue, 2, 4, gl.UNSIGNED_BYTE, false); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(order), gl.STATIC_DRAW); gl.bindVertexArray(null); return { vao, n: order.length, type: gl.UNSIGNED_SHORT, grow: 1 };
  }
  // A gum tree one unit high: a trunk and three ragged clumps.
  tree() {
    const r = [], o = []; let seed = 7; const chance = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2, c = Math.cos(a), s = Math.sin(a); r.push([c * .025, 0, s * .025, c, 0, s, 0x8D8070, 17], [c * .012 + .03, .6, s * .012, c, 0, s, 0x8D8070, 17]); } for (let i = 0; i < 4; i++) { const a = i * 2, b = (i + 1) % 4 * 2; o.push(a, b, a + 1, b, b + 1, a + 1); }
    for (const [cx, cy, cz, k, h] of [[.02, .78, 0, .24, .20], [.17, .60, .08, .20, .15], [-.15, .64, -.10, .20, .15], [.01, .55, -.17, .17, .13]]) { const at = r.length, n = 6; r.push([cx, cy + h, cz, 0, 1, 0, 0x47532C, 17]); for (let j = 0; j < 2; j++) for (let i = 0; i < n; i++) { const a = (i + j * .5) * 2 * Math.PI / n, w = k * (.62 + .7 * chance()), y = (j ? -.35 : .4) + chance() * .5 - .25; r.push([cx + Math.cos(a) * w, cy + y * h, cz + Math.sin(a) * w, Math.cos(a), j ? -.1 : .7, Math.sin(a), j ? 0x272F16 : 0x414C25, 17]); } r.push([cx, cy - h * .7, cz, 0, -1, 0, 0x1B2010, 17]);
      for (let i = 0; i < n; i++) { const a = at + 1 + i, b = at + 1 + (i + 1) % n; o.push(at, a, b, a, a + n, b, b, a + n, b + n, a + n, at + 1 + 2 * n, b + n); } }
    return this.made(r, o);
  }
  // A house, one unit to the ridge.
  house() {
    const r = [], o = [], quad = (p, n, c) => { const k = r.length; for (const q of p) r.push([...q, ...n, c, 17]); o.push(k, k + 1, k + 2); if (p.length > 3) o.push(k, k + 2, k + 3); }; const w = 1.5, d = 1.05, h = .56, wall = 0xD9D2C4, roof = 0x8A5140;
    for (const s of [-1, 1]) { quad([[-w, 0, s * d], [w, 0, s * d], [w, h, s * d], [-w, h, s * d]], [0, 0, s], wall); quad([[s * w, 0, -d], [s * w, 0, d], [s * w, h, d], [s * w, h, -d]], [s, 0, 0], wall); quad([[s * w, h, -d], [s * w, h, d], [s * w, 1, 0]], [s, 0, 0], wall); quad([[-w - .1, h - .04, s * (d + .12)], [w + .1, h - .04, s * (d + .12)], [w + .1, 1, 0], [-w - .1, 1, 0]], [0, .9, s * .42], roof); }
    return this.made(r, o);
  }
  // Stood about the country, sorted into squares so that only near ones are drawn.
  many(l, one) {
    const gl = this.gl, side = 1500, cells = new Map(); for (let i = 0; i < l.length; i += 4) { const x = l[i] / 10, z = l[i + 1] / 10, k = Math.floor(x / side) + ',' + Math.floor(z / side); if (!cells.has(k)) cells.set(k, { x: (Math.floor(x / side) + .5) * side, z: (Math.floor(z / side) + .5) * side, l: [] }); cells.get(k).l.push(x, z, l[i + 2] / 10, l[i + 3] / 10); }
    const all = new Float32Array(l.length); let at = 0; const squares = []; for (const c of cells.values()) { all.set(c.l, at); squares.push({ x: c.x, z: c.z, at: at * 4, n: c.l.length / 4 }); at += c.l.length; }
    const b = gl.createBuffer(); gl.bindVertexArray(one.vao); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW); gl.enableVertexAttribArray(3); gl.vertexAttribDivisor(3, 1); gl.bindVertexArray(null); return { one, b, squares };
  }
  ground() { const r = [], o = [], n = 24, reach = 90000; const at = i => { const t = i / n * 2 - 1; return Math.sign(t) * Math.pow(Math.abs(t), 4) * reach; }; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) r.push([at(i), 0, at(j), 0, 1, 0, 0, 0]); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const k = j * (n + 1) + i; o.push(k, k + n + 1, k + 1, k + 1, k + n + 1, k + n + 2); } return this.made(r, o); }
  hoop() { const r = [], o = [], n = 64, m = 6; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i / n * 2 * Math.PI, b = j / m * 2 * Math.PI, w = 100 + 2.6 * Math.cos(b); r.push([2.6 * Math.sin(b), Math.cos(a) * w, Math.sin(a) * w, Math.sin(b), Math.cos(a) * Math.cos(b), Math.sin(a) * Math.cos(b), 0, 0]); const k = i * m + j, l = (i + 1) % n * m; o.push(k, l + j, i * m + (j + 1) % m, i * m + (j + 1) % m, l + j, l + (j + 1) % m); } return this.made(r, o); }
  square() { return this.made([[0, -1.25, -1.25], [0, 1.25, -1.25], [0, 1.25, 1.25], [0, -1.25, 1.25]].map(p => [...p, 1, 0, 0, 0, 0]), [0, 1, 2, 0, 2, 3]); }

  use(g, view, part, off) { const gl = this.gl, u = g.u; if (this.now !== g) { gl.useProgram(g.p); this.now = g; if (u.uSun) gl.uniform3fv(u.uSun, SUN); if (u.uDark) gl.uniform1i(u.uDark, 3); if (u.uShade) gl.uniformMatrix4fv(u.uShade, false, this.shadow); if (u.uMany) gl.uniform1i(u.uMany, 0); } if (view) gl.uniformMatrix4fv(u.uView, false, view); if (part) gl.uniformMatrix4fv(u.uPart, false, part); if (off) gl.uniform3fv(u.uOff, off); }
  draw(g, s) { const gl = this.gl; if (g.u.uGrow) gl.uniform1f(g.u.uGrow, s.grow); gl.bindVertexArray(s.vao); gl.drawElements(gl.TRIANGLES, s.n, s.type, 0); }
  // Triangles as Capstan gives them, seven numbers each, onto a plane.
  sheet_of(l) { const n = l[0] / 7, d = new ArrayBuffer(n * 36), f = new Float32Array(d), c = new Uint32Array(d); for (let i = 0; i < n; i++) { const o = i * 7 + 1, h = l[o + 6], hue = (h >> 16 & 255) | (h & 0xFF00) | ((h & 255) << 16) | 0xFF000000; for (let k = 0; k < 3; k++) { const q = (i * 3 + k) * 3; f[q] = l[o + k * 2]; f[q + 1] = l[o + k * 2 + 1]; c[q + 2] = hue; } } return { d, n: n * 3 }; }
  drawn(l, view, o, r, u) { const gl = this.gl, s = this.sheet_of(l), g = this.glass; this.use(g, view); gl.uniform3fv(g.u.uO, o); gl.uniform3fv(g.u.uR, r); gl.uniform3fv(g.u.uU, u); gl.bindVertexArray(this.sheet); gl.bindBuffer(gl.ARRAY_BUFFER, this.sheet_); gl.bufferData(gl.ARRAY_BUFFER, s.d, gl.DYNAMIC_DRAW); gl.drawArrays(gl.TRIANGLES, 0, s.n); }

  /* One picture. s: { place, back, up, left, gear, flaps, stick:[pull, roll], push, throttle, lever_flaps, wheels, spin, seconds, outside, eye:[x y z], way:[x y z], over:[x y z], field, gates, gate, glass(which), map } */
  frame(s) {
    const gl = this.gl, c = this.canvas, w = Math.max(1, Math.round(c.clientWidth * this.scale)), h = Math.max(1, Math.round(c.clientHeight * this.scale)); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } this.now = null;
    const eye = s.eye, rel = V.add(s.place, eye, -1), her = M.mul(M.basis(s.back, s.up, s.left, rel), M.move(-PIVOT[0] / 1000, -PIVOT[1] / 1000, 0));
    // The light's own view of her, for shadows on her, in her and under her.
    const light = M.look(V.add([0, 0, 0], SUN, -1), [0, 1, 0]); this.shadow = M.mul(M.mul(M.box(7.6, -60, 60), light), M.move(-rel[0], -rel[1], -rel[2]));
    const parts = this.parts(s, her); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shade); gl.viewport(0, 0, 2048, 2048); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT); for (const [shape, m] of parts) { this.use(this.none, this.shadow, m, [0, 0, 0]); this.draw(this.none, shape); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindTexture(gl.TEXTURE_2D, this.dark); gl.viewport(0, 0, w, h); this.maps.forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); });
    const turn = M.look(s.way, s.over), wide = w / h, view = M.mul(M.lens(s.field, wide, 2.2, 120000), turn), close = M.mul(M.lens(s.field, wide, s.outside ? .4 : .06, 160), turn), still = M.move(0, 0, 0), zero = [0, 0, 0];
    gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.DEPTH_TEST); this.use(this.sky); gl.uniformMatrix4fv(this.sky.u.uBack, false, M.flip(view)); gl.uniform3fv(this.sky.u.uEye, eye); gl.uniform1f(this.sky.u.uTime, s.seconds); gl.bindVertexArray(this.whole.vao); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.enable(gl.DEPTH_TEST);
    // The country.
    const g = this.land, off = [-eye[0], -eye[1], -eye[2]]; this.use(g, view, still, [0, -eye[1], 0]); gl.uniform3fv(g.u.uEye, eye); gl.uniform1i(g.u.uFarMap, 0); gl.uniform1i(g.u.uField, 1); gl.uniform1i(g.u.uRunway, 2); gl.uniform1f(g.u.uTime, s.seconds); this.draw(g, this.plain); gl.uniform3fv(g.u.uOff, off); this.draw(g, this.shapes.hills);
    const t = this.solid; this.use(t, view, still, off); gl.uniform1i(t.u.uFar, 1); gl.uniform1i(t.u.uInside, 0); gl.uniform1f(t.u.uClear, 0);
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-3, -8); this.draw(t, this.shapes.paint); gl.disable(gl.POLYGON_OFFSET_FILL); if (Math.hypot(eye[0], eye[2]) < 14000) { this.draw(t, this.shapes.building0); if (Math.hypot(eye[0], eye[2]) < 4000) this.draw(t, this.shapes.building1); }
    gl.uniform1i(t.u.uMany, 1); for (const [m, reach] of [[this.trees, 7000], [this.houses, 9000]]) { gl.bindVertexArray(m.one.vao); gl.uniform1f(t.u.uGrow, 1); for (const q of m.squares) { const dx = q.x - eye[0], dz = q.z - eye[2], far = Math.hypot(dx, dz); if (far > reach) continue; if (far > 1600 && dx * s.way[0] + dz * s.way[2] < -far * .1) continue; gl.bindBuffer(gl.ARRAY_BUFFER, m.b); gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 0, q.at); gl.drawElementsInstanced(gl.TRIANGLES, m.one.n, m.one.type, 0, q.n); } } gl.uniform1i(t.u.uMany, 0);
    // The gates: the next one bright, the one after it faint.
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); for (let i = Math.min(s.gate + 1, s.gates.length - 1); i >= s.gate && i >= 0; i--) { const q = s.gates[i], p = i ? s.gates[i - 1] : [1500, 0, 0], d = V.unit([q[0] - p[0], 0, q[2] - p[2]]), a = s.gates[i + 1] ? V.unit(V.add(d, V.unit([s.gates[i + 1][0] - q[0], 0, s.gates[i + 1][2] - q[2]]))) : d; this.use(this.gate, view, M.basis(a, [0, 1, 0], V.cross(a, [0, 1, 0]), [0, 0, 0]), V.add(q, eye, -1)); gl.uniform4fv(this.gate.u.uHue, i === s.gate ? [1, .52, .10, .95] : [1, .8, .5, .32]); this.draw(this.gate, this.ring); } gl.depthMask(true); gl.disable(gl.BLEND);
    // Herself.
    gl.clear(gl.DEPTH_BUFFER_BIT); this.use(t, close, her, zero); gl.uniform1i(t.u.uFar, 0); gl.uniform1f(t.u.uLean, .0009); gl.uniform3fv(t.u.uHigh, [2100, 0, 0]);
    for (const [shape, m, inside] of parts) { gl.uniform1i(t.u.uInside, inside ? 1 : 0); this.use(t, null, m); this.draw(t, shape); }
    if (!s.outside) this.screens(s, close, her);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    const hub = this.pins.whirl0, d = this.disc; this.use(d, close, M.mul(her, M.move(hub[0] / 1000, hub[1] / 1000, 0)), zero); gl.uniform1f(d.u.uTime, s.seconds); gl.uniform1f(d.u.uAlpha, s.outside ? .34 : .055); this.draw(d, this.whole);
    this.use(t, close, her, zero); gl.uniform1i(t.u.uFar, 0); gl.uniform1i(t.u.uInside, 0); if (s.outside) { gl.uniform1f(t.u.uClear, .10); this.draw(t, this.shapes.lid); } else { gl.uniform1f(t.u.uClear, .035); this.draw(t, this.shapes.clear); }
    if (!s.outside) { gl.disable(gl.DEPTH_TEST); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); const k = 1e-4 * 40, ahead = V.add([0, 0, 0], s.back, -40), o = V.add(V.add(ahead, s.left, 1900 * k), s.up, -1700 * k); this.use(this.glass, close); gl.uniform1i(this.glass.u.uMap, 0); gl.uniform1f(this.glass.u.uAlpha, .92); this.drawn(s.glass(6), close, o, s.left.map(v => -v * k), s.up.map(v => v * k)); gl.enable(gl.DEPTH_TEST); }
    gl.disable(gl.BLEND); gl.depthMask(true); gl.bindVertexArray(null);
  }
  // Everything solid of hers, each with where it has moved to.
  parts(s, her) {
    const S = this.shapes, P = this.pins, l = [], at = n => P[n].map(v => v / 1000), put = (n, m, inside) => { if (S[n]) l.push([S[n], m ? M.mul(her, m) : her, inside]); };
    put('skin'); put('fine'); put('cockpit', null, true); put('rear', null, true); const [pull, roll] = s.stick;
    const stick = p => M.mul(M.turn(-pull * .20, [0, 0, 1], p), M.turn(roll * .20, [1, 0, 0], p)); put('stick', stick(at('stick')), true); if (S.rear_stick) put('rear_stick', stick(V.add(at('stick'), [1.42, .09, 0])), true);
    put('lever', M.turn(.42 - s.throttle * .95, [0, 0, -1], at('lever')), true); put('flap_lever', M.turn(.30 - s.lever_flaps * .6, [0, 0, 1], at('flap_lever')), true); put('wheel_lever', M.turn(s.wheels ? -.42 : .42, [0, 0, 1], at('wheel_lever')), true);
    put('left_pedal', M.move(s.push * .06, 0, 0), true); put('right_pedal', M.move(-s.push * .06, 0, 0), true);
    if (s.gear > .02) { const up = 1 - s.gear; put('left_leg', M.turn(up * 1.5, [1, 0, 0], at('left_leg'))); put('right_leg', M.turn(-up * 1.5, [1, 0, 0], at('right_leg'))); put('nose_leg', M.turn(up * 1.5, [0, 0, 1], at('nose_leg'))); }
    if (s.outside) { put('crew'); } return l;
  }
  screens(s, view, her) {
    const gl = this.gl, g = this.glass, into = p => [0, 1, 2].map(r => (her[r] * p[0] + her[4 + r] * p[1] + her[8 + r] * p[2]) / 1000), from = [her[12], her[13], her[14]]; gl.depthMask(false); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-1, -4); this.use(g, view); gl.uniform1f(g.u.uAlpha, 1); gl.uniform1i(g.u.uFarMap, 0);
    this.panes.forEach((p, i) => { const o = V.add(into(p.at), from), r = into(p.right), u = into(p.up); if (i === 0) { gl.uniform1i(g.u.uMap, 1); gl.uniform4fv(g.u.uHere, [s.place[0], s.place[2], Math.floor(s.map / 1520) + 1, 0]); this.drawn([14, 0, 0, 1520, 0, 1520, 2030, 0, 0, 0, 1520, 2030, 0, 2030, 0], view, o, r, u); gl.uniform1i(g.u.uMap, 0); } this.drawn(s.glass(i), view, o, r, u); });
    gl.disable(gl.POLYGON_OFFSET_FILL); gl.depthMask(true);
  }
}
