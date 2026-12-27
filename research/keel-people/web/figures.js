// Keel people: figures. Reads the light people that lay.py makes and draws any number of them with WebGL 2. The same file serves every page; none keeps people of its own.
//
//   const F = new Figures(gl, { side: 1024, most: 48 });            side: how wide each one's picture is kept on the card, 512 on a phone
//   const who = F.add(Figures.read(klp), colour, slope);           a .klp file's bytes and its two pictures, as ImageBitmaps (colour: premultiplyAlpha 'none')
//   F.moves(rows, count);                                         Float32Array, 66 bones of three rows of four for each way of holding oneself (metres)
//   F.some(rows, first, n)                                       and new ones for n of them, from the one numbered `first`: for people who live (life.js)
//   shader: TOP + the page's own light + FIGURES.V / FIGURES.F     the page gives: uniform vec3 uSun, uSunlight, uEye;  vec3 seen(at, n, g, c, rough, f0, open);  float shade(at, g);  vec3 hazed(c, at);
//   F.draw(program, buffer, who, size, first, n)                   rows of FIGURES.ROW numbers: three rows that set them down, [way, other way, how far between, tall], [first colour, luck: 0, or another dye for their clothes], [second colour, 2 + turn of head]
//
// FORMAT.md says what is in a file.
'use strict';
const FIGURES = { VERSION: 1, ROW: 24, BONES: 66, KINDS: { CLOTH: 0, SKIN: 1, HAIR: 2, SHOE: 3, EYE: 4, LOCK: 5, HARD: 6 } };
FIGURES.V = `
layout(location=0) in vec3 aPlace; layout(location=1) in uint aKind; layout(location=2) in vec3 aLook; layout(location=3) in vec2 aLeaf; layout(location=4) in vec4 aInk; layout(location=5) in uvec4 aBone; layout(location=6) in vec4 aShare;
layout(location=7) in vec4 aR0; layout(location=8) in vec4 aR1; layout(location=9) in vec4 aR2; layout(location=10) in vec4 aPose; layout(location=11) in vec4 aOne; layout(location=12) in vec4 aTwo; layout(location=13) in float aUnder;
uniform mat4 uView; uniform vec3 uEye, uAway; uniform float uLevel; uniform sampler2D uMoves; out vec3 vAt, vLook, vRest, vX, vY, vZ; out vec2 vLeaf; out vec4 vInk; flat out int vKind; flat out vec3 vOne, vTwo; flat out float vLuck;
mat3x4 bone(uint b, int row) { return mat3x4(texelFetch(uMoves, ivec2(int(b) * 3, row), 0), texelFetch(uMoves, ivec2(int(b) * 3 + 1, row), 0), texelFetch(uMoves, ivec2(int(b) * 3 + 2, row), 0)); }
mat3x4 bones(uint b, int one, int two, float k) { return k < .004 ? bone(b, one) : bone(b, one) * (1. - k) + bone(b, two) * k; }
void main() { vec3 p = aPlace / 16000.; int a = int(aPose.x + .5), b = int(aPose.y + .5); mat3x4 m = bones(aBone.x, a, b, aPose.z) * aShare.x; if (aShare.y > 0.) m += bones(aBone.y, a, b, aPose.z) * aShare.y; if (aShare.z > 0.) m += bones(aBone.z, a, b, aPose.z) * aShare.z; if (aShare.w > 0.) m += bones(aBone.w, a, b, aPose.z) * aShare.w;
  vec4 q = vec4(vec4(p, 1.) * m * aPose.w, 1.); mat3 t = mat3(m);
  // The head turned: the neck's joints take it up one after another.
  float look = aTwo.w - 2.; vec4 far = clamp((vec4(aBone) - 2.) / 7., 0., 1.) * step(vec4(aBone), vec4(9.)); float turned = dot(far, aShare); mat3 r = mat3(1.);
  if (turned > 0. && abs(look) > .001) { vec3 o = vec4(.012, uLevel - .11, 0., 1.) * bones(6u, a, b, aPose.z) * aPose.w; float c = cos(look * turned), s = sin(look * turned); r = mat3(c, 0., s, 0., 1., 0., -s, 0., c); q.xyz = o + r * (q.xyz - o); }
  // Which way the axes they were at rest in go now, for the picture of slopes.
  mat3 set = transpose(mat3(aR0.xyz, aR1.xyz, aR2.xyz)) * r * transpose(t); vX = set[0]; vY = set[1]; vZ = set[2];
  vAt = vec3(dot(aR0, q), dot(aR1, q), dot(aR2, q)) - uEye; vLook = set * aLook; vRest = p; vLeaf = aLeaf; vInk = aInk; vKind = int(aKind); vOne = aOne.rgb; vTwo = aTwo.rgb; vLuck = aOne.w; gl_Position = uView * vec4(vAt, 1.);
  // What was hidden under clothes is drawn as if farther off, so that it stays behind them however they move.
  if (aUnder > 0.) { vec4 o = uView * vec4(vAt + (dot(uAway, uAway) > 0. ? uAway : normalize(vAt)) * aUnder * .001, 1.); gl_Position.z = o.z / o.w * gl_Position.w; } }`;
