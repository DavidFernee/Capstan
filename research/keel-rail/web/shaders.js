// What things look like: every shader of the train simulator. Places are metres, x east, y up, z south, and reach the shaders beside the eye, which keeps them fine.
'use strict';
const TOP_ = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DArrayShadow; precision highp usampler2DArray;
`;
const UNIT = { uDark: 0, skymap: 1, skysoft: 2, uLook: 3, uFeel: 4, uHigh: 5, uSorts: 6, uFar: 7, uCover: 8, uTrees: 9, uSeat: 10, uGlass: 11, uDash: 12, uMoves: 13, uColours: 14, uSlopes: 15 };
const LIGHT_ = `
uniform vec3 uSun, uSunlight, uEye; uniform sampler2DArrayShadow uDark; uniform mat4 uShade[3]; uniform vec3 uTexel; uniform sampler2D uCover; uniform vec4 uBox; uniform float uTime;
` + Light.SKY + `
float chance(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float lumps(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(chance(i), chance(i + vec2(1, 0)), f.x), mix(chance(i + vec2(0, 1)), chance(i + 1.), f.x), f.y); }
float drift(vec2 p) { return lumps(p) * .5 + lumps(p * 2.13 + 7.7) * .3 + lumps(p * 4.7 + 3.1) * .2; }
// How much of the sun reaches a place: three maps, each four times as wide as the last.
float shade(vec3 p, vec3 n) {
  float away = length(p);
  for (int k = 0; k < 3; k++) {
    vec4 q = uShade[k] * vec4(p + n * uTexel[k] * 1.6 + uSun * uTexel[k] * .8, 1.); vec3 u = q.xyz * .5 + .5;
    if (abs(q.x) < .96 && abs(q.y) < .96 && u.z < 1.) {
      vec2 t = 1. / vec2(textureSize(uDark, 0).xy); float s = 0., spin = chance(gl_FragCoord.xy) * 6.28; mat2 r = mat2(cos(spin), sin(spin), -sin(spin), cos(spin));
      for (int i = 0; i < 5; i++) { float a = float(i) * 2.4, d = sqrt(float(i) + .4) * .62; s += texture(uDark, vec4(u.xy + r * vec2(cos(a), sin(a)) * d * t, float(k), u.z)); }
      s /= 5.; return k == 2 ? mix(s, 1., smoothstep(.8, .96, max(abs(q.x), abs(q.y)))) : s;
    }
  } return 1.; }
// What stands over a place: a map from above holds the height of the lowest ceiling and how much of the sky it shuts out. 0 open, 1 deep inside.
vec2 under(vec3 p) { vec3 w = p + uEye; vec4 c = texture(uCover, (w.xz - uBox.xy) / (uBox.zw - uBox.xy)); float top = c.r * 64. - 4.; return vec2(c.g, c.b) * smoothstep(top + .1, top - .5, w.y); }
float bump_(float c, float a) { float d = c * c * (a * a - 1.) + 1.; return a * a / (3.1416 * d * d); }
vec3 hazed(vec3 c, vec3 at) { float d = length(at); vec3 e = at / d; float k = 1. - exp(-d / 7000. - d * d / 9e7); return mix(c, sky_seen(normalize(vec3(e.x, max(e.y, .03), e.z)), 4.) * .92, k); }
// Light on a surface: at, beside the eye; n the way it faces, g the way its flat faces; c its colour; open how much sky it sees.
vec3 seen(vec3 at, vec3 n, vec3 g, vec3 c, float rough, vec3 f0, float open) {
  vec3 e = normalize(-at); if (dot(n, e) < .02) n = normalize(n + e * (.02 - dot(n, e))); vec2 lid = under(at); open *= 1. - .93 * lid.x;
  float nl = max(dot(n, uSun), 0.), nv = max(dot(n, e), .02), dark = nl > 0. ? shade(at, g) * smoothstep(-.02, .10, dot(g, uSun)) : 0.;
  vec3 h = normalize(uSun + e), F = f0 + (1. - f0) * pow(1. - max(dot(h, e), 0.), 5.); float a = max(rough * rough, .004), k = (rough + 1.) * (rough + 1.) / 8., vis = 1. / (4. * (nv * (1. - k) + k) * (max(nl, .001) * (1. - k) + k));
  vec3 glint = F * min(bump_(max(dot(n, h), 0.), a) * vis * nl, 24.), r = reflect(-e, n), Fe = f0 + (max(vec3(1. - rough), f0) - f0) * pow(1. - nv, 5.);
  vec3 low = vec3(.15, .14, .12) * (uSunlight * uSun.y * .7 + sky_light(vec3(0, 1, 0))), mirror = mix(low, sky_seen(vec3(r.x, abs(r.y), r.z), rough * 6.), smoothstep(-.05 - rough * .3, .05 + rough * .3, r.y)) * open;
  vec3 sky = sky_light(n); sky = mix(sky, vec3(dot(sky, vec3(.3, .5, .2))) * vec3(1.04, 1., .95), .42); vec3 lamps = vec3(1.0, .86, .66) * lid.y * (.34 + .26 * abs(n.y));
  return c * (uSunlight * nl * dark + sky * open + lamps) + (mirror + lamps * .5) * Fe * (1. - rough * .35) + uSunlight * glint * dark; }
