// What things look like: every shader of the train simulator. Places are metres, x east, y up, z south, and reach the shaders beside the eye, which keeps them fine.
'use strict';
const TOP_ = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DArrayShadow; precision highp usampler2DArray;
`;
const UNIT = { uDark: 0, skymap: 1, skysoft: 2, uLook: 3, uFeel: 4, uHigh: 5, uSorts: 6, uFar: 7, uCover: 8, uTrees: 9, uSeat: 10, uGlass: 11, uDash: 12 };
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
const float WIDE_[16] = float[16](1.4, 3.6, 3., 3., 3.4, 2.6, 2.4, 1.5, 1.9, 3., 2.2, 1.8, 3., 3., 2.4, 2.1);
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
  vec3 g = normalize(vLook); if (dot(g, vAt) > 0.) g = -g; vec3 n = g, c, f0 = vec3(.04); float rough = .7, open = 1.; vec3 w = vAt + uEye;
  if (vSort < 16) { float k = float(vSort); vec2 u = vLay / WIDE_[vSort]; c = texture(uLook, vec3(u, k)).rgb * pow(vHue / 128., vec3(1.6)); vec4 f = texture(uFeel, vec3(u, k)); vec3 m = vec3(f.xy * 2. - 1., 0.); m.z = sqrt(max(1. - dot(m.xy, m.xy), .05)); n = normalize(frame_(g, vAt, u) * m); rough = max(f.z, .3);
    float old = drift(w.xz * .23 + w.y * .31); c *= .78 + .44 * old; if (vSort == 4 || vSort == 9) { float run = lumps(vec2(vLay.x * 1.7, vLay.y * .12)); c *= mix(1., .62, smoothstep(.45, .95, run) * .8); }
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
  if (s == WATER && (g.y < .985 || w.y > -.7 && w.y < .3)) s = DRY;                 // the bank, where the map's water runs up its side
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
void main() { vec3 w = vAt + uEye; vec2 b = (w.xz - uBox.xy) / 128., q = fract(b) * 128.; bool in_ = all(greaterThan(w.xz, uBox.xy)) && all(lessThan(w.xz, uBox.zw)); if (in_ && min(min(q.x, q.y), min(128. - q.x, 128. - q.y)) > 1.5 && texelFetch(uSeat, ivec2(b), 0).r > .5) discard;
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
  else if (sort == 2) { grid = die(3.) < .62; l = a < .5 ? 4 : 5; tint = b < .4 ? vec3(1.2, 1.18, 1.1) : vec3(.8, .8, .82); storey = 3.7; bay = grid ? 1.5 : 3.; ww = grid ? .93 : .62; wh = grid ? .80 : .58; sill = grid ? .16 : .24; deep = grid ? .04 : .3; }
  else if (sort == 5) { l = 4; storey = 5.; bay = 6.; ww = .8; wh = .5; }
  else if (sort == 6) { l = 12; tint = vec3(1.5, 1.35, 1.15); storey = 9.; bay = 5.; ww = .24; wh = .6; }
  else { l = a < .24 ? 7 : a < .36 ? 8 : a < .47 ? 15 : a < .72 ? 9 : a < .9 ? 4 : 5; if (l == 9) tint = b < .35 ? vec3(1.3, 1.28, 1.2) : b < .55 ? vec3(.45, .47, .50) : b < .75 ? vec3(1.15, 1.05, .9) : vec3(.95, .75, .62); if (l == 4 || l == 5) tint = vec3(1.2, 1.2, 1.15); if (l == 7) tint = vec3(.95, .85, .8); storey = 3.2; bay = 2.6 + 1.8 * b; ww = .46 + .3 * die(4.); wh = .50 + .16 * die(5.); sill = .22; deep = .2; }
  vec2 u = p / WIDE_[l]; vec3 c = texture(uLook, vec3(u, float(l))).rgb * tint; vec4 f = texture(uFeel, vec3(u, float(l))); vec3 m = vec3(f.xy * 2. - 1., 0.); m.z = sqrt(max(1. - dot(m.xy, m.xy), .05)); vec3 n = normalize(frame_(g, vAt, p) * m); float rough = max(f.z, .4); vec3 f0 = vec3(.04), glow = vec3(0.);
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
const BODY_V = TOP_ + UNFOLD_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec4 aPaint; uniform mat4 uView, uPart; uniform vec3 uMid; uniform float uStep; out vec3 vAt, vLook, vOwn; out vec4 vPaint;
void main() { vec3 p = aAt * uStep + uMid; vOwn = p; vec4 w = uPart * vec4(p, 1.); vAt = w.xyz; vLook = mat3(uPart) * unfold(aLook); vPaint = vec4(pow(aPaint.rgb / 255., vec3(2.2)), aPaint.a); gl_Position = uView * vec4(vAt, 1.); }`;
const BODY_F = TOP_ + LIGHT_ + STUFF_ + `
in vec3 vAt, vLook, vOwn; in vec4 vPaint; out vec4 oOut; uniform float uInside, uClear, uHouse, uCarLight;
void main() {
  if (uInside > .5 && vOwn.x > .78 && vOwn.x < 2.46 && abs(vOwn.z) < 1.085 && vOwn.y > 1.2 && vOwn.y < 2.5) discard;                    // the plain desk and chair: world.js's Cab stands there
  vec3 g = normalize(vLook), e = normalize(-vAt); if (dot(g, e) < 0.) g = -g; vec3 n = g, c = vPaint.rgb, f0 = vec3(.04); int m = int(vPaint.a + .5); float rough = .6, open = 1.; vec3 o = vOwn;
  vec2 lay = abs(g.y) > .7 ? vAt.xz + uEye.xz : vec2(dot(vAt + uEye, normalize(vec3(-g.z, 0., g.x) + 1e-5)), vAt.y + uEye.y);
  if (uHouse > .5) {
    int l = m == 10 || c.r > c.g * 1.9 && m != 6 ? 7 : -1; if (l == 7) { vec2 u = lay / 1.9; vec3 q = texture(uLook, vec3(u, 7.)).rgb; c = q * vec3(.62, .52, .50); vec4 f = texture(uFeel, vec3(u, 7.)); n = normalize(frame_(g, vAt, u) * vec3(f.xy * 2. - 1., .8)); rough = .85; }
    else if (m != 6 && m != 8 && m != 72) { vec3 q = texture(uLook, vec3(lay / 3., 9.)).rgb; c *= q / vec3(.40, .37, .38) * (.75 + .4 * drift(lay * vec2(.8, .25))); rough = .8; }
    if (m == 8) { c = vec3(.02, .025, .027); rough = .07; f0 = vec3(.06); } if (m == 6) rough = .5; }
  else {
    if (m == 6 || m == 73) { rough = .36; f0 = c * .75 + .08; c *= .2; } if (m == 71) { rough = .9; c = mix(c, vec3(.095, .062, .042), .55 * drift(o.xy * 3.)) * .9; }
    if (m == 80) { rough = .20; f0 = vec3(.05); float dirt = smoothstep(1.9, .9, o.y) * (.35 + .5 * drift(vec2(o.x * 2.2, o.y * 5.))) + smoothstep(3.3, 3.75, o.y) * .4; if (uInside < .5) { c = mix(c, vec3(.13, .105, .08), dirt * .55); rough = mix(.22, .7, dirt); } }
    if (m == 17 || m == 16) rough = .95; bool in_ = uInside > .5 || (o.y > 1.19 && o.y < 3.3 && abs(o.z) < 1.44);
    if (in_ && uInside < .5) open = .35; if (in_) { rough = max(rough, .5); } }
  if (m == 72) { oOut = vec4(hazed(c * (uInside > .5 ? 2.2 : 6.) * uCarLight, vAt), 1.); return; }
  if (uClear > .5) { float nv = max(dot(n, e), 0.), F = .04 + .96 * pow(1. - nv, 5.); vec3 r = reflect(-e, n); vec3 mirror = r.y > 0. ? sky_seen(r, 1.) : mix(vec3(.10), sky_seen(vec3(r.x, -r.y, r.z), 4.), .3); mirror *= 1. - .85 * under(vAt).x; float dark = shade(vAt, g), sun = pow(max(dot(r, uSun), 0.), 1500.) * 90. * dark; float a = clamp(F + (uInside > .5 ? .03 : .16), 0., .85); vec3 col = mirror * F + uSunlight * sun * F + (uInside > .5 ? vec3(.012) : vec3(.006)) * uSunlight; oOut = vec4(hazed(col / a, vAt), a); return; }
  vec3 light = seen(vAt, n, g, c, rough, f0, open); if (uHouse < .5 && uInside < .5 && open < 1.) light += c * vec3(.9, .85, .72) * uCarLight * .55; oOut = vec4(hazed(light, vAt), 1.); }`;

// ---- instanced sleepers, and people, are MADE shapes set down many times ----
const MANY_V = TOP_ + UNFOLD_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec2 aLay; layout(location=3) in vec4 aHue; layout(location=4) in vec4 aPlace; layout(location=5) in vec4 aMore;
uniform mat4 uView; uniform vec3 uEye; out vec3 vAt, vLook; out vec2 vLay; out vec3 vHue; flat out int vSort;
void main() { vec2 d = vec2(cos(aPlace.w), sin(aPlace.w)); vec3 p = aAt * aMore.x, n = unfold(aLook); vAt = aPlace.xyz - uEye + vec3(p.x * d.x - p.z * d.y, p.y, p.x * d.y + p.z * d.x); vLook = vec3(n.x * d.x - n.z * d.y, n.y, n.x * d.y + n.z * d.x); vLay = aLay + aPlace.xz; vHue = aHue.a > 24.5 ? aMore.yzw : aHue.rgb * (aHue.a < 15.5 ? aMore.y : 1.); vSort = int(aHue.a > 24.5 ? aHue.a - 25. + 16.5 : aHue.a + .5); gl_Position = uView * vec4(vAt, 1.); }`;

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