FIGURES.F = `
in vec3 vAt, vLook, vRest, vX, vY, vZ; in vec2 vLeaf; in vec4 vInk; flat in int vKind; flat in vec3 vOne, vTwo; flat in float vLuck; out vec4 oOut;
uniform sampler2DArray uColours, uSlopes; uniform float uWhich;
float spot_(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
  vec3 g = normalize(vLook), e = normalize(-vAt), n = g, c, f0 = vec3(.04); float rough = .85, all_ = 1., dye = vInk.a, d = length(vAt); int k = vKind & 127;
  if (vKind > 127) c = pow(vInk.rgb, vec3(2.2));
  else { vec4 t = texture(uColours, vec3(vLeaf, uWhich)); c = t.rgb; all_ = t.a; if (k != 5) { vec4 s = texture(uSlopes, vec3(vLeaf, uWhich)); dye = s.a; s = s * 2. - 1.; n = normalize(vX * s.x + vY * s.y + vZ * s.z); } }
  if (k != 2 && k != 5) all_ = 1.; else if (vKind < 128) { float w = max(fwidth(all_), .02); all_ = clamp((all_ - .42) / w + .5, 0., 1.); if (all_ < .02) discard; }
  float edge = smoothstep(-.1, .3, dot(g, e)); if (dot(g, e) < 0.) { if (k == 5) c *= .4; g = -g; if (k == 0) n = -n; } if (dot(n, g) < .1) n = normalize(n + g * (.15 - dot(n, g)));
  // The same clothes on somebody else, where their luck is not nought: another dye, and washed more or less often. White and black stay what they are.
  if (k == 0 && vLuck > 0.) { float a = (fract(vLuck * 7.31) * .74 + .13) * 6.2832, cs = cos(a), sn = sin(a); vec3 w = vec3(.57735); c = max(c * cs + cross(w, c) * sn + w * dot(w, c) * (1. - cs), 0.) * (.7 + .5 * fract(vLuck * 3.7)); }
  if (k == 0) c *= mix(mix(vTwo, vOne, smoothstep(.42, .58, dye)) / .6, vec3(1.), smoothstep(.76, .90, dye)); float open = mix(.6, 1., smoothstep(-.9, .5, n.y)) * mix(.72, 1., smoothstep(.0, .9, vRest.y));
  if (k == 1) {
    float nl = dot(n, uSun), s = shade(vAt, g); vec3 wrap = vec3(.26, .14, .10), soft = clamp((vec3(nl) + wrap) / (1. + wrap), 0., 1.);
    // Skin in the open is lit from below too, and by what has come through it.
    c = min(c, .8); vec3 o = seen(vAt, n, g, c, .52, vec3(.028) * edge, open); o += c * uSunlight * max(soft - max(nl, 0.), 0.) * s; oOut = vec4(hazed(o, vAt), 1.); return; }
  if (k == 2 || k == 5) {
    vec3 down = normalize(vec3(.15, -1., .1)), t = normalize(down - g * dot(g, down)), h = normalize(uSun + e); float th = dot(t, h) + (dot(c, vec3(.33)) * 3. - .3) * .3; vec3 o = seen(vAt, normalize(mix(g, n, .5)), g, c, 1., vec3(.004), open); o += (c * 1.2 + .003) * uSunlight * pow(max(1. - th * th, 0.), 26.) * max(dot(g, uSun) * .7 + .3, 0.) * shade(vAt, g) * .35; oOut = vec4(hazed(o, vAt), all_); return; }
  if (k == 4) { rough = .08; n = normalize(mix(g, n, .3)); } else if (k == 3) rough = .55; else if (k == 6) { rough = .22; f0 = vec3(.05); }
  else c += c * pow(1. - max(dot(n, e), 0.), 3.) * .3;                       // the down on cloth
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, open), vAt), 1.); }`;
class Figures {
  constructor(gl, { side = 1024, most = 48, fine = null } = {}) {
    this.gl = gl; this.side = side; this.men = []; const leaf = (inside, side) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.min(7, Math.log2(side) + 1), inside, side, side, most); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, a, b); if (fine) gl.texParameterf(gl.TEXTURE_2D_ARRAY, fine.TEXTURE_MAX_ANISOTROPY_EXT, 4); return t; };
    this.colours = leaf(gl.SRGB8_ALPHA8, side); this.slopes = leaf(gl.RGBA8, side / 2); this.table = gl.createTexture();
  }
  static read(bytes) {
    const b = bytes instanceof Uint8Array ? bytes.slice().buffer : bytes, v = new DataView(b); if (new TextDecoder().decode(new Uint8Array(b, 0, 4)) !== 'KLP1') throw Error('This is not a Keel figure.');
    const n = v.getUint32(4, true), about = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, n))); if (about.version !== FIGURES.VERSION) throw Error('This page and its people are of different versions: rebuild them together.'); return { about, buffer: b, from: 8 + n };
  }
  // The colours have to come as they are: an ImageBitmap made with premultiplyAlpha 'none'.
  add(file, colour, slope) { const who = this.men.length; this.men.push({ ...this.shape(file), pictured: false, drawn: false }); if (colour) this.picture(who, colour, slope); return who; }
  // More of somebody who came with their smaller sizes only.
  grow(who, file) { const gl = this.gl, m = this.men[who]; gl.deleteVertexArray(m.vao); for (const b of m.held) gl.deleteBuffer(b); Object.assign(m, this.shape(file)); }
  shape(file) {
    const gl = this.gl, { about, buffer, from } = file, s = about.stride, most = Math.max(...about.corners), vao = gl.createVertexArray(); gl.bindVertexArray(vao); const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(buffer, from, most * s), gl.STATIC_DRAW);
    const put = (i, n, t, unit, at) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, t, unit, s, at); }, whole = (i, n, t, at) => { gl.enableVertexAttribArray(i); gl.vertexAttribIPointer(i, n, t, s, at); }; put(0, 3, gl.SHORT, false, 0); whole(1, 1, gl.UNSIGNED_BYTE, 6); put(13, 1, gl.UNSIGNED_BYTE, false, 7); put(2, 3, gl.BYTE, true, 8); put(3, 2, gl.UNSIGNED_SHORT, true, 12); put(4, 4, gl.UNSIGNED_BYTE, true, 12); whole(5, 4, gl.UNSIGNED_BYTE, 16); put(6, 4, gl.UNSIGNED_BYTE, true, 20);
    const all = about.triangles.reduce((a, b) => a + b, 0) * 3, ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(buffer, from + most * s, all * 2), gl.STATIC_DRAW); for (let i = 7; i < 13; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null);
    // The smallest size lies first.
    const sizes = []; let at = 0; for (let i = about.triangles.length - 1; i >= 0; i--) { sizes[i] = { first: at * 2, n: about.triangles[i] * 3 }; at += about.triangles[i] * 3; } return { vao, sizes, about, held: [vb, ib] };
  }
  picture(who, colour, slope) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0); for (const [t, p, w] of [[this.colours, colour, this.side], [this.slopes, slope, this.side / 2]]) { gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, who, w, w, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); } this.men[who].drawn = true; }
  // Once, after some pictures have come: the smaller ones of each.
  ready() { const gl = this.gl; gl.activeTexture(gl.TEXTURE0); for (const t of [this.colours, this.slopes]) { gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); } for (const m of this.men) m.pictured = m.drawn; }
  // more: room for so many rows besides, which `some` fills as often as wanted.
  moves(rows, count, more = 0) { const gl = this.gl, w = FIGURES.BONES * 3; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.table); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, w, count + more, 0, gl.RGBA, gl.FLOAT, null); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, count, gl.RGBA, gl.FLOAT, rows); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); }
  some(rows, first, n) { const gl = this.gl, w = FIGURES.BONES * 3; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.table); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, first, w, n, gl.RGBA, gl.FLOAT, rows, 0); }
  // units: three texture units that the page leaves free. away: in a picture made for shadows, the way the light goes; otherwise none.
  begin(u, units, away = [0, 0, 0]) { const gl = this.gl; if (u.uAway) gl.uniform3fv(u.uAway, away); [[u.uMoves, gl.TEXTURE_2D, this.table], [u.uColours, gl.TEXTURE_2D_ARRAY, this.colours], [u.uSlopes, gl.TEXTURE_2D_ARRAY, this.slopes]].forEach(([at, kind, t], i) => { if (!at) return; gl.activeTexture(gl.TEXTURE0 + units[i]); gl.bindTexture(kind, t); gl.uniform1i(at, units[i]); }); }
  draw(u, buffer, who, size, first, n) { const gl = this.gl, m = this.men[who], z = m.sizes[Math.min(m.pictured ? size : Math.max(size, 2), m.sizes.length - 1)]; if (!z.n) return; if (u.uWhich) gl.uniform1f(u.uWhich, who); gl.uniform1f(u.uLevel, m.about.level / 1000); gl.bindVertexArray(m.vao); gl.bindBuffer(gl.ARRAY_BUFFER, buffer); for (let i = 0; i < 6; i++) gl.vertexAttribPointer(7 + i, 4, gl.FLOAT, false, 96, first * 96 + i * 16); gl.drawElementsInstanced(gl.TRIANGLES, z.n, gl.UNSIGNED_SHORT, z.first, n); }
}