`;
const STUFF_ = `
uniform sampler2DArray uLook, uFeel;
// Metres to one picture of each stuff, in the order web/stuffs.py packs them.
const float WIDE_[16] = float[16](1.4, 3.6, 3., 3., 3.4, 2.6, 2.4, 1.5, 1.9, 3., 2.2, 1.8, 1.7, 3., 2.4, 2.1);
vec3 plain(vec3 c) { return c * c * (c * .3 + .7); }
mat3 frame_(vec3 n, vec3 p, vec2 u) { vec3 a = dFdx(p), b = dFdy(p); vec2 c = dFdx(u), d = dFdy(u); vec3 x = cross(b, n), y = cross(n, a), t = x * c.x + y * d.x, s = x * c.y + y * d.y; float m = inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-12)); return mat3(t * m, s * m, n); }
`;
const UNFOLD_ = `vec3 unfold(vec2 e) { vec3 n = vec3(e.x, 1. - abs(e.x) - abs(e.y), e.y); if (n.y < 0.) n.xz = (1. - abs(n.zx)) * vec2(n.x < 0. ? -1. : 1., n.z < 0. ? -1. : 1.); return normalize(n); }
`;

// ---- things built in world.js: places, the way they face, metres along and up, a colour and what they are made of ----
const MADE_V = TOP_ + UNFOLD_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec2 aLay; layout(location=3) in vec4 aHue;
uniform mat4 uView, uSet; out vec3 vAt, vLook; out vec2 vLay; out vec3 vHue; flat out int vSort;
void main() { vAt = (uSet * vec4(aAt, 1.)).xyz; vLook = mat3(uSet) * unfold(aLook); vLay = aLay; vHue = aHue.rgb; vSort = int(aHue.a + .5); gl_Position = uView * vec4(vAt, 1.); }`;
const MADE_F = TOP_ + LIGHT_ + STUFF_ + `
in vec3 vAt, vLook; in vec2 vLay; in vec3 vHue; flat in int vSort; out vec4 oOut; uniform sampler2D uGlass, uDash; uniform float uShut;
void main() {
  vec3 g = normalize(vLook); if (dot(g, vAt) > 0. && vSort != 32) g = -g; vec3 n = g, c, f0 = vec3(.04); float rough = .7, open = 1.; vec3 w = vAt + uEye;
  if (vSort == 27) {
    // A sleeper: grey concrete, darkened down the middle by what trains drop, browned by the rails, and here and there half under the stones.
    float z = abs(vLay.y), own = vHue.r / 154., big = drift(w.xz * .06); vec2 u = w.xz / 2.6; vec3 k = texture(uLook, vec3(u, 4.)).rgb; c = vec3(dot(k, vec3(.3, .5, .2))) * vec3(1., .965, .90) * .50 * own * own * (.62 + .7 * big); c *= mix(1., .55, smoothstep(.62, .1, z) * (.5 + .6 * drift(w.xz * .5 + 4.)));
    float rust = exp(-pow((z - .836) / .15, 2.)); c = mix(c, vec3(.085, .046, .026), rust * (.45 + .35 * big)); float lie = lumps(w.xz * 11.) * .55 + lumps(w.xz * 27.) * .3 + .35 * smoothstep(.85, 1.3, z) + .22 * smoothstep(.05, .125, abs(vLay.x)) + .35 * (big - .5); float on = smoothstep(.70, .76, lie); c = mix(c, texture(uLook, vec3(w.xz / WIDE_[0], 0.)).rgb * vec3(.95, .88, .8), on); rough = .88; }
  else if (vSort < 16) { float k = float(vSort); vec2 u = vLay / WIDE_[vSort]; c = texture(uLook, vec3(u, k)).rgb * pow(vHue / 128., vec3(1.6)); vec4 f = texture(uFeel, vec3(u, k)); vec3 m = vec3(f.xy * 2. - 1., 0.); m.z = sqrt(max(1. - dot(m.xy, m.xy), .05)); n = normalize(frame_(g, vAt, u) * m); rough = max(f.z, .3);
    float old = drift(w.xz * .23 + w.y * .31); c *= .78 + .44 * old; if (vSort == 4 || vSort == 9) { float run = lumps(vec2(vLay.x * 1.7, vLay.y * .12)); c *= mix(1., .62, smoothstep(.45, .95, run) * .8); }
    if (vSort == 3) { vec3 soft = textureLod(uLook, vec3(u, k), 6.).rgb * pow(vHue / 128., vec3(1.6)); c = mix(c, soft * (.80 + .16 * old + .12 * chance(floor(w.xz * 160.)) * exp(-length(vAt) / 9.)), .72); n = normalize(mix(n, g, .55)); float stain = smoothstep(.62, .80, drift(w.xz * .55 + 11.)); c *= 1. - .28 * stain; }
    if (vSort == 0) { open = .85; } }
  else { c = pow(vHue / 255., vec3(2.2));
    if (vSort == 16) { rough = .42; c *= .88 + .2 * drift(vLay * 1.3 + w.xz * .1); }
    else if (vSort == 17) { float z = drift(vLay * 9. + w.y); rough = .38 + .2 * z; f0 = c * (.8 + .3 * z); c *= .25; }
    else if (vSort == 18) { oOut = vec4(hazed(c * 5., vAt), 1.); return; }
    else if (vSort == 19) { float z = lumps(vLay * vec2(40., 1.3)); rough = .16 + .12 * z; f0 = vec3(.62, .60, .57) * (.8 + .25 * z); c = vec3(.02); }                       // the running face of a rail
    else if (vSort == 20) { float z = drift(vLay * 6.); c = mix(vec3(.115, .055, .030), vec3(.20, .115, .070), z); rough = .92; }                                           // rust and brake dust
    else if (vSort == 21) { rough = .06; f0 = vec3(.06); c *= .3; }
    else if (vSort == 22) { vec2 q = fract(vLay / .05) - .5; float d = length(q), far = smoothstep(.006, .03, max(fwidth(vLay.x), fwidth(vLay.y))); vec2 lean = d < .36 ? q * 2.2 * (1. - far) : vec2(0.); n = normalize(n + vec3(lean.x, 0., lean.y)); c *= mix(.86, 1., drift(vLay * 1.7)) * (1. - .3 * smoothstep(.5, .9, drift(vLay * .8 + 9.))); rough = .75; }
    else if (vSort == 24) { vec4 q = texture(uGlass, vLay); if (q.a < .5) discard; c = q.rgb; rough = .5; }
    else if (vSort == 26) { vec4 q = texture(uDash, vLay); vec3 e = normalize(-vAt); float F = .04 + .96 * pow(1. - max(dot(g, e), 0.), 5.); vec3 day = uSunlight * .06 + sky_light(vec3(0, 1, 0)) * .10; oOut = vec4(q.rgb * (.55 + day * .8) + day * F * .8 + vec3(.004), 1.); return; }
    else if (vSort == 32) { rough = .95; f0 = vec3(0.); c *= 1.25; }
    else if (vSort == 23) { rough = .95; c *= .8 + .4 * drift(vLay * 3.); }
  }
  if (uShut > 0.) { rough = max(rough, .62); c *= 1.5; } open *= 1. - uShut; oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, open), vAt), 1.); }`;

