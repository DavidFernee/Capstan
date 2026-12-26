// Draws the country that land/land.py made: ground, water, trees, buildings. WebGL 2; the light is research/keel-live/light.js.
// World: metres, x south, y up, z west, from the middle of the runway. Everything is drawn from the eye, so that far places keep their figures.
'use strict';
// Which picture is held where. The painter puts them there at the start of every frame.
const UNIT = { skymap: 0, skysoft: 1, uDark: 2, uHigh_: 3, uFarMap: 4, uWideMap: 5, uWaterMap: 6, uField: 7, uRunway: 8, uTiles: 9, uWhere: 10, uLean_: 11, look: 12, feel: 13, uLeaves: 14, uFacing: 15 };
const SEA = -8.6, TILE = 2048;
const COMMON = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray; precision highp isampler2D; precision highp usampler2D;
uniform vec3 uSun, uEye; uniform mat4 uShade; uniform highp sampler2D uDark; uniform float uTime;
const vec3 SUNLIGHT = vec3(3.05, 2.72, 2.25);
${Light.SKY}
float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float lumps(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y); }
// Air between the eye and a place: thin and blue, thicker low down.
vec3 hazed(vec3 c, vec3 way, float far) {
  float a = uEye.y / 1500., b = a + way.y * far / 1500., k = abs(b - a) < .001 ? exp(-a) : (exp(-a) - exp(-b)) / (b - a); vec3 t = exp(-far * k * vec3(1.55e-5, 2.15e-5, 3.3e-5));
  vec3 sky = sky_seen(normalize(vec3(way.x, max(way.y, 0.) + .035, way.z)), 5.); return c * t + sky * (1. - t);
}
float lit(vec3 p, float lean) {
  vec4 q = uShade * vec4(p, 1.); vec3 s = q.xyz * .5 + .5; if (s.x < .002 || s.y < .002 || s.x > .998 || s.y > .998 || s.z > 1.) return 1.;
  float one = 1. / float(textureSize(uDark, 0).x), sum = 0., near = s.z - lean; vec2 f = fract(s.xy / one - .5); for (int i = -1; i <= 2; i++) for (int j = -1; j <= 2; j++) { float w = (i == -1 ? 1. - f.x : i == 2 ? f.x : 1.) * (j == -1 ? 1. - f.y : j == 2 ? f.y : 1.); sum += w * step(near, texelFetch(uDark, ivec2(s.xy / one - .5) + ivec2(i, j), 0).r); } return sum / 9.;
}
float clouds_over(vec2 p) { return 1. - .30 * smoothstep(.50, .74, lumps(p * .00042) * .65 + lumps(p * .0017 + 5.) * .35); }
`;
// How high the ground stands: the same heights, joined the same way, as the game's own rules use.
const HIGH = `
uniform highp isampler2D uHigh_; uniform vec4 uGrid;
float high(vec2 p) { ivec2 n = textureSize(uHigh_, 0); vec2 u = (p - uGrid.xy) / uGrid.z, v = clamp(u, vec2(0.), vec2(n) - 1.001); ivec2 i = ivec2(v); vec2 f = v - vec2(i);
  float h = .1 * mix(mix(float(texelFetch(uHigh_, i, 0).r), float(texelFetch(uHigh_, i + ivec2(1, 0), 0).r), f.x), mix(float(texelFetch(uHigh_, i + ivec2(0, 1), 0).r), float(texelFetch(uHigh_, i + ivec2(1, 1), 0).r), f.x), f.y);
  float out_ = length(u - v) * uGrid.z; return out_ > 0. ? mix(h, h > -8. ? 12. : ${SEA}, smoothstep(0., 16000., out_)) : h; }