// ---- the ground: squares near the line, from pictures of heights and of what lies there ----
const GROUND_ = `
uniform sampler2D uFar;
const int GRASS = 0, DRY = 1, BALLAST = 2, ROAD = 3, PATH = 4, PAVED = 5, STONE = 6, WATER = 7, EARTH = 8, TURF = 9, YARD = 10;
const int LAYER_[11] = int[11](1, 2, 0, 3, 5, 6, 12, 13, 13, 1, 5);
const vec3 TINT_[11] = vec3[11](vec3(.62, .84, .42), vec3(.46, .43, .31), vec3(1.08, 1.02, .96), vec3(1.05), vec3(1.25, 1.2, 1.1), vec3(1.05), vec3(1.), vec3(1.), vec3(.62, .56, .46), vec3(.56, .86, .36), vec3(.62, .60, .50));
vec3 water(vec3 at, out float rough) { return vec3(0.); }
vec4 ground_(int s, vec3 at, vec3 g, inout vec3 n, out float rough, float near) {
  vec3 w = at + uEye; float big = drift(w.xz * .021), mid = drift(w.xz * .19 + 5.); int l = LAYER_[s]; float wide = WIDE_[l]; vec2 u = w.xz / wide; vec3 c = texture(uLook, vec3(u, float(l))).rgb; vec4 f = texture(uFeel, vec3(u, float(l)));
  if (s != BALLAST && s != ROAD) { vec2 v = mat2(.8, .6, -.6, .8) * w.xz / (wide * 2.7); c = mix(c, texture(uLook, vec3(v, float(l))).rgb, .45); }
  c *= TINT_[s]; if (s == GRASS || s == TURF) { c = mix(c, c * vec3(1.45, 1.12, .82), smoothstep(.45, .75, big) * (s == GRASS ? .8 : .25)); c *= .75 + .5 * mid; }
  if (s == DRY) { vec3 green = texture(uLook, vec3(u * .8, 1.)).rgb * vec3(.66, .84, .46); c = mix(c, green, smoothstep(.42, .62, mid) * .75); c *= .7 + .5 * big; }
  if (s == YARD) { c = mix(c, texture(uLook, vec3(u, 1.)).rgb * vec3(.66, .80, .45), smoothstep(.40, .60, drift(w.xz * .11))); }
  if (s == ROAD) c *= .8 + .4 * mid; if (s == BALLAST) c *= mix(vec3(1.), vec3(.86, .76, .64), smoothstep(.35, .8, mid)) * (.85 + .3 * big);
  vec3 m = vec3(f.xy * 2. - 1., 0.); m.z = sqrt(max(1. - dot(m.xy, m.xy), .05)); float lean = s == BALLAST ? 1. : 1.2; n = normalize(g + (vec3(m.x, 0., -m.y) * lean / max(m.z, .3)) * near); rough = max(f.z, .55); return vec4(c, 1.); }
vec3 river(vec3 at) { vec3 w = at + uEye, e = normalize(-at); float d = length(at); vec2 p = w.xz; vec2 s = vec2(0.); float a = exp(-d / 260.); s += (vec2(lumps(p * 1.3 + uTime * .5), lumps(p * 1.3 - uTime * .45 + 9.)) - .5) * .10 * a; s += (vec2(lumps(p * .31 + uTime * .16), lumps(p * .31 - uTime * .13 + 4.)) - .5) * .09; vec3 n = normalize(vec3(s.x, 1., s.y)), r = reflect(-e, n); r.y = abs(r.y); float F = .02 + .98 * pow(1. - max(dot(n, e), 0.), 5.); float sun = pow(max(dot(r, uSun), 0.), 700.) * 60. * shade(at, vec3(0, 1, 0)); return hazed(mix(vec3(.052, .048, .026) * (uSunlight * uSun.y * .5 + sky_light(vec3(0, 1, 0))), sky_seen(r, 2.) * (1. - .8 * under(at).x), F) + uSunlight * sun * F, at); }
`;
const NEAR_V = TOP_ + `
layout(location=0) in vec4 aTile; uniform mat4 uView; uniform vec3 uEye; uniform sampler2DArray uHigh; out vec3 vAt; out vec2 vIn; flat out float vTile;
void main() { ivec2 g = ivec2(gl_VertexID % 65, gl_VertexID / 65); float h = texelFetch(uHigh, ivec3(g, int(aTile.z)), 0).r; vIn = vec2(g) / 64.; vTile = aTile.z; vAt = vec3(aTile.x + float(g.x) * 2., h, aTile.y + float(g.y) * 2.) - uEye; gl_Position = uView * vec4(vAt, 1.); }`;
const NEAR_F = TOP_ + LIGHT_ + STUFF_ + GROUND_ + `
in vec3 vAt; in vec2 vIn; flat in float vTile; out vec4 oOut; uniform usampler2DArray uSorts; uniform sampler2DArray uHigh;
int at_(ivec2 i) { return int(texelFetch(uSorts, ivec3(clamp(i, ivec2(0), ivec2(255)), int(vTile)), 0).r); }
void main() {
  vec3 w = vAt + uEye; float d = length(vAt); vec2 step_ = vec2(1. / 64., 0.); vec2 u = (vIn * 64. + .5) / 65.; float e = 1. / 65.;
  vec3 g = normalize(vec3(texture(uHigh, vec3(u - vec2(e, 0.), vTile)).r - texture(uHigh, vec3(u + vec2(e, 0.), vTile)).r, 4., texture(uHigh, vec3(u - vec2(0., e), vTile)).r - texture(uHigh, vec3(u + vec2(0., e), vTile)).r)), n = g;
  // What lies here: of the four dots about this place the kind with the most weight, so that edges run smoothly; ragged where grass grows.
  vec2 p = vIn * 256. - .5; vec2 rag = vec2(lumps(w.xz * 3.1), lumps(w.xz * 3.1 + 31.)) - .5; ivec2 i0 = ivec2(floor(p)); int near0 = at_(ivec2(round(p))); if (near0 != ROAD && near0 != PAVED && near0 != PATH) p += rag * 1.5; ivec2 i = ivec2(floor(p)); vec2 f = p - vec2(i);
  int s0 = at_(i), s1 = at_(i + ivec2(1, 0)), s2 = at_(i + ivec2(0, 1)), s3 = at_(i + 1); vec4 k = vec4((1. - f.x) * (1. - f.y), f.x * (1. - f.y), (1. - f.x) * f.y, f.x * f.y);
  int s = s0; float best = k.x + (s1 == s0 ? k.y : 0.) + (s2 == s0 ? k.z : 0.) + (s3 == s0 ? k.w : 0.), v = k.y + (s2 == s1 ? k.z : 0.) + (s3 == s1 ? k.w : 0.); if (v > best) { best = v; s = s1; } v = k.z + (s3 == s2 ? k.w : 0.); if (v > best) { best = v; s = s2; } if (k.w > best) s = s3;
  // Edges of what people lay are straight or smoothly bent, though the map's dots make steps of them: near one, every dot within a metre has its say.
  if (d < 160. && (s0 != s1 || s0 != s2 || s0 != s3 || at_(i + ivec2(-1)) != s0 || at_(i + 2) != s0 || at_(i + ivec2(-1, 2)) != s0 || at_(i + ivec2(2, -1)) != s0)) { int who[4] = int[4](s0, s1, s2, s3); vec4 say = vec4(0.); for (int y = -2; y < 4; y++) for (int x = -2; x < 4; x++) { vec2 r = vec2(x, y) - f; float l = exp(-dot(r, r) * .42); int q = at_(i + ivec2(x, y)); say += l * vec4(q == s0, q == s1, q == s2, q == s3); } float top = max(max(say.x, say.y), max(say.z, say.w)); s = say.x == top ? who[0] : say.y == top ? who[1] : say.z == top ? who[2] : who[3]; }
  if (s == WATER && (g.y < .985 || w.y > -.7 && w.y < .3)) s = DRY;                 // the bank, where the map's water runs up its side
  if (g.y < .955 && (s == PAVED || s == PATH || s == ROAD || s == YARD)) s = drift(w.xz * .07) < .5 ? DRY : GRASS;                                      // nobody paves a bank
  if (s == WATER) { oOut = vec4(river(vAt), 1.); return; }
  float rough, near = exp(-d / 90.); vec3 c = ground_(s, vAt, g, n, rough, near).rgb;
  // Where another kind lies close by, some of it is mixed in, clump by clump.
  { vec4 other = vec4(s0 != s ? k.x : 0., s1 != s ? k.y : 0., s2 != s ? k.z : 0., s3 != s ? k.w : 0.); float o = max(max(other.x, other.y), max(other.z, other.w)); int q = other.x == o ? s0 : other.y == o ? s1 : other.z == o ? s2 : s3; if (o > .04 && d < 260. && q != WATER && s != ROAD && s != PAVED && s != PATH) { vec3 n2; float r2; vec3 c2 = ground_(q, vAt, g, n2, r2, near).rgb; float m = clamp(o * .95 + (lumps(w.xz * 9.) - .5) * .5, 0., .5); c = mix(c, c2, m); n = normalize(mix(n, n2, m)); } }
  vec3 far = plain(texture(uFar, (w.xz - uBox.xy) / (uBox.zw - uBox.xy)).rgb); c = mix(c, far * (.75 + .5 * drift(w.xz * .05)), smoothstep(90., 320., d));
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, vec3(.03), 1.), vAt), 1.); }`;
const FAR_V = TOP_ + `
layout(location=0) in vec3 aAt; uniform mat4 uView; uniform vec3 uEye; out vec3 vAt; void main() { vAt = aAt - uEye; gl_Position = uView * vec4(vAt, 1.); }`;
const FAR_F = TOP_ + LIGHT_ + STUFF_ + GROUND_ + `
in vec3 vAt; out vec4 oOut; uniform sampler2D uSeat;
bool fine(ivec2 k) { return all(greaterThanEqual(k, ivec2(0))) && all(lessThan(k, textureSize(uSeat, 0))) && texelFetch(uSeat, k, 0).r > .5; }
void main() { vec3 w = vAt + uEye; vec2 b = (w.xz - uBox.xy) / 128., q = fract(b) * 128.; bool in_ = all(greaterThan(w.xz, uBox.xy)) && all(lessThan(w.xz, uBox.zw)); ivec2 k = ivec2(b), e = ivec2(q.x < 1.5 ? -1 : q.x > 126.5 ? 1 : 0, q.y < 1.5 ? -1 : q.y > 126.5 ? 1 : 0);
  // It gives way to the fine squares, and laps under them by a little only at their outer edge: between two of them it would stand over the rails.
  if (in_ && fine(k) && fine(k + ivec2(e.x, 0)) && fine(k + ivec2(0, e.y)) && fine(k + e)) discard;
  vec3 g = normalize(cross(dFdy(vAt), dFdx(vAt))); if (g.y < 0.) g = -g; vec4 t = texture(uFar, (w.xz - uBox.xy) / (uBox.zw - uBox.xy)); if (in_ && t.a < .5) { oOut = vec4(river(vAt), 1.); return; } vec3 c = in_ ? plain(t.rgb) : vec3(.10, .115, .055); c *= .7 + .6 * drift(w.xz * .05);
  oOut = vec4(hazed(c * (uSunlight * max(dot(g, uSun), 0.) * shade(vAt, g) + sky_light(g)), vAt), 1.); }`;

// ---- buildings: walls whose windows, sills and doors are worked out dot by dot ----
const WALL_V = TOP_ + UNFOLD_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec4 aLay; layout(location=3) in vec4 aKind;
uniform mat4 uView; uniform vec3 uEye; out vec3 vAt, vLook; out vec2 vLay; flat out vec2 vAll; flat out vec4 vKind;
void main() { vAt = aAt - uEye; vLook = unfold(aLook); vLay = aLay.xy; vAll = aLay.zw; vKind = aKind; gl_Position = uView * vec4(vAt, 1.); }`;
const WALL_F = TOP_ + LIGHT_ + STUFF_ + `
in vec3 vAt, vLook; in vec2 vLay; flat in vec2 vAll; flat in vec4 vKind; out vec4 oOut;                  // vLay: metres along the wall and up; vAll: how long and high it is; vKind: two chances, sort, side
float die(float k) { return fract(sin(vKind.x * 12.9898 + vKind.y * 78.233 + k * 37.719) * 43758.5453); }
void main() {
  vec3 g = normalize(vLook); if (dot(g, vAt) > 0.) g = -g; vec3 w = vAt + uEye; int sort = int(vKind.z + .5); vec2 p = vLay; float d = length(vAt), wide = fwidth(p.x) + fwidth(p.y);
  // What it is built of.
  float a = die(1.), b = die(2.); int l = 7; vec3 tint = vec3(1.); float storey = 3.1, bay = 3.2, ww = .42, wh = .46, sill = .30, deep = .16; bool grid = false, blind = false;
  if (sort == 0) { l = a < .34 ? 7 : a < .48 ? 8 : a < .6 ? 15 : 9; if (l == 9) tint = b < .3 ? vec3(1.25, 1.2, 1.1) : b < .5 ? vec3(1.1, 1.0, .82) : b < .7 ? vec3(.9, 1., 1.05) : b < .85 ? vec3(.62, .66, .70) : vec3(1.35); if (l == 7) tint = vec3(.92, .80, .74); storey = 3.2; bay = 2.7 + b; ww = .34; wh = .50; sill = .26; }
  else if (sort == 1) { l = a < .30 ? 11 : a < .55 ? 7 : a < .75 ? 4 : 15; if (l == 11) tint = b < .3 ? vec3(.55, .62, .66) : b < .6 ? vec3(1.) : vec3(.95, .88, .72); if (l == 7) tint = vec3(.86, .74, .68); storey = 4.2; bay = 4.6 + 2. * b; ww = .55; wh = .34; sill = .46; blind = die(3.) < .3; }
  else if (sort == 2) { grid = die(3.) < .62; l = a < .5 ? 4 : 5; tint = b < .3 ? vec3(1.3, 1.3, 1.27) : b < .6 ? vec3(.8, .82, .85) : b < .82 ? vec3(.46, .49, .53) : vec3(.95, .74, .60); storey = 3.7; bay = grid ? 1.5 : 3.; ww = grid ? .93 : .62; wh = grid ? .80 : .58; sill = grid ? .16 : .24; deep = grid ? .04 : .3; }
  else if (sort == 5) { l = 4; storey = 5.; bay = 6.; ww = .8; wh = .5; }
  else if (sort == 6) { l = 12; tint = vec3(1.5, 1.35, 1.15); storey = 9.; bay = 5.; ww = .24; wh = .6; }
  else { l = a < .24 ? 7 : a < .36 ? 8 : a < .47 ? 15 : a < .72 ? 9 : a < .9 ? 4 : 5; if (l == 9) tint = b < .35 ? vec3(1.3, 1.28, 1.2) : b < .55 ? vec3(.45, .47, .50) : b < .75 ? vec3(1.15, 1.05, .9) : vec3(.95, .75, .62); if (l == 4 || l == 5) tint = b < .3 ? vec3(1.35, 1.35, 1.3) : b < .55 ? vec3(.95, .93, .9) : b < .8 ? vec3(.55, .57, .6) : vec3(1.1, .86, .68); if (l == 7) tint = vec3(.95, .85, .8); storey = 3.2; bay = 2.6 + 1.8 * b; ww = .46 + .3 * die(4.); wh = .50 + .16 * die(5.); sill = .22; deep = .2; }
  vec2 u = p / WIDE_[l]; vec3 c = texture(uLook, vec3(u, float(l))).rgb; if (l == 4 || l == 5) c = mix(c, vec3(dot(c, vec3(.3, .5, .2))), .75); c *= tint; vec4 f = texture(uFeel, vec3(u, float(l))); vec3 m = vec3(f.xy * 2. - 1., 0.); m.z = sqrt(max(1. - dot(m.xy, m.xy), .05)); vec3 n = normalize(frame_(g, vAt, p) * m); float rough = max(f.z, .4); vec3 f0 = vec3(.04), glow = vec3(0.);
  float weather = drift(p * vec2(.35, .2) + vKind.xy); c *= .74 + .46 * weather; c *= mix(.72, 1., smoothstep(0., .9, p.y)) * mix(1., .80, smoothstep(vAll.y - .9, vAll.y, p.y) * lumps(vec2(p.x * 3., 1.)));
  // Windows: whole bays and storeys, fitted to this wall.
  float bays = floor(max(vAll.x - .6, 0.) / bay), floors = max(1., floor((vAll.y - .5) / storey)); float bw = bays > 0. ? (vAll.x - .6) / bays : 1., fh = (vAll.y - .5) / floors; vec2 q = vec2((p.x - .3) / bw, p.y / fh), cell = floor(q), r = q - cell; float shop = 0.;
  bool on = bays > 0. && cell.x >= 0. && cell.x < bays && cell.y >= 0. && cell.y < floors && !blind; float luck = chance(cell + vKind.xy * 91.); float w0 = ww, h0 = wh, s0 = sill; if (sort == 3 && cell.y < .5 && die(6.) < .55) { w0 = .86; h0 = .66; s0 = .12; shop = 1.; } if (!grid && luck < .10 && shop < .5) on = false; if (sort == 0 && vAll.x < 5.) on = on && luck > .4;
  if (on) {
    vec2 lo = vec2(.5 - w0 * .5, s0), hi = vec2(.5 + w0 * .5, s0 + h0), size = vec2(bw, fh), in_ = (r - lo) * size, out_ = (hi - r) * size; float edge = min(min(in_.x, in_.y), min(out_.x, out_.y)), soft = max(wide, .004); float hole = smoothstep(-soft, soft, edge);
    vec3 e = normalize(-vAt); mat3 fr = frame_(g, vAt, p); vec3 eye = vec3(dot(e, normalize(fr[0])), dot(e, normalize(fr[1])), max(dot(e, g), .12)), sun = vec3(dot(uSun, normalize(fr[0])), dot(uSun, normalize(fr[1])), max(dot(uSun, g), .05));
    // The pane lies back in the wall: look along the slant to see whether it is pane or the side of the hole.
    vec2 back_ = r * size - eye.xy / eye.z * deep, lo2 = lo * size, hi2 = hi * size; bool side = back_.x < lo2.x || back_.x > hi2.x || back_.y < lo2.y || back_.y > hi2.y; vec2 v = (back_ - lo2) / (hi2 - lo2);
    vec2 sh = back_ + sun.xy / sun.z * deep; float shut = step(lo2.x, sh.x) * step(sh.x, hi2.x) * step(sh.y, hi2.y) * step(lo2.y, sh.y); float far = smoothstep(.10, .35, wide);
    vec2 bars = vec2(w0 * bw > 1.5 ? 2. : 1., sort == 0 ? 2. : 1.); if (shop > .5) bars = vec2(3., 1.); if (grid) bars = vec2(1.); vec2 y = abs(fract(v * bars) - .5) * 2., t = 1. - .055 * bars * 2. / ((hi2 - lo2)) * .8; float bar = max(smoothstep(t.x - .01, t.x, y.x), smoothstep(t.y - .01, t.y, y.y)) * (1. - far * .6);
    vec3 pane = grid ? mix(vec3(.02, .035, .045), vec3(.05, .07, .075), die(7.)) : vec3(.022, .025, .026); if (luck > .55 && !grid) { float curtain = step(v.y, 1.) * step(luck * 1.6 - .75, v.y); pane = mix(pane, vec3(.42, .39, .33) * (.7 + .3 * sin(v.x * 60.)), curtain * .55); }
    vec3 ghost = normalize(g + (vec3(chance(cell + 3.), chance(cell + 5.), chance(cell + 7.)) - .5) * .02); vec3 rr = reflect(-e, ghost); float F = .05 + .95 * pow(1. - max(dot(ghost, e), 0.), 5.); if (grid) F = max(F, .30); vec3 sky = rr.y > 0. ? sky_seen(rr, 1.5) : vec3(.12); float city = smoothstep(.10, .34, rr.y + .16 * lumps(vec2(atan(rr.z, rr.x) * 9., 2.)));
    vec3 paint = die(8.) < .6 ? vec3(.62, .61, .57) : vec3(.06, .065, .07); if (grid) paint = vec3(.12, .13, .14); vec3 frame = paint; float sunny = shut * max(dot(g, uSun), 0.) * shade(vAt, g); vec3 fill = sky_light(g) * .7 * (1. - .9 * under(vAt).x);
    vec3 look = mix(pane * (uSunlight * sunny * .7 + fill) + mix(vec3(.07, .068, .06) * (uSunlight * .5 + .3), sky, city) * F, frame * (uSunlight * sunny + fill), bar); if (side && far < 1.) look = mix(c * .8 * (fill * .9 + uSunlight * .12), look, far); float lit_ = step(.93, luck) * under(vAt).y; look += vec3(1., .8, .5) * lit_;
    vec3 wall = seen(vAt, n, g, c, rough, f0, 1.); float under_ = smoothstep(.10, .02, abs(out_.y + .06)) * step(lo.x - .03, r.x) * step(r.x, hi.x + .03); wall *= 1. - .25 * under_ * (1. - far); float ledge = step(-.10, in_.y) * step(in_.y, 0.) * step(-.10, in_.x) * step(-.10, out_.x); wall = mix(wall, seen(vAt, g, g, vec3(.42, .40, .36), .8, f0, 1.), ledge * (grid ? 0. : 1.) * (1. - far));
    oOut = vec4(hazed(mix(wall, look, hole), vAt), 1.); return; }
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, 1.), vAt), 1.); }`;

// ---- trees: pictures from eight sides, stood up to face the eye ----
const TREE_V = TOP_ + `
layout(location=0) in vec2 aCorner; layout(location=1) in vec4 aTree; layout(location=2) in vec4 aMore; uniform mat4 uView; uniform vec3 uEye, uFace; uniform float uFlat; out vec3 vAt; out vec2 vIn; flat out vec4 vSide; flat out vec4 vMore; out vec2 vTurn; flat out float vHigh;
void main() { vHigh = aTree.w; vec3 at = aTree.xyz - uEye; float a = aMore.x; int kind = int(aMore.y + .5); vec2 to = uFlat > .5 ? normalize(uFace.xz) : normalize(-at.xz + 1e-4); vec3 right = vec3(to.y, 0., -to.x); float shape = kind == 0 ? 1.239 : kind == 1 ? 1.286 : kind == 2 ? 1.098 : .983, h = aTree.w;
  float view = fract((atan(to.x, to.y) + a) / 6.2831853 + 2.) * 8.; vSide = vec4(floor(view), mod(floor(view) + 1., 8.), view - floor(view), float(kind)); vIn = aCorner; vMore = aMore; vTurn = to; float sway = sin(aMore.x * 9. + float(gl_VertexID & 1)) * 0.;
  vAt = at + right * aCorner.x * h * shape * .5 * aMore.w + vec3(0., (aCorner.y * .5 + .5) * h, 0.); if (uFlat > .5) { vAt += uFace * 0.; } gl_Position = uView * vec4(vAt, 1.); }`;
const TREE_F = TOP_ + LIGHT_ + `
in vec3 vAt; in vec2 vIn, vTurn; flat in vec4 vSide, vMore; flat in float vHigh; out vec4 oOut; uniform sampler2D uTrees; uniform float uFlat;
void main() { vec2 q = vec2(vIn.x * .5 + .5, .5 - vIn.y * .5) * .992 + .004; vec2 size = vec2(8.), a = (vec2(vSide.x, vSide.w) + q) / size, b = (vec2(vSide.y, vSide.w) + q) / size; vec2 gx = dFdx(q) / size * .72, gy = dFdy(q) / size * .72; vec4 c0 = textureGrad(uTrees, a, gx, gy), c1 = textureGrad(uTrees, b, gx, gy); float k = smoothstep(.25, .75, vSide.z); vec4 c = vec4(mix(c0.rgb * c0.a, c1.rgb * c1.a, k), mix(c0.a, c1.a, k)); c.rgb /= max(c.a, .01);
  float mip = max(0., log2(max(length(gx), length(gy)) * 2304.)); float alpha = clamp((c.a * (1. + mip * .28) - .42) / max(fwidth(c.a), .08) + .5, 0., 1.); if (alpha < .06) discard; if (uFlat > .5) { if (alpha < .5) discard; oOut = vec4(1.); return; }
  vec3 m = mix(textureGrad(uTrees, a + vec2(0., .5), gx, gy).rgb, textureGrad(uTrees, b + vec2(0., .5), gx, gy).rgb, k) * 2. - 1.; vec3 to = vec3(vTurn.x, 0., vTurn.y), right = vec3(vTurn.y, 0., -vTurn.x); vec3 n = normalize(right * m.x + vec3(0., m.y, 0.) + to * m.z);
  vec3 l = c.rgb * c.rgb; float green = smoothstep(-.02, .06, c.g - c.r + .03); int kind = int(vSide.w + .5); vec3 tint = kind == 0 ? vec3(1.9, 1.75, 1.7) : kind == 1 ? vec3(2.0, 3.1, 1.5) : kind == 2 ? vec3(1.35, 1.75, 1.2) : vec3(1.3, 1.5, 1.); l *= mix(vec3(1.3), tint * (.75 + .5 * fract(vMore.x * 7.3)), green) * vMore.z;
  float s = shade(vAt + vec3(uSun.x, 0., uSun.z) * .5 * vHigh / max(length(uSun.xz), .3) + n * .5, n), nl = dot(n, uSun), wrap = clamp(nl * .75 + .25, 0., 1.), through = green * pow(max(dot(normalize(vAt), uSun), 0.), 3.) * .7; float inner = mix(.42, 1., smoothstep(-.6, .7, m.y * .6 + m.z * .5 + .1 + vIn.y * .3));
  vec3 o = l * (uSunlight * (wrap * s + through * s * .6) * mix(.6, 1., inner) + sky_light(n) * inner) + pow(l, vec3(.8)) * vec3(.35, .4, .1) * uSunlight * through * s * .4; oOut = vec4(hazed(o, vAt), alpha); }`;

// ---- shapes from Capstan: carriages and the station building. uPart sets them down ----
const FOLDS_ = `
const float FLAT_ = .24, FOLD_LONG = .60;
// A crushed end, c metres shorter: at d metres from where the end was, how much of that has been taken up by then, and how much of its length the metal there still has.
vec2 squash(float c, float d) { float f = 1. - FLAT_, w = min(1.3, 1.9 * c / f), l = c / f - w * .5, u = clamp((d - l) / w, 0., 1.); return vec2(f * (max(0., min(d, l + w)) - w * u * u * u * (1. - .5 * u)), FLAT_ + f * u * u * (3. - 2. * u)); }
float fold_at(vec3 p, float d) { float e = sign(p.z), y = p.y; return d / (2. * FOLD_LONG) + .22 * sin(d * 1.9 + e) + .22 * (abs(fract(y * .43 + d * .21 + .1 * e) - .5) * 4. - 1.) + .15 * sin(y * 1.9 + e * 1.9 + d * 1.3) + .1 * sin(p.z * 1.6); }
`;
const BODY_V = TOP_ + UNFOLD_ + FOLDS_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec4 aPaint; uniform mat4 uView, uPart; uniform vec3 uMid; uniform float uStep, uLong; uniform vec2 uDoors, uBent, uDent; out vec3 vAt, vLook, vOwn; out vec4 vPaint; out float vBent;
// Leaves of doors, numbered from 200, come out from the side and then slide along it. uDoors: how far open those on +z and on -z are.
const float STUFFS[5] = float[5](80., 56., 73., 10., 6.);
// Crushed ends. uBent: metres the end at x 0 and the far one are shorter. The metal keeps its length: what stood in the crushed length is squashed to FLAT_ of it, so its sheets have to fold, and how deep a fold is follows from that.
// How it goes is after the US railway administration's two-car crash test of 2000 (Documentation of Deformations from the Passenger Rail Two-Car Impact Test, 2003): a roof 50 inches long was squashed into 12, which gives FLAT_;
// its skin bunched upwards in pleats; behind the folds the walls bulged 8 to 16 inches outwards, .30 m here; the end itself stayed nearly flat. That was an older steel carriage. SUPPOSED: that this one goes the same way, and how long a fold is.
vec3 folded(vec3 p, float c, float d, float way) {
  if (c < .01) return p; vec2 q = squash(c, d); float flat_ = sqrt(max(0., 1. - q.y * q.y)), deep = FOLD_LONG * flat_ * (.62 + .38 * sin(d * 2.7 + p.y * 1.15 + 2. * sign(p.z))), t = fold_at(p, d), wave = abs(fract(t) - .5) * 4. - 1., side = smoothstep(.75, 1.3, abs(p.z)) * sign(p.z), roof = smoothstep(2.9, 3.6, p.y), end = smoothstep(1.1, .0, d) * min(c, 1.2), in_ = (1. - abs(side)) * (1. - roof), out_ = (d - c / (1. - FLAT_) - .45) / .75, bulge = .30 * min(c, 1.) * exp(-out_ * out_) * smoothstep(.9, 1.9, p.y) * (1. - .8 * roof);
  p.x += way * (c - q.x + flat_ * smoothstep(0., 1.5, d) * min(c, 1.) * (.10 * sin(p.y * 1.5 + p.z * .9) + .05 * sin(p.y * 4.3 - p.z * 2.1 + d)) + end * .13 * sin(p.z * 1.9) * (1. + .5 * sin(p.y * 2.6 + .6)));
  p.z += side * bulge + side * deep * (.42 * wave + .24) * (1. - .55 * roof) + in_ * deep * .3 * sin(p.y * 5. + d * 6.); p.y += roof * deep * (.30 * wave + .20 * sin(d * 13. + p.z * 3.1 + 2. * sin(p.z * 2.3)) + .42) + in_ * deep * .22 * sin(p.z * 5. + d * 7.);
  vBent = max(vBent, min(1., c * 2.5) * smoothstep(1., .55, q.y)); return p; }
// A car struck on its side at x uDent.y, uDent.x deep, by something as wide as a train.
vec3 dented(vec3 p) { float c = uDent.x; if (c < .01) return p; float u = p.x - uDent.y, k = smoothstep(1.75, 1.15, abs(u)), t = clamp((p.z + .9) / 1.8, 0., 1.), in_ = min(c, 1.15) * k * t; p.z -= in_ * (1. + .10 * sin(p.y * 9. + u * 5.)); p.y += in_ * (.12 * sin(u * 6.) + .10 * smoothstep(.9, 1.4, p.y)); p.z += .22 * c * max(abs(u) - 1.2, 0.); p.x -= sign(u) * .10 * c * smoothstep(1., 2.2, abs(u)); vBent = min(1., c * 3.) * smoothstep(2.3, 1.0, abs(u)) * (.35 + .65 * t); return p; }
void main() { vBent = 0.; vec3 p = aAt * uStep + uMid; float stuff = aPaint.a; vOwn = p; if (stuff > 199.5) { bool inner = stuff > 209.5; stuff -= inner ? 210. : 200.; float o = p.z > 0. ? uDoors.x : uDoors.y; p.z += sign(p.z) * .085 * smoothstep(0., .18, o); p.x += (inner ? 1. : -1.) * .655 * smoothstep(.12, 1., o); stuff = STUFFS[int(stuff + .5)]; } if (uBent.x + uBent.y > .01) { p = folded(p, uBent.x, p.x, 1.); p = folded(p, uBent.y, uLong - p.x, -1.); } p = dented(p); vec4 w = uPart * vec4(p, 1.); vAt = w.xyz; vLook = mat3(uPart) * unfold(aLook); vPaint = vec4(pow(aPaint.rgb / 255., vec3(2.2)), stuff); gl_Position = uView * vec4(vAt, 1.); }`;
const BODY_F = TOP_ + LIGHT_ + STUFF_ + FOLDS_ + `
in vec3 vAt, vLook, vOwn; in vec4 vPaint; in float vBent; out vec4 oOut; uniform vec2 uBent; uniform float uLong; uniform float uInside, uClear, uHouse, uCarLight, uBus;
// How badly bent it is here, by where it was before.
float hurt() { if (uBent.x + uBent.y < .01) return vBent; float a = 1. - squash(uBent.x, vOwn.x).y, b = 1. - squash(uBent.y, uLong - vOwn.x).y; return max(uBent.x < .01 ? 0. : a * min(1., uBent.x * 2.5), uBent.y < .01 ? 0. : b * min(1., uBent.y * 2.5)) / (1. - FLAT_); }
// How near a crease it is: there the paint cracks off, and the sheet tears.
float crease() { bool a = uBent.x > .01 && vOwn.x < uLong * .5; float t = fold_at(vOwn, a ? vOwn.x : uLong - vOwn.x); return smoothstep(.13, .0, min(fract(t * 2.), 1. - fract(t * 2.))); }
void main() { float hurt_ = hurt();
  if (uInside > .5 && uBus > .5 && vOwn.z < -.98 && vOwn.x < .56 && vOwn.y > 1.17 && vOwn.y < 2.60) discard;      // the bus's corner post is as wide as a door in our model: from the driver's place only its edge is left
  if (uInside > .5 && uBus < .5 && vOwn.x > .78 && vOwn.x < 2.46 && abs(vOwn.z) < 1.085 && vOwn.y > 1.2 && vOwn.y < 2.5) discard;                    // the plain desk and chair: world.js's Cab stands there
  vec3 g = normalize(vLook), e = normalize(-vAt); if (hurt_ > .02) { vec3 f = cross(dFdx(vAt), dFdy(vAt)); float l = length(f); if (l > 1e-12) { f /= l; if (dot(f, g) < 0.) f = -f; g = normalize(mix(g, f, min(1., hurt_ * 2.))); } } if (dot(g, e) < 0.) g = -g; vec3 n = g, c = vPaint.rgb, f0 = vec3(.04); int m = int(vPaint.a + .5); float rough = .6, open = 1.; vec3 o = vOwn;
  vec2 lay = abs(g.y) > .7 ? vAt.xz + uEye.xz : vec2(dot(vAt + uEye, normalize(vec3(-g.z, 0., g.x) + 1e-5)), vAt.y + uEye.y);
  if (uHouse > .5) {
    /* 51 brick, 47 render cut in courses, 49 granite, 55 and 56 windows, 10 paint, 6 copper, 72 lamps; the rest is plain render */
    bool ochre = c.r > c.b * 2.2; float far = length(vAt), wash = drift(vec2(lay.x * 1.7, lay.y * .22)), age = mix(.82, 1.08, wash) * (.9 + .2 * drift(lay * .9));
    if (m == 51) { vec2 u = lay / 1.9; vec3 q = texture(uLook, vec3(u, 7.)).rgb; c *= mix(vec3(1.), q / vec3(.24, .17, .14), .6) * age; vec4 f = texture(uFeel, vec3(u, 7.)); n = normalize(frame_(g, vAt, u) * vec3(f.xy * 2. - 1., .9)); rough = .85; }
    else if (m == 55 || m == 56) { vec2 room = floor(lay / vec2(1.9, 4.4)); float r = fract(sin(dot(room, vec2(12.99, 78.23))) * 43758.5); vec3 back = mix(vec3(.012, .014, .015), vec3(.10, .085, .06), step(.55, r) * smoothstep(.2, .9, fract(lay.y / 4.4))); float nv = max(dot(n, e), 0.), F = .05 + .95 * pow(1. - nv, 5.); vec3 d = reflect(-e, normalize(n + .012 * vec3(drift(lay * 1.3) - .5, drift(lay * 1.1 + 7.) - .5, 0.))); vec3 mirror = d.y > .02 ? sky_seen(d, 1.) : vec3(.12); oOut = vec4(hazed(back * (sky_light(n) + .5) + (r > .84 ? vec3(.5, .34, .16) * uCarLight : vec3(0.)) + mirror * F * 1.3, vAt), 1.); return; }
    else if (m == 47 || m == 49) { if (m == 49) c = mix(c, vec3(dot(c, vec3(.3, .5, .2))) * vec3(1.05, .98, .88), .75) * .85; float tall = m == 49 ? .50 : .46, row = lay.y / tall, k = fract(row), w = max(fwidth(row), .03), groove = smoothstep(.10 + w, .02, k) + smoothstep(.93 - w, .99, k); float along = lay.x / (tall * 2.4) + .5 * mod(floor(row), 2.), s2 = fract(along), w2 = max(fwidth(along), .012); groove = max(groove, (smoothstep(.03 + w2, .0, s2) + smoothstep(.97 - w2, 1., s2)) * (m == 49 ? 1. : .55)); groove = min(groove, 1.) * smoothstep(1.4, .5, w * 2.); float own = fract(sin(dot(floor(vec2(along, row)), vec2(27.1, 61.7))) * 9543.1); c *= age * (.93 + .14 * own) * (1. - .58 * groove); if (m == 47) n = normalize(n + vec3(0., (smoothstep(.16, .06, k) - smoothstep(.86, .97, k)) * .55, 0.)); else { c *= .85 + .3 * drift(lay * 23.); rough = .5; } if (m == 47) rough = .82; }
    else if (m == 6) { float streak = drift(vec2((o.x + o.z) * 1.7, o.y * .25)) * .65 + drift(vec2((o.x - o.z) * 3.1, o.y * .5)) * .35; if (c.r < .5) c = mix(c * .72, c * 1.2 + vec3(.012, .02, .014), smoothstep(.3, .7, streak)); rough = .62; f0 = vec3(.05); }
    else if (m == 10) rough = .45;
    else if (m != 72) { vec3 q = texture(uLook, vec3(lay / 3., 9.)).rgb; c *= mix(vec3(1.), q / vec3(.40, .37, .38), ochre ? .45 : .9) * age; if (n.y < -.5) c *= .8; rough = .8; } }
  else {
    if (m == 6 || m == 73) { rough = .36; f0 = c * .75 + .08; c *= .2; } if (m == 71) { rough = .9; c = mix(c, vec3(.095, .062, .042), .55 * drift(o.xy * 3.)) * .9; }
    if (m == 80) { rough = .20; f0 = vec3(.05); float dirt = smoothstep(1.9, .9, o.y) * (.35 + .5 * drift(vec2(o.x * 2.2, o.y * 5.))) + smoothstep(3.3, 3.75, o.y) * .4; if (uInside < .5) { c = mix(c, vec3(.13, .105, .08), dirt * .55); rough = mix(.22, .7, dirt); } }
    if (m == 81) { rough = .22; f0 = vec3(.045); }
    if (hurt_ > .02) { float k = uBent.x + uBent.y > .01 ? crease() : .3, z = drift(o.xy * 5. + o.z * 3.) * .6 + drift(o.xy * 23. + o.z * 11.) * .4, bare = smoothstep(.80 - .42 * k * hurt_, .86 - .42 * k * hurt_, z) * smoothstep(.1, .7, hurt_); if (uClear < .5 && hurt_ > .7 && k > .45 && drift(vec2(o.x * .9, o.y * 1.3) + o.z) > .56) discard;
      c = mix(c * (1. - .45 * hurt_ * drift(o.yz * 1.7 + o.x)) * (1. - .35 * k * hurt_), vec3(.19, .185, .18), bare * .8); f0 = mix(f0, vec3(.3), bare); rough = mix(rough, .5, hurt_ * .7); }
    if (m == 17 || m == 16) rough = .95; bool in_ = uInside > .5 || (uBus > .5 ? o.y > .4 && o.y < 2.95 && abs(o.z) < 1.17 && o.x > .3 : o.y > 1.19 && o.y < 3.3 && abs(o.z) < 1.44);
    if (in_ && uInside < .5) open = .35; if (in_) { rough = max(rough, .5); } }
  if (m == 72) { oOut = vec4(hazed(c * (uInside > .5 ? 2.2 : 6.) * uCarLight, vAt), 1.); return; }
  if (uClear > .5) { if (hurt_ > .15 && drift(o.zy * 2.3 + o.x * 1.7) > .74 - .5 * hurt_) discard; float nv = max(dot(n, e), 0.), F = .04 + .96 * pow(1. - nv, 5.); vec3 r = reflect(-e, n); vec3 mirror = r.y > 0. ? sky_seen(r, 1.) : mix(vec3(.10), sky_seen(vec3(r.x, -r.y, r.z), 4.), .3); mirror *= 1. - .85 * under(vAt).x; float dark = shade(vAt, g), sun = pow(max(dot(r, uSun), 0.), 1500.) * 90. * dark; float a = clamp(F + (uInside > .5 ? .03 : .16), 0., .85); vec3 col = mirror * F + uSunlight * sun * F + (uInside > .5 ? vec3(.012) : vec3(.006)) * uSunlight; oOut = vec4(hazed(col / a, vAt), a); return; }
  vec3 light = seen(vAt, n, g, c, rough, f0, open); if (uHouse < .5 && uInside < .5 && open < 1.) light += c * vec3(.9, .85, .72) * uCarLight * .55; oOut = vec4(hazed(light, vAt), 1.); }`;