`;
const LAND_V = COMMON + HIGH + `
layout(location=0) in vec2 aCell; uniform mat4 uView; uniform vec4 uRing; out vec3 vAt; out vec2 vP;
void main() { vec2 p = uRing.xy + aCell * uRing.z, d = abs(p - uEye.xz); float k = clamp((max(d.x, d.y) / (uRing.z * uRing.w) - .72) / .22, 0., 1.); p -= mod(aCell, 2.) * uRing.z * k; vP = p; vAt = vec3(p.x, high(p), p.y) - uEye; gl_Position = uView * vec4(vAt, 1.); }`;
const LAND_F = COMMON + Light.GRAIN + `
in vec3 vAt; in vec2 vP; out vec4 oOut; uniform vec4 uHole, uFar4, uWide4, uField4, uGrid; uniform sampler2D uFarMap, uWideMap, uWaterMap, uField, uRunway, uLean_; uniform sampler2DArray uTiles; uniform highp usampler2D uWhere; uniform ivec2 uFirst; uniform float uFade[32]; uniform bool uClose;
float within(vec2 f, float soft) { vec2 e = min(f, 1. - f) * soft; return clamp(min(e.x, e.y), 0., 1.); }
float ripples(vec2 q) { return lumps(q) + lumps(q * 2.3 + 9.) * .5 + lumps(q * 5.1 - 4.) * .25; }
void main() {
  vec2 p = vP; float far = length(vAt); vec3 e = -vAt / far; vec2 px = dFdx(p), py = dFdy(p); if (vP.x > uHole.x && vP.y > uHole.y && vP.x < uHole.z && vP.y < uHole.w) discard;
  vec2 f = (p - uFar4.xy) / (uFar4.zw - uFar4.xy); float in_ = within(f, 30.); vec3 c = textureGrad(uWideMap, (p - uWide4.xy) / (uWide4.zw - uWide4.xy), px / (uWide4.zw - uWide4.xy), py / (uWide4.zw - uWide4.xy)).rgb; if (in_ > 0.) c = mix(c, textureGrad(uFarMap, f, px / (uFar4.zw - uFar4.xy), py / (uFar4.zw - uFar4.xy)).rgb, in_);
  float close_ = 1. - smoothstep(3400., 4600., far); ivec2 t = ivec2(floor(p / ${TILE}.)) - uFirst, n = textureSize(uWhere, 0); vec3 fine = vec3(0.); float has = 0.;
  if (close_ > 0. && t.x >= 0 && t.y >= 0 && t.x < n.x && t.y < n.y) { uint l = texelFetch(uWhere, t, 0).r; if (l > 0u) { has = close_ * uFade[int(l) - 1]; fine = textureGrad(uTiles, vec3(fract(p / ${TILE}.), float(l) - 1.), px / ${TILE}., py / ${TILE}.).rgb; } } c = mix(c, fine, has);
  vec2 a = (p - uField4.xy) / (uField4.zw - uField4.xy); float on = within(a, 24.); if (on > 0.) c = mix(c, textureGrad(uField, a, px / (uField4.zw - uField4.xy), py / (uField4.zw - uField4.xy)).rgb, on); c = c * c * .45;
  float hard = step(abs(p.x), 1523.) * step(abs(p.y), 22.5);
  if (abs(p.x) < 1599.9 && abs(p.y) < 30.) { float q = p.x + 1600., row = floor(q / 800.); vec3 r = textureGrad(uRunway, vec2(fract(q / 800.), (row + (p.y + 50.) / 100.) / 4.), px * vec2(1. / 800., 1. / 400.), py * vec2(1. / 800., 1. / 400.)).rgb; c = mix(c, r * r, clamp((24. - abs(p.y)) * .5, 0., 1.) * step(abs(p.x), 1526.)); }
  float wet = smoothstep(.40, .62, textureGrad(uWaterMap, f, px / (uFar4.zw - uFar4.xy), py / (uFar4.zw - uFar4.xy)).r) * step(.0001, in_); if (in_ <= 0.) wet = step(vAt.y + uEye.y, -8.2);
  vec2 g = textureGrad(uLean_, (p - uGrid.xy) / uGrid.z / uGrid.w + .5 / uGrid.w, px / uGrid.z / uGrid.w, py / uGrid.z / uGrid.w).rg * 2. - 1.; g *= in_ > 0. ? 1. : 0.; vec3 nn = normalize(vec3(g.x, 1., g.y));
  // What ten metres, or two, cannot show: clods and tufts, each size only while it can be told from a blur.
  float rough = 0., wide_ = max(length(px), length(py)), slim = min(length(px), length(py)), one = max(sqrt(wide_ * slim), wide_ / 9.) * 1.5; vec2 q_ = mat2(.8, .6, -.6, .8) * p; for (float w = 14.; w > .12; w *= .43) { float seen = 1. - smoothstep(w * .22, w * .60, one); if (seen > 0.) rough += (lumps(q_ / w + w) - .5) * .46 * seen; q_ = mat2(.8, .6, -.6, .8) * q_; } if (hard > 0.) rough *= .22; float green = smoothstep(-.02, .03, c.g - c.r * .92); c *= exp(rough * (1. + .8 * green)) * (1. - .0 * wet);
  // Close to, what it is made of; and the same again larger, further out, so that it never goes from sharp to smooth at a line.
  if (uClose && far < 1500.) {
    float k = 1. - smoothstep(60., 170., far), k2 = (1. - smoothstep(500., 1500., far)) * smoothstep(12., 50., far), dry = smoothstep(.10, .24, c.r); vec3 mean = hard > .5 ? textureLod(look, vec3(.5, .5, 4.), 12.).rgb * 2. : mix(textureLod(look, vec3(.5, .5, 2.), 12.).rgb, textureLod(look, vec3(.5, .5, 0.), 12.).rgb, dry * .6) * 2.; vec2 v = mat2(.86, .51, -.51, .86) * p; Grain s, b;
    if (hard > .5) { s = grain(p / 2.6, 4.); b = grain(v / 11., 4.); } else { s = blend(grain(p / 1.9, 2.), grain(p / 3.1, 0.), dry * .6); b = blend(grain(v / 9.7, 2.), grain(v / 15., 0.), dry * .6); }
    c *= mix(vec3(1.), s.tint / mean * mix(1., s.hollow, .5), k * (1. - wet)) * mix(vec3(1.), b.tint / mean * mix(1., b.hollow, .6), k2 * (1. - wet) * (hard > .5 ? .35 : .85)); nn = normalize(nn + vec3(s.lean.x, 0., s.lean.y) * k * .9 + vec3(b.lean.x, 0., b.lean.y) * k2 * (hard > .5 ? .2 : .8));
  }
  float dark = lit(vAt + vec3(0., .01, 0.), .0006) * clouds_over(p); vec3 o = c * (SUNLIGHT * max(dot(nn, uSun), 0.) * dark + sky_light(nn));
  if (wet > .01) {
    vec2 q = p * .11 + vec2(uTime * .35, uTime * .22), d = vec2(.35, 0.); float k = 1. / (1. + far / 420.); vec2 s = vec2(ripples(q + d.xy) - ripples(q - d.xy), ripples(q + d.yx) - ripples(q - d.yx)) * .16 * k; vec3 w = normalize(vec3(s.x, 1., s.y)), r = reflect(-e, w); r.y = abs(r.y); r = normalize(r + vec3(0., .05, 0.));
    float fr = .02 + .98 * pow(1. - max(dot(w, e), 0.), 5.) * .72; vec3 hv = normalize(uSun + e); float m = mix(.0045, .030, clamp(far / 9000., 0., 1.)), ct = max(dot(w, hv), 0.), tan2 = (1. - ct * ct) / max(ct * ct, 1e-4), shine = exp(-tan2 / m) / (3.1416 * m * pow(max(ct, .05), 4.)) * (.02 + .98 * pow(1. - max(dot(hv, e), 0.), 5.)) / max(4. * max(e.y, .06), .2);
    vec3 body = c * vec3(.80, 1., 1.05) * (SUNLIGHT * uSun.y + sky_light(vec3(0., 1., 0.))) * .92; o = mix(o, mix(body, sky_seen(r, 3.5), fr) + SUNLIGHT * min(shine, 14.) * dark, wet);
  }
  oOut = vec4(hazed(o, -e, far), 1.);
}`;
// Trees far enough off to be a picture: each faces the eye, and shows more of its top the more it is seen from above.
const TREE_V = COMMON + HIGH + `
layout(location=0) in vec2 aSeat; layout(location=1) in float aTall; uniform mat4 uView; uniform vec2 uReach; out vec2 vU; out vec3 vAt; flat out vec4 vKind; flat out vec3 vR, vUp; out float vTop;
void main() {
  vec2 p = aSeat * .5, c = vec2(float(gl_VertexID & 1), float(gl_VertexID >> 1)); float id = dice(aSeat * .37), h = aTall / 8.; vec3 foot = vec3(p.x, high(p), p.y) - uEye; float far = length(foot); h *= 1. - smoothstep(uReach.y * .72, uReach.y, far); if (far < uReach.x) h = 0.;
  vec3 mid = foot + vec3(0., h * .5, 0.), d = normalize(mid); vR = normalize(vec3(-d.z, 0., d.x)); vUp = cross(vR, d); float e = abs(d.y); vec2 q = c * 2. - 1.; float tall = h * (.5 * sqrt(1. - e * e) + .5 * e), wide = h * .5; vAt = mid + vR * q.x * wide * (id > .5 ? 1. : -1.) + vUp * q.y * tall; vU = c; vKind = vec4(floor(fract(id * 57.) * 4.), id, h, 0.); vTop = smoothstep(.45, .85, e); gl_Position = h > 0. ? uView * vec4(vAt, 1.) : vec4(2., 2., 2., 1.);
}`;
const LEAF = `
vec3 leafed(vec3 c, vec3 n, vec3 e, float id, float deep, float dark) { c *= vec3(.50, .56, .50); c *= .78 + .5 * fract(id * 13.1); c.r *= .88 + .30 * fract(id * 31.7); float d = dot(n, uSun), through = pow(max(dot(-e, uSun), 0.), 3.) * .35; c = mix(c, c * vec3(1.9, 1.7, 1.75), step(deep, 0.)); return c * (SUNLIGHT * (max(d * .82 + .18, 0.) + through) * dark * mix(.35, 1., deep) + sky_light(n) * mix(.40, 1.05, deep)); }
`;
const TREE_F = COMMON + LEAF + `
in vec2 vU; in vec3 vAt; in float vTop; flat in vec4 vKind; flat in vec3 vR, vUp; out vec4 oOut; uniform sampler2D uLeaves, uFacing;
void main() {
  vec2 u = clamp(vU, .01, .99); vec2 one = vec2(.25, .5), a0 = vec2(vKind.x, 0.) * one + u * one, a1 = vec2(vKind.x, 1.) * one + u * one; vec4 c = mix(texture(uLeaves, a0), texture(uLeaves, a1), vTop), s = mix(texture(uFacing, a0), texture(uFacing, a1), vTop);
  float lod = log2(max(length(dFdx(vU)), length(dFdy(vU))) * 256. + 1.), k = c.a * (1. + lod * .22); k = clamp((k - .45) / max(fwidth(k), .02) + .5, 0., 1.); if (k < .02) discard;
  vec3 v = s.xyz * 2. - 1., e = normalize(-vAt), n = normalize(vR * v.x * (vKind.y > .5 ? 1. : -1.) + vUp * v.y + e * v.z); vec3 o = leafed(c.rgb * c.rgb, n, e, vKind.y, s.a, clouds_over(vAt.xz + uEye.xz)); oOut = vec4(hazed(o, -e, length(vAt)), k);
}`;
// Trees near by, limb and leaf; and the same, seen square on, to make the pictures of the far ones.
const NEAR_V = COMMON + HIGH + `
layout(location=0) in vec3 aAt; layout(location=1) in vec3 aLook; layout(location=2) in vec4 aLeaf; layout(location=3) in vec4 aSeat; uniform mat4 uView, uLie; uniform bool uFlat, uFell; out vec3 vAt, vLook; out vec4 vLeaf; out float vDeep; flat out float vId;
void main() {
  vLeaf = aLeaf; vDeep = aLeaf.w; if (uFlat) { vAt = aAt; vLook = aLook; vId = 0.; gl_Position = uView * vec4(aAt, 1.); return; }
  float a = aSeat.w * 6.2831853, c = cos(a), s = sin(a), sway = sin(uTime * 1.3 + aSeat.w * 40. + aAt.y * 3.) * .012 * aAt.y; vec3 p = aAt + vec3(sway, 0., sway * .6); p = vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c) * aSeat.z; vLook = vec3(aLook.x * c - aLook.z * s, aLook.y, aLook.x * s + aLook.z * c); vId = aSeat.w; if (uFell) { vAt = (uLie * vec4(p, 1.)).xyz; vLook = mat3(uLie) * vLook; gl_Position = uView * vec4(vAt, 1.); return; } vAt = vec3(aSeat.x, high(aSeat.xy), aSeat.y) + p - uEye; gl_Position = uView * vec4(vAt, 1.);
}`;
const NEAR_F = COMMON + LEAF + `
in vec3 vAt, vLook; in vec4 vLeaf; in float vDeep; flat in float vId; layout(location=0) out vec4 oOut; layout(location=1) out vec4 oFace; uniform bool uFlat; uniform mat4 uView; uniform sampler2D uLeaves;
void main() {
  vec4 t = vLeaf.z > .5 ? texture(uLeaves, vLeaf.xy) : vec4(vec3(.52, .47, .40) * (.7 + .5 * lumps(vLeaf.xy * vec2(9., 40.))), 1.); float k = t.a; if (vLeaf.z > .5) k = clamp((k * (1. + .25 * log2(1. + 256. * length(fwidth(vLeaf.xy)))) - .4) / max(fwidth(k), .05) + .5, 0., 1.); if (k < .05) discard; vec3 n = normalize(vLook);
  if (uFlat) { if (k < .5) discard; vec3 r = vec3(uView[0].x, uView[1].x, uView[2].x), u = vec3(uView[0].y, uView[1].y, uView[2].y); r = normalize(r); u = normalize(u); vec3 f = cross(r, u); oOut = vec4(t.rgb, 1.); oFace = vec4(vec3(dot(n, r), dot(n, u), dot(n, f)) * .5 + .5, vDeep); return; }
  vec3 e = normalize(-vAt); oFace = vec4(0.); oOut = vec4(hazed(leafed(t.rgb * t.rgb, n, e, vId, vDeep, clouds_over(vAt.xz + uEye.xz)), -e, length(vAt)), k);
}`;
// Grass round about her when she is low: tufts on a net that goes with her, each always in the same place, coloured by the ground it stands in.
// Which grass, and how high, is INVENTED. None grows on the runway, on water, or where the ground is pale or grey, as roads and yards are.
const TUFT_V = COMMON + HIGH + `
layout(location=0) in vec3 aBlade; uniform mat4 uView; uniform vec4 uNet, uFar4, uField4; uniform sampler2D uFarMap, uField, uWaterMap; out vec3 vAt, vHue;
void main() {
  int n = int(uNet.w); vec2 seat = uNet.xy + vec2(float(gl_InstanceID % n), float(gl_InstanceID / n)); vec2 p = (seat + vec2(dice(seat), dice(seat + 71.3))) * uNet.z; float id = dice(seat * 1.7 + 9.), half_ = uNet.w * uNet.z * .5, off = length(p - uEye.xz);
  vec2 f = (p - uFar4.xy) / (uFar4.zw - uFar4.xy), a = (p - uField4.xy) / (uField4.zw - uField4.xy); vec2 e = min(a, 1. - a); vec3 c = textureLod(uFarMap, f, 0.).rgb; if (min(e.x, e.y) > 0.) c = mix(c, textureLod(uField, a, 0.).rgb, clamp(min(e.x, e.y) * 24., 0., 1.)); c = c * c * .45;
  float patchy = lumps(p * .13) * .6 + lumps(p * .031 + 4.) * .6, tall = (.10 + .30 * patchy * patchy) * (.6 + .8 * id) * (1. - smoothstep(half_ * .55, half_ * .98, off));
  bool bare = (abs(p.x) < 1600. && abs(p.y) < 25.5) || textureLod(uWaterMap, f, 0.).r > .3 || c.b > c.r * .86 || patchy < .30; if (bare || tall < .01) { gl_Position = vec4(2., 2., 2., 1.); vAt = vHue = vec3(0.); return; }
  float t = aBlade.z * 6.2831853 + id * 6.2831853, out_ = fract(aBlade.z * 7.13 + id * 3.7), h = tall * (.55 + .6 * fract(aBlade.z * 3.31 + id)); vec2 d = vec2(cos(t), sin(t)); vec3 foot = vec3(p.x, high(p), p.y) - uEye + vec3(d.x, 0., d.y) * out_ * .22; float far = length(foot);
  vec2 side = normalize(vec2(-foot.z, foot.x) + .0001); float wide = max(.007, far * .00055); float sway = sin(uTime * 2.1 + p.x * .31 + p.y * .23) * .05 + .10; vec2 lean = d * (.25 + .5 * id) + vec2(sway, sway * .5);
  vAt = foot + vec3(side.x, 0., side.y) * aBlade.x * wide + vec3(lean.x * h * aBlade.y, h * aBlade.y - .01, lean.y * h * aBlade.y); vHue = c * mix(vec3(.62), mix(vec3(1.30, 1.22, 1.05), vec3(1.05, 1.18, .85), id), aBlade.y) * (.8 + .4 * fract(id * 17.)); gl_Position = uView * vec4(vAt, 1.);
}`;
const TUFT_F = COMMON + `
in vec3 vAt, vHue; out vec4 oOut;
void main() { float dark = lit(vAt, .0006) * clouds_over(vAt.xz + uEye.xz); vec3 o = vHue * (SUNLIGHT * uSun.y * 1.08 * dark + sky_light(vec3(0., 1., 0.))); oOut = vec4(hazed(o, normalize(vAt), length(vAt)), 1.); }`;
// Buildings: each outline's best rectangle, with walls and a gable. How they look close to is INVENTED.
const HOUSE_V = COMMON + HIGH + `
layout(location=0) in vec4 aAt; layout(location=1) in ivec4 aA; layout(location=2) in ivec4 aB; uniform mat4 uView; out vec3 vAt, vOwn; flat out vec3 vHue; flat out vec4 vSort;
void main() {
  vec2 seat = vec2(aA.xy) * .5, half_ = vec2(aA.zw) * .05; float a = radians(float(aB.x) * .01), h = float(aB.y) * .1, small = float((aB.w >> 8) & 255), eave = h * mix(.86, .60, small), hang = mix(.15, .45, small) * aAt.w; float y = aAt.y < .5 ? -1.5 : aAt.y < 1.5 ? eave - hang * .25 : h;
  vec2 q = vec2(aAt.x * (half_.x + hang), aAt.y > 1.5 ? 0. : aAt.z * (half_.y + hang)); vOwn = vec3(q.x, y, q.y); vec2 r = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a)); vec3 v = vec3(float(aB.z & 255), float((aB.z >> 8) & 255), float(aB.w & 255)) / 255.; vHue = v * v; vSort = vec4(small, dice(seat), eave, aAt.w); vAt = vec3(seat.x + r.x, high(seat) + y, seat.y + r.y) - uEye; gl_Position = uView * vec4(vAt, 1.);
}`;
const HOUSE_F = COMMON + `
in vec3 vAt, vOwn; flat in vec3 vHue; flat in vec4 vSort; out vec4 oOut;
void main() {
  float far = length(vAt); vec3 e = -vAt / far, n = normalize(cross(dFdx(vAt), dFdy(vAt))); if (dot(n, e) < 0.) n = -n; vec3 c = vHue; float shine = .03; float near = 1. - smoothstep(150., 700., far); vec3 o_ = vOwn, on = normalize(cross(dFdx(vOwn), dFdy(vOwn)));
  if (vSort.w > .5) { c *= 1. + .10 * near * sin(vOwn.x * (vSort.x > .5 ? 21. : 8.)); c *= .9 + .2 * lumps(vOwn.xz * .6); }
  else { float along = abs(on.x) > abs(on.z) ? o_.z : o_.x, id = vSort.y; vec3 wall = vSort.x > .5 ? (id < .45 ? vec3(.33, .17, .12) : id < .75 ? vec3(.55, .51, .43) : vec3(.42, .43, .42)) : mix(vHue, vec3(.42, .43, .43), .45); c = wall * (.92 + .16 * lumps(o_.xy * 1.7 + o_.z));
    if (vSort.x > .5) { vec2 w = vec2(abs(fract(along / 3.4 + id) - .5) * 3.4, o_.y); if (w.x < .75 && w.y > .8 && w.y < 2.1) { c = vec3(.03, .04, .045); shine = .35; } else if (w.x < .86 && w.y > .7 && w.y < 2.2) c = vec3(.6); }
    else { vec2 w = vec2(abs(fract(along / 11. + .5) - .5) * 11., o_.y); if (w.x < 2.4 && w.y < min(4.4, vSort.z * .8)) c *= .45 + .08 * sin(o_.y * 14.) * near; c *= 1. + .12 * near * sin(along * 12.); } c *= smoothstep(-1.2, 1.6, o_.y) * .35 + .65; }
  vec3 r = reflect(-e, n); vec3 o = c * (SUNLIGHT * max(dot(n, uSun), 0.) * clouds_over(vAt.xz + uEye.xz) + sky_light(n)); o += sky_seen(vec3(r.x, abs(r.y), r.z), 4.) * shine * (r.y > 0. ? 1. : .4); oOut = vec4(hazed(o, -e, far), 1.);
}`;

class Country {
  // pack: land.bin unpacked; pictures: {far, wide, water, field, runway}; got(name): fetches a tile; small: for a phone
  constructor(painter, pack, pictures, got, small) {
    const gl = this.gl = painter.gl, I = pack.index; this.p = painter; this.got = got; this.small = small; const read = (n, T) => { const [, many, at] = I[n], o = pack.base + at; return new T(pack.buffer.slice(o, o + many * T.BYTES_PER_ELEMENT)); };
    const [, , , x0, z0, cell, nx, nz] = I.heights, h = read('heights', Int16Array); for (let j = 0; j < nz; j++) for (let i = 1; i < nx; i++) h[j * nx + i] += h[j * nx + i - 1]; this.high = h; this.grid = [x0, z0, cell, nx]; this.nz = nz;
    this.land = painter.program(LAND_V, LAND_F); this.far_tree = painter.program(TREE_V, TREE_F); this.near_tree = painter.program(NEAR_V, NEAR_F); this.house = painter.program(HOUSE_V, HOUSE_F); this.tuft = painter.program(TUFT_V, TUFT_F); { const l = []; for (let i = 0; i < 9; i++) l.push(-1, 0, (i + .5) / 9, 1, 0, (i + .5) / 9, 0, 1, (i + .5) / 9); this.tuft_vao = gl.createVertexArray(); gl.bindVertexArray(this.tuft_vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(l), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null); } this.box = { far: I.far, wide: I.wide, field: I.field };
    const tex = (kind, set) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(kind, t); set(kind); return t; }, como = (k, a, v) => gl.texParameteri(k, a, v), soft = painter.card.fine, sharp = k => { if (soft) gl.texParameterf(k, soft.TEXTURE_MAX_ANISOTROPY_EXT, small ? 4 : 16); };
    const flat = (p, inside, fmt) => tex(gl.TEXTURE_2D, k => { gl.texImage2D(k, 0, inside, fmt, gl.UNSIGNED_BYTE, p); gl.generateMipmap(k); como(k, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); como(k, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); como(k, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); sharp(k); });
    this.better = (name, picture) => { gl.deleteTexture(this.maps[name]); this.maps[name] = flat(picture, gl.RGB8, gl.RGB); picture.close(); };
    this.maps = { uFarMap: flat(pictures.far, gl.RGB8, gl.RGB), uWideMap: flat(pictures.wide, gl.RGB8, gl.RGB), uWaterMap: flat(pictures.water, gl.R8, gl.RED), uField: flat(pictures.field, gl.RGB8, gl.RGB), uRunway: flat(pictures.runway, gl.RGB8, gl.RGB) }; gl.bindTexture(gl.TEXTURE_2D, this.maps.uRunway); como(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 3);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); this.maps.uHigh_ = tex(gl.TEXTURE_2D, k => { gl.texImage2D(k, 0, gl.R16I, nx, nz, 0, gl.RED_INTEGER, gl.SHORT, h); como(k, gl.TEXTURE_MIN_FILTER, gl.NEAREST); como(k, gl.TEXTURE_MAG_FILTER, gl.NEAREST); });
    const lean = new Uint8Array(nx * nz * 2), at = (i, j) => h[Math.min(nz - 1, Math.max(0, j)) * nx + Math.min(nx - 1, Math.max(0, i))]; for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const gx = (at(i - 1, j) - at(i + 1, j)) * .1 / (2 * cell), gz = (at(i, j - 1) - at(i, j + 1)) * .1 / (2 * cell); lean[(j * nx + i) * 2] = Math.max(0, Math.min(255, Math.round(gx * 127.5 + 127.5))); lean[(j * nx + i) * 2 + 1] = Math.max(0, Math.min(255, Math.round(gz * 127.5 + 127.5))); }
    this.maps.uLean_ = tex(gl.TEXTURE_2D, k => { gl.texImage2D(k, 0, gl.RG8, nx, nz, 0, gl.RG, gl.UNSIGNED_BYTE, lean); gl.generateMipmap(k); como(k, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); como(k, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); como(k, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); });
    // The close pictures come as she nears them, and give way to nearer ones.
    this.seats = small ? 9 : 24; this.tiles = I.tiles.map(([x, z]) => ({ x, z, name: `g_${x}_${z}.jpg`, seat: -1, asked: false })); const xs = I.tiles.map(t => t[0]), zs = I.tiles.map(t => t[1]); this.first = [Math.min(...xs), Math.min(...zs)]; this.wide = [Math.max(...xs) - this.first[0] + 1, Math.max(...zs) - this.first[1] + 1]; this.where = new Uint8Array(this.wide[0] * this.wide[1]); this.fade = new Float32Array(32); this.free = [...Array(this.seats).keys()]; this.asking = 0;
    this.maps.uWhere = tex(gl.TEXTURE_2D, k => { gl.texImage2D(k, 0, gl.R8UI, ...this.wide, 0, gl.RED_INTEGER, gl.UNSIGNED_BYTE, this.where); como(k, gl.TEXTURE_MIN_FILTER, gl.NEAREST); como(k, gl.TEXTURE_MAG_FILTER, gl.NEAREST); });
    this.stack = tex(gl.TEXTURE_2D_ARRAY, k => { gl.texStorage3D(k, 11, gl.RGB8, 1024, 1024, this.seats); como(k, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); como(k, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); como(k, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); sharp(k); }); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    this.half = small ? 40 : 56; this.mesh = this.sheet(this.half); this.trees(read('trees', Int16Array), read('tree_high', Uint8Array)); this.buildings(read('buildings', Int16Array)); const py = read('pylons', Int16Array); this.pylons = []; for (let i = 0; i < py.length; i += 2) this.pylons.push([py[i] / 2, py[i + 1] / 2]);
  }
  height(x, z) { const [x0, z0, c, n] = this.grid, u = Math.min(n - 1.001, Math.max(0, (x - x0) / c)), v = Math.min(this.nz - 1.001, Math.max(0, (z - z0) / c)), i = u | 0, j = v | 0, a = u - i, b = v - j, h = this.high, k = j * n + i; return .1 * ((h[k] * (1 - a) + h[k + 1] * a) * (1 - b) + (h[k + n] * (1 - a) + h[k + n + 1] * a) * b); }
  sheet(n) { const gl = this.gl, w = n * 2 + 1, p = new Int8Array(w * w * 2), o = []; for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) { p[(j * w + i) * 2] = i - n; p[(j * w + i) * 2 + 1] = j - n; } for (let j = 0; j + 1 < w; j++) for (let i = 0; i + 1 < w; i++) { const k = j * w + i; if ((i + j) & 1) o.push(k, k + w, k + 1, k + 1, k + w, k + w + 1); else o.push(k, k + w, k + w + 1, k, k + w + 1, k + 1); }
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, p, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.BYTE, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(o), gl.STATIC_DRAW); gl.bindVertexArray(null); return { vao, n: o.length }; }
  // Four gums: a leaning trunk, limbs, and sprays of leaves on cards that take the light as a rounded crown does.
  gum(seed) {
    let s = seed; const chance = () => (s = s * 16807 % 2147483647) / 2147483647, at = [], look = [], leaf = [], order = [], put = (p, n, l) => { at.push(...p); look.push(...n); leaf.push(...l); return at.length / 3 - 1; };
    const limb = (a, b, r0, r1) => { const d = V.unit(V.add(b, a, -1)), u = V.unit(V.cross(d, Math.abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), w = V.cross(d, u), n = 5, k = at.length / 3; for (let i = 0; i <= n; i++) { const t = i / n * 2 * Math.PI, q = V.add(u.map(v => v * Math.cos(t)), w, Math.sin(t)); put(V.add(a, q, r0), q, [i / n, a[1], 0, .7]); put(V.add(b, q, r1), q, [i / n, b[1], 0, .8]); } for (let i = 0; i < n; i++) { const j = k + i * 2; order.push(j, j + 1, j + 2, j + 2, j + 1, j + 3); } };
    const lean = [(chance() - .5) * .16, .42, (chance() - .5) * .16], heart = [lean[0] * 1.2, .66, lean[2] * 1.2]; limb([0, -.03, 0], lean, .026, .017); const ends = [], n = 5 + Math.floor(chance() * 3); for (let i = 0; i < n; i++) { const a = (i + chance() * .7) / n * 2 * Math.PI, r = .16 + .20 * chance(), y = .58 + .32 * chance() * (1.25 - r), e = [lean[0] + Math.cos(a) * r, y, lean[2] + Math.sin(a) * r]; limb(lean, e, .013, .004); ends.push(e); } const top = [lean[0] * 1.6, .88, lean[2] * 1.6]; limb(lean, top, .014, .004); ends.push(top);
    for (const e of ends) for (let i = 0; i < 9; i++) { const c = [e[0] + (chance() - .5) * .24, e[1] + (chance() - .42) * .17, e[2] + (chance() - .5) * .24], z = .085 + .055 * chance(), t = chance() * 6.283, tip = (chance() - .5) * 1.5, r = [Math.cos(t), 0, Math.sin(t)], u = [-Math.sin(t) * Math.sin(tip), Math.cos(tip), Math.cos(t) * Math.sin(tip)], out = V.add(c, heart, -1), m = V.unit([out[0] * 1.2, out[1] * 1.3 + .07, out[2] * 1.2]), deep = Math.min(1, Math.max(.12, Math.hypot(out[0], out[1] * 1.3, out[2]) * 2.9 + (out[1]) * .9)), f = Math.floor(chance() * 4), k = at.length / 3; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) put(V.add(V.add(c, r, a * z), u, b * z), V.unit(V.add(m, V.add(r.map(v => v * a), u, b), .35)), [(f % 2 + (a + 1) / 2 * .96 + .02) / 2, (Math.floor(f / 2) + (b + 1) / 2 * .96 + .02) / 2, 1, deep]); order.push(k, k + 1, k + 2, k, k + 2, k + 3); }
    return { at, look, leaf, order };
  }
  // Sprays of gum leaves, drawn with a pen: long, hanging and a little curved.
  spray() {
    const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); let s = 91; const chance = () => (s = s * 16807 % 2147483647) / 2147483647; for (let q = 0; q < 4; q++) { const x0 = q % 2 * 256, y0 = Math.floor(q / 2) * 256; g.save(); g.beginPath(); g.rect(x0 + 3, y0 + 3, 250, 250); g.clip();
      for (let i = 0; i < 300; i++) { const a = chance() * 6.283, r = Math.sqrt(chance()) * 104, x = x0 + 128 + Math.cos(a) * r, y = y0 + 128 + Math.sin(a) * r * .9, l = 17 + chance() * 20, t = Math.PI / 2 + (chance() - .5) * 2.1, b = (chance() - .5) * 9, k = i / 300, v = .50 + .62 * k * (.6 + .4 * chance()); g.fillStyle = `rgb(${Math.round(76 * v + 14 * chance())},${Math.round(84 * v)},${Math.round(50 * v)})`; const ex = x + Math.cos(t) * l, ey = y + Math.sin(t) * l, nx = -Math.sin(t), ny = Math.cos(t), w = 2.6 + chance() * 1.8; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo((x + ex) / 2 + nx * (b + w), (y + ey) / 2 + ny * (b + w), ex, ey); g.quadraticCurveTo((x + ex) / 2 + nx * (b - w), (y + ey) / 2 + ny * (b - w), x, y); g.fill(); } g.restore(); }
    // Leaves' own colour under the clear parts, so that edges do not go dark when it is made small.
    const d = g.getImageData(0, 0, 512, 512), a = d.data; for (let i = 0; i < a.length; i += 4) if (a[i + 3] < 8) { a[i] = 58; a[i + 1] = 64; a[i + 2] = 38; } return d;
  }
  trees(xz, tall) {
    const gl = this.gl, side = 512, cells = this.woods = [], n = tall.length; let key = null; this.stand = { xz, tall }; for (let i = 0; i < n; i++) { const a = Math.floor(xz[i * 2] / 2 / side), b = Math.floor(xz[i * 2 + 1] / 2 / side), k = a + ',' + b; if (k !== key) { cells.push({ x: (a + .5) * side, z: (b + .5) * side, at: i, n: 0 }); key = k; } cells[cells.length - 1].n++; }
    const vao = this.far_vao = gl.createVertexArray(); gl.bindVertexArray(vao); this.seat_ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.seat_); gl.bufferData(gl.ARRAY_BUFFER, xz, gl.STATIC_DRAW); this.tall_ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.tall_); gl.bufferData(gl.ARRAY_BUFFER, tall, gl.STATIC_DRAW); for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribDivisor(i, 1); }
    this.gums = [11, 29, 47, 83].map(seed => { const g = this.gum(seed), v = gl.createVertexArray(); gl.bindVertexArray(v); [[g.at, 3], [g.look, 3], [g.leaf, 4]].forEach(([d, k], i) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, k, gl.FLOAT, false, 0, 0); }); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(3, 1); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(g.order), gl.STATIC_DRAW); return { v, b, n: g.order.length, l: [] }; });
    const smooth = t => { gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }, blank = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); return t; };
    gl.activeTexture(gl.TEXTURE0); this.leaves = blank(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, this.spray()); smooth(this.leaves);
    // The far ones' pictures: four across, from the side above and from on top below.
    const W = 1024, H = 512, pic = [0, 1].map(() => { const t = blank(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); smooth(t); return t; }), f = gl.createFramebuffer(), d = gl.createRenderbuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); pic.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0)); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, W, H); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clearColor(0, 0, 0, 0); gl.clearBufferfv(gl.COLOR, 0, [.20, .22, .13, 0]); gl.clearBufferfv(gl.COLOR, 1, [.5, .5, 1, 1]); gl.clear(gl.DEPTH_BUFFER_BIT); const g = this.near_tree; this.p.now = null; this.p.use(g); gl.uniform1i(g.u.uFlat, 1); gl.uniform1i(g.u.uLeaves, UNIT.uLeaves); gl.activeTexture(gl.TEXTURE0 + UNIT.uLeaves); gl.bindTexture(gl.TEXTURE_2D, this.leaves); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, null);
    this.gums.forEach((m, i) => { for (const top of [0, 1]) { const view = M.mul(M.box(.5, -2, 2), M.look(top ? [0, -1, 0] : [0, 0, -1], top ? [0, 0, -1] : [0, 1, 0])), mid = M.mul(view, M.move(0, top ? 0 : -.5, 0)); gl.viewport(i * 256, top * 256, 256, 256); gl.uniformMatrix4fv(g.u.uView, false, mid); gl.bindVertexArray(m.v); gl.bindBuffer(gl.ARRAY_BUFFER, m.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(4), gl.DYNAMIC_DRAW); gl.drawElementsInstanced(gl.TRIANGLES, m.n, gl.UNSIGNED_SHORT, 0, 1); } });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.deleteRenderbuffer(d); gl.bindVertexArray(null); pic.forEach(smooth); this.pics = pic; gl.activeTexture(gl.TEXTURE0);
  }
  // Some buildings are being broken, and are drawn sheet by sheet instead (crash.js).
  hide(l) { const key = l ? l.join() : ''; if (key === (this.hidden || '')) return; const gl = this.gl, was = this.hidden ? this.hidden.split(',').map(Number) : []; this.hidden = key; gl.bindBuffer(gl.ARRAY_BUFFER, this.house_); for (const i of was) gl.bufferSubData(gl.ARRAY_BUFFER, i * 16, this.homes, i * 8, 8); for (const i of l || []) gl.bufferSubData(gl.ARRAY_BUFFER, i * 16, new Int16Array(8)); }
  buildings(l) {
    this.homes = l; const gl = this.gl, side = 1024, n = l.length / 8, cells = this.streets = []; let key = null; for (let i = 0; i < n; i++) { const a = Math.floor(l[i * 8] / 2 / side), b = Math.floor(l[i * 8 + 1] / 2 / side), k = a + ',' + b; if (k !== key) { cells.push({ x: (a + .5) * side, z: (b + .5) * side, at: i, n: 0 }); key = k; } cells[cells.length - 1].n++; }
    // Corners: which side, ground eave or ridge, which side, and whether it is roof.
    const p = [], q = (...c) => { const k = c.map(v => v); p.push(...k[0], ...k[1], ...k[2]); if (k[3]) p.push(...k[0], ...k[2], ...k[3]); }; for (const s of [-1, 1]) { q([-1, 0, s, 0], [1, 0, s, 0], [1, 1, s, 0], [-1, 1, s, 0]); q([s, 0, -1, 0], [s, 0, 1, 0], [s, 1, 1, 0], [s, 1, -1, 0]); q([s, 1, -1, 0], [s, 1, 1, 0], [s, 2, 0, 0]); q([-1, 1, s, 1], [1, 1, s, 1], [1, 2, 0, 1], [-1, 2, 0, 1]); }
    this.house_vao = gl.createVertexArray(); gl.bindVertexArray(this.house_vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Int8Array(p), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.BYTE, false, 0, 0); this.house_n = p.length / 4; this.house_ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.house_); gl.bufferData(gl.ARRAY_BUFFER, l, gl.STATIC_DRAW); for (const i of [1, 2]) { gl.enableVertexAttribArray(i); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null);
  }
  // Which close pictures are wanted: the nearest, a little ahead of her counting as nearer.
  async send(t) { t.asked = true; this.asking++; try { const b = await createImageBitmap(new Blob([await this.got(t.name)], { type: 'image/jpeg' }), { colorSpaceConversion: 'none' }); t.picture = b; } catch (e) { t.gone = true; } this.asking--; t.asked = false; }
  attend(eye, way, dt) {
    const gl = this.gl, x = eye[0] + way[0] * 900, z = eye[2] + way[2] * 900; for (const t of this.tiles) t.d = Math.hypot(Math.max(Math.abs((t.x + .5) * TILE - x) - TILE / 2, 0), Math.max(Math.abs((t.z + .5) * TILE - z) - TILE / 2, 0)); const l = [...this.tiles].sort((a, b) => a.d - b.d), want = l.slice(0, this.seats); let changed = false; this.ready = want.every(t => t.seat >= 0 || t.gone);
    for (let i = 0; i < this.seats; i++) this.fade[i] = Math.min(1, this.fade[i] + dt * 1.6);
    for (const t of want) { if (t.seat >= 0 || t.gone) continue; if (!t.picture) { if (!t.asked && this.asking < 4) this.send(t); continue; } if (!this.free.length) { const o = l.slice(this.seats).reverse().find(t => t.seat >= 0); if (!o) continue; this.where[(o.z - this.first[1]) * this.wide[0] + o.x - this.first[0]] = 0; this.free.push(o.seat); o.seat = -1; }
      t.seat = this.free.pop(); this.fade[t.seat] = 0; this.where[(t.z - this.first[1]) * this.wide[0] + t.x - this.first[0]] = t.seat + 1; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.stack); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, t.seat, 1024, 1024, 1, gl.RGB, gl.UNSIGNED_BYTE, t.picture); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); t.picture.close(); t.picture = null; changed = true; if (!this.hurry) break; }
    if (changed) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.maps.uWhere); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, ...this.wide, gl.RED_INTEGER, gl.UNSIGNED_BYTE, this.where); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); }
  }
  hold() { const gl = this.gl; for (const n in this.maps) { gl.activeTexture(gl.TEXTURE0 + UNIT[n]); gl.bindTexture(gl.TEXTURE_2D, this.maps[n]); } gl.activeTexture(gl.TEXTURE0 + UNIT.uTiles); gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.stack); }
  draw(s, view) {
    const gl = this.gl, P = this.p, eye = s.eye, g = this.land, u = g.u; P.use(g, view); gl.uniform4f(u.uGrid, ...this.grid); gl.uniform4f(u.uFar4, ...this.box.far); gl.uniform4f(u.uWide4, ...this.box.wide); gl.uniform4f(u.uField4, ...this.box.field); gl.uniform2i(u.uFirst, ...this.first); gl.uniform1fv(u.uFade, this.fade); gl.uniform1i(u.uClose, eye[1] < 700 ? 1 : 0); gl.bindVertexArray(this.mesh.vao);
    let hole = [1e9, 1e9, -1e9, -1e9]; const low = Math.max(0, Math.floor(Math.log2(Math.max(eye[1], 1) / 160))); for (let l = low; l < 8; l++) { const c = 20 * 2 ** l, x = Math.round(eye[0] / c / 2) * c * 2, z = Math.round(eye[2] / c / 2) * c * 2; gl.uniform4f(u.uRing, x, z, c, this.half); gl.uniform4f(u.uHole, ...hole); gl.drawElements(gl.TRIANGLES, this.mesh.n, gl.UNSIGNED_SHORT, 0); const e = (this.half - .5) * c; hole = [x - e, z - e, x + e, z + e]; }
    const seen = (c, r, reach) => { const x = c.x - eye[0], z = c.z - eye[2], d = Math.hypot(x, z); return d < reach && (d < r * 1.6 || x * s.way[0] + z * s.way[2] > d * .1 - r); };
    if (eye[1] - this.height(eye[0], eye[2]) < 40) { const q = this.tuft, n = this.small ? 96 : 200, m = this.small ? .8 : .6; P.use(q, view); gl.uniform4f(q.u.uGrid, ...this.grid); gl.uniform4f(q.u.uFar4, ...this.box.far); gl.uniform4f(q.u.uField4, ...this.box.field); gl.uniform4f(q.u.uNet, Math.floor(eye[0] / m) - n / 2, Math.floor(eye[2] / m) - n / 2, m, n); gl.bindVertexArray(this.tuft_vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, 27, n * n); }
    this.hide(s.wreck ? s.wreck.broken : null); const h = this.house; P.use(h, view); gl.uniform4f(h.u.uGrid, ...this.grid); gl.bindVertexArray(this.house_vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.house_); for (const c of this.streets) if (seen(c, 760, this.small ? 6000 : 9000)) { gl.vertexAttribIPointer(1, 4, gl.SHORT, 16, c.at * 16); gl.vertexAttribIPointer(2, 4, gl.SHORT, 16, c.at * 16 + 8); gl.drawArraysInstanced(gl.TRIANGLES, 0, this.house_n, c.n); }
    if (P.film.samples > 1) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); const near = this.small ? 180 : 420, reach = this.small ? 3400 : 5600, t = this.far_tree; P.use(t, view); gl.uniform4f(t.u.uGrid, ...this.grid); gl.uniform2f(t.u.uReach, near, reach); gl.bindVertexArray(this.far_vao); for (const c of this.woods) if (seen(c, 380, reach)) { gl.bindBuffer(gl.ARRAY_BUFFER, this.seat_); gl.vertexAttribPointer(0, 2, gl.SHORT, false, 0, c.at * 4); gl.bindBuffer(gl.ARRAY_BUFFER, this.tall_); gl.vertexAttribPointer(1, 1, gl.UNSIGNED_BYTE, false, 0, c.at); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, c.n); }
    for (const m of this.gums) m.l.length = 0; const { xz, tall } = this.stand; for (const c of this.woods) if (seen(c, 380, near + 380)) for (let i = c.at; i < c.at + c.n; i++) { if (this.fallen && this.fallen.has(i)) continue; const x = xz[i * 2] / 2, z = xz[i * 2 + 1] / 2; if (Math.hypot(x - eye[0], z - eye[2], eye[1] - this.height(x, z)) < near + 15) { const k = Math.abs(xz[i * 2] * 7 + xz[i * 2 + 1] * 13); this.gums[k % 4].l.push(x, z, tall[i] / 8, k * .618 % 1); } }
    const m = this.near_tree; P.use(m, view); gl.uniform1i(m.u.uFlat, 0); gl.uniform4f(m.u.uGrid, ...this.grid); gl.activeTexture(gl.TEXTURE0 + UNIT.uLeaves); gl.bindTexture(gl.TEXTURE_2D, this.leaves); for (const q of this.gums) if (q.l.length) { gl.bindVertexArray(q.v); gl.bindBuffer(gl.ARRAY_BUFFER, q.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(q.l), gl.DYNAMIC_DRAW); gl.drawElementsInstanced(gl.TRIANGLES, q.n, gl.UNSIGNED_SHORT, 0, q.l.length / 4); }
    gl.bindTexture(gl.TEXTURE_2D, this.pics[0]); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.bindVertexArray(null);
  }
}