// ---- instanced sleepers, and people, are MADE shapes set down many times ----
const MANY_V = TOP_ + UNFOLD_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec2 aLay; layout(location=3) in vec4 aHue; layout(location=4) in vec4 aPlace; layout(location=5) in vec4 aMore;
uniform mat4 uView; uniform vec3 uEye; out vec3 vAt, vLook; out vec2 vLay; out vec3 vHue; flat out int vSort;
void main() { vec2 d = vec2(cos(aPlace.w), sin(aPlace.w)); vec3 p = aAt * aMore.x, n = unfold(aLook); vAt = aPlace.xyz - uEye + vec3(p.x * d.x - p.z * d.y, p.y, p.x * d.y + p.z * d.x); vLook = vec3(n.x * d.x - n.z * d.y, n.y, n.x * d.y + n.z * d.x); bool own = aHue.a > 24.5 && abs(aHue.a - 27.) > .5; vLay = aHue.a > 26.5 && aHue.a < 27.5 ? aAt.xz : aLay + aPlace.xz; vHue = own ? aMore.yzw * (aHue.a > 31.5 ? aHue.r / 255. : 1.) : aHue.rgb * (aHue.a < 15.5 || !own && aHue.a > 26.5 ? aMore.y : 1.); vSort = int(own && aHue.a < 31.5 ? aHue.a - 25. + 16.5 : aHue.a + .5); gl_Position = uView * vec4(vAt, 1.); }`;

// ---- wires: thin strips that are never thinner on the picture than can be drawn, but fainter instead ----
const WIRE_V = TOP_ + `
layout(location=0) in vec3 aFrom; layout(location=1) in vec3 aTo; layout(location=2) in float aThick; uniform mat4 uView; uniform vec3 uEye; uniform vec2 uDots; out float vFaint; out vec3 vAt;
void main() { vec3 a = aFrom - uEye, b = aTo - uEye; float end = float(gl_VertexID & 1), side = float(gl_VertexID >> 1) * 2. - 1.; vec3 p = mix(a, b, end), d = normalize(b - a), s = normalize(cross(d, p)); float dist = max(length(p), .2), dot_ = dist * uDots.x, w = max(aThick, dot_ * 1.1); vFaint = min(1., aThick / w * 1.3); vAt = p + s * side * w * .5; gl_Position = uView * vec4(vAt, 1.); }`;
const WIRE_F = TOP_ + LIGHT_ + `
in float vFaint; in vec3 vAt; out vec4 oOut; void main() { vec3 c = vec3(.055, .045, .038) * (uSunlight * .55 + sky_light(vec3(0, 1, 0))); oOut = vec4(hazed(c, vAt), vFaint); }`;

const SKY_V = `#version 300 es
out vec2 vP; void main() { vP = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); gl_Position = vec4(vP, 1., 1.); }`;
const SKY_F = TOP_ + LIGHT_ + `
in vec2 vP; out vec4 oOut; uniform mat4 uBack;
void main() { vec4 q = uBack * vec4(vP, 1., 1.); vec3 d = normalize(q.xyz / q.w); vec4 c = textureLod(skymap, sky_at(vec3(d.x, max(d.y, .002), d.z)), 0.); float s = dot(d, uSun); oOut = vec4(c.rgb + uSunlight * smoothstep(.99988, .99996, s) * 60. * c.a * c.a, 1.); }`;
const NONE_F = `#version 300 es
precision mediump float; void main() {}`;
