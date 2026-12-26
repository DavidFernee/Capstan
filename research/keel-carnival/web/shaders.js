// What the park looks like: every shader. Places are metres, y up, the front of the park to -z, and reach the shaders beside the eye, which keeps them fine.
'use strict';
const TOP_ = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DArrayShadow; precision highp sampler3D;
`;
const UNIT = { uDark: 0, skymap: 1, skysoft: 2, uGround: 3, uLamps: 4, uPlan: 5, uBones: 6, uFaces: 7, uLocks: 8, uFloss: 9, uArt: 10 };
const LIGHT_ = `
uniform vec3 uSun, uSunlight, uEye; uniform sampler2DArrayShadow uDark; uniform mat4 uShade[2]; uniform vec2 uTexel; uniform sampler3D uLamps; uniform float uLit, uTime, uHaze;
` + Light.SKY.replace(/\b(sky_seen|sky_light)\b/g, '$1_day') + `
// At night the same sky, some hundred times dimmer and bluer, over the glow of a city.
uniform vec3 uDim; vec3 glow_(float y) { return uDim.x < .5 ? vec3(.034, .024, .017) * exp(-max(y, 0.) * 5.) : vec3(0.); }
vec3 sky_seen(vec3 d, float soft) { return sky_seen_day(d, soft) * uDim + glow_(d.y); } vec3 sky_light(vec3 n) { return sky_light_day(n) * uDim + glow_(.25) * .8; }
float chance(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float lumps(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(chance(i), chance(i + vec2(1, 0)), f.x), mix(chance(i + vec2(0, 1)), chance(i + 1.), f.x), f.y); }
float drift(vec2 p) { return lumps(p) * .5 + lumps(p * 2.13 + 7.7) * .3 + lumps(p * 4.7 + 3.1) * .2; }
// How much of the sun reaches a place: one map of the whole park as it stands, one round the eye of whatever moves.
float shade(vec3 p, vec3 n) { float all = 1.; for (int k = 0; k < 2; k++) { vec4 q = uShade[k] * vec4(p + n * uTexel[k] * 1.7 + uSun * uTexel[k] * .9, 1.); vec3 u = q.xyz * .5 + .5; if (abs(q.x) > .985 || abs(q.y) > .985 || u.z >= 1. || u.z <= 0.) continue; vec2 t = 1. / vec2(textureSize(uDark, 0).xy); float s = 0., spin = chance(gl_FragCoord.xy) * 6.28; mat2 r = mat2(cos(spin), sin(spin), -sin(spin), cos(spin)); for (int i = 0; i < 5; i++) { float a = float(i) * 2.4, d = sqrt(float(i) + .4) * .66; s += texture(uDark, vec4(u.xy + r * vec2(cos(a), sin(a)) * d * t, float(k), u.z)); } all = min(all, s / 5.); } return all; }
// The lamps of the park, summed beforehand into a box of dots 2 m apart: how bright each place is and, by where it grows brighter, from which way the light comes.
const vec3 BOX_LO = vec3(-72., -1., -24.), BOX_SIZE = vec3(144., 24., 208.);
vec3 lamps_at(vec3 w) { vec3 u = (w - BOX_LO) / BOX_SIZE; if (any(lessThan(u, vec3(0.))) || any(greaterThan(u, vec3(1.)))) return vec3(0.); return textureLod(uLamps, u, 0.).rgb; }
vec3 lamplight(vec3 at, vec3 n, out vec3 from) { from = vec3(0, 1, 0); if (uLit <= 0.) return vec3(0.); vec3 w = at + uEye, k = vec3(.3, .5, .2); vec3 c = lamps_at(w + n * 1.1); float m = dot(c, k); vec3 d = vec3(dot(lamps_at(w + vec3(1.6, 0, 0)), k) - dot(lamps_at(w - vec3(1.6, 0, 0)), k), dot(lamps_at(w + vec3(0, 1.6, 0)), k) - dot(lamps_at(w - vec3(0, 1.6, 0)), k), dot(lamps_at(w + vec3(0, 0, 1.6)), k) - dot(lamps_at(w - vec3(0, 0, 1.6)), k)); from = normalize(d + vec3(0., m * .12 + 1e-5, 0.)); float sharp = clamp(length(d) / max(m, 1e-4) * .9, 0., 1.); return c * uLit * mix(.62, .22 + .95 * max(dot(n, from), 0.), sharp); }
float bump_(float c, float a) { float d = c * c * (a * a - 1.) + 1.; return a * a / (3.1416 * d * d); }
vec3 hazed(vec3 c, vec3 at) { float d = length(at); vec3 e = at / d; float k = 1. - exp(-d / uHaze - d * d / (uHaze * uHaze * 4.)); return mix(c, sky_seen(normalize(vec3(e.x, max(e.y, .03), e.z)), 4.) * .92 + lamps_at(uEye + e * min(d, 30.)) * uLit * .25, k); }
// Inside the ghost train's house no sky is seen, only its own lamps: eight at a time, each shut in by the walls about it (uZone: x0 z0 x1 z1), some of them black lights, which only shining paint answers.
uniform vec4 uSpot[8], uSpotHue[8], uZone[8]; float black_;
float housed(vec3 w) { vec3 d = abs(w - vec3(17.5, 1.2, 104.35)) - vec3(9.97, 2.22, 10.22); return smoothstep(.0, -.12, max(d.x, max(d.y, d.z))); }
float porch(vec3 w) { vec3 d = abs(w - vec3(17.5, 1.9, 91.5)) - vec3(10., 2.1, 2.6); return 1. - .62 * smoothstep(.6, -1.2, max(d.x, max(d.y, d.z))); }
vec3 house_lamps(vec3 w, vec3 n, vec3 e, float shine, vec3 f0, out vec3 glint) {
  vec3 sum = vec3(.0035, .003, .006); glint = vec3(0.); black_ = 0.; for (int i = 0; i < 8; i++) { vec4 h = uSpotHue[i], z = uZone[i]; if (h.r + h.g + h.b + h.a <= 0.) continue; vec2 in_ = min(w.xz - z.xy, z.zw - w.xz); float k = smoothstep(-.12, .12, min(in_.x, in_.y)); if (k <= 0.) continue;
    vec3 l = uSpot[i].xyz - w; float d2 = dot(l, l); l /= sqrt(d2); float far = max(1. - d2 / (uSpot[i].w * uSpot[i].w), 0.); k *= far * far / (d2 + .12); float wrap = max(dot(n, l) * .8 + .2, 0.); sum += h.rgb * k * wrap; black_ += h.a * k * (.35 + .65 * wrap); glint += h.rgb * k * max(dot(n, l), 0.) * min(bump_(max(dot(n, normalize(l + e)), 0.), max(shine, .02)), 12.) * .25 * f0; }
  black_ *= 3.8; glint *= 3.; return sum * 4.4 * (.72 + .28 * smoothstep(0., .5, w.y)); }
vec3 seen(vec3 at, vec3 n, vec3 g, vec3 c, float rough, vec3 f0, float open) {
  vec3 here = at + uEye; float room = housed(here); open *= (1. - room) * porch(here);
  vec3 e = normalize(-at); if (dot(n, e) < .02) n = normalize(n + e * (.02 - dot(n, e))); float nl = max(dot(n, uSun), 0.), nv = max(dot(n, e), .02), dark = nl > 0. ? shade(at, g) * smoothstep(-.02, .10, dot(g, uSun)) : 0.;
  vec3 h = normalize(uSun + e), F = f0 + (1. - f0) * pow(1. - max(dot(h, e), 0.), 5.); float a = max(rough * rough, .004), k = (rough + 1.) * (rough + 1.) / 8., vis = 1. / (4. * (nv * (1. - k) + k) * (max(nl, .001) * (1. - k) + k));
  vec3 glint = F * min(bump_(max(dot(n, h), 0.), a) * vis * nl, 24.), r = reflect(-e, n), Fe = f0 + (max(vec3(1. - rough), f0) - f0) * pow(1. - nv, 5.), from, lamp = lamplight(at, n, from);
  vec3 low = vec3(.16, .15, .14) * (uSunlight * uSun.y * .7 + sky_light(vec3(0, 1, 0))) + lamp * .12, mirror = mix(low, sky_seen(vec3(r.x, abs(r.y), r.z), rough * 6.), smoothstep(-.05 - rough * .3, .05 + rough * .3, r.y)) * open; vec3 far = lamps_at(at + uEye + r * 4.) * uLit;
  vec3 sky = sky_light(n); sky = mix(sky, vec3(dot(sky, vec3(.3, .5, .2))) * vec3(1.04, 1., .95), .35); vec3 lh = normalize(from + e); vec3 lg = lamp * f0 * min(bump_(max(dot(n, lh), 0.), max(a, .03)) * .5, 6.);
  black_ = 0.; if (room > 0.) { vec3 g2, in_ = house_lamps(here, n, e, a, f0, g2); lamp = mix(lamp, in_ + black_ * vec3(.05, .012, .16), room); lg = mix(lg, g2, room); far *= 1. - room; dark *= 1. - room; black_ *= room; }
  return c * (uSunlight * nl * dark + sky * open + lamp) + (mirror + far * .7) * Fe * (1. - rough * .35) + uSunlight * glint * dark + lg; }
`;
const UNFOLD_ = `vec3 unfold(vec2 e) { vec3 n = vec3(e.x, 1. - abs(e.x) - abs(e.y), e.y); if (n.y < 0.) n.xz = (1. - abs(n.zx)) * vec2(n.x < 0. ? -1. : 1., n.z < 0. ? -1. : 1.); return normalize(n); }
`;
// ---- everything solid. Each one of a kind has three rows that set it down, and a colour ----
const BODY_V = TOP_ + UNFOLD_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec2 aLook; layout(location=2) in vec4 aPaint; layout(location=3) in vec4 aR0; layout(location=4) in vec4 aR1; layout(location=5) in vec4 aR2; layout(location=6) in vec4 aTint;
uniform mat4 uView; uniform vec3 uMid, uEye; uniform float uStep, uTime; out vec3 vAt, vLook, vOwn; flat out vec3 vTint; out vec3 vHue; flat out int vStuff; flat out float vLuck;
void main() { vec3 p = aAt * uStep + uMid, n = unfold(aLook); vOwn = p;
  // Rags stream behind whatever flies in them, more the lower they hang.
  if (int(aPaint.a * 255. + .5) == 247) { float k = clamp(1.35 - p.y, 0., 1.4), t = uTime * 5.; p.x += k * k * (.34 + .10 * sin(t - p.y * 7. + p.z * 5.)); p.z += k * .11 * sin(t * .8 - p.y * 6. + p.x * 3.); p.y += k * k * .16 + k * .04 * sin(t * 1.3 + p.z * 9.); n = normalize(n + vec3(0., .3, .5) * k * cos(t * .8 - p.y * 6. + p.x * 3.) * .5); }
  vec4 q = vec4(p, 1.); vAt = vec3(dot(aR0, q), dot(aR1, q), dot(aR2, q)) - uEye; vLook = vec3(dot(aR0.xyz, n), dot(aR1.xyz, n), dot(aR2.xyz, n)); vHue = aPaint.rgb; vStuff = int(aPaint.a * 255. + .5); vTint = aTint.rgb; vLuck = aTint.a; gl_Position = uView * vec4(vAt, 1.); }`;
const BODY_F = TOP_ + LIGHT_ + `
in vec3 vAt, vLook, vOwn; flat in vec3 vTint; in vec3 vHue; flat in int vStuff; flat in float vLuck; out vec4 oOut; uniform sampler2DArray uArt;
const vec2 ART_[8] = vec2[8](vec2(2.4), vec2(1.1), vec2(6.6, 3.3), vec2(1.6), vec2(6.6, 3.3), vec2(3.3), vec2(2.), vec2(5.2, 2.95));
void main() {
  vec3 g = normalize(vLook), e = normalize(-vAt); if (dot(g, e) < 0.) g = -g; vec3 n = g, h = vHue, f0 = vec3(.045), a = abs(g); float rough = .42, open = 1., d = length(vAt); int s = vStuff; if (s == 242) { h *= vTint; s = 10; } vec3 c = pow(h, vec3(2.2)); vec3 w = vAt + uEye; vec2 u = a.y > .7 ? vOwn.xz : a.x > a.z ? vOwn.zy : vOwn.xy;
  bool globe = s == 10 && all(lessThan(abs(vHue * 255. - vec3(255., 246., 216.)), vec3(1.5)));
  if (s == 241 || globe) { float on = uLit > 0. || housed(w) > .5 ? 1. : 0.; vec3 k = globe ? vec3(1., .76, .44) : c; float blink = .82 + .18 * sin(uTime * 5. + floor(vOwn.x * 1.7 + vOwn.y * 2.3 + vOwn.z * 1.3) * 2.1); vec3 glass = seen(vAt, n, g, c * .85, .12, vec3(.05), 1.); oOut = vec4(hazed(glass * (1. - on * .6) + k * on * 5.5 * blink, vAt), 1.); return; }
  if (s == 240) {
    // A painted picture (web/art.py): which one, and where its corner lies, are written where a colour goes. Read from the side it is seen from.
    int k = int(vHue.r * 255. + .5); vec2 at = vec2(a.x > a.z ? vOwn.z : vOwn.x, vOwn.y) - vec2(floor(vHue.g * 255. + .5) - 128., floor(vHue.b * 255. + .5)) / 10., t = at / ART_[k]; if ((a.x > a.z ? g.x : -g.z) > 0.) t.x = 1. - t.x; t.y = 1. - t.y; c = texture(uArt, vec3(t, float(k))).rgb; rough = k == 3 || k == 6 ? .35 : .7; float lum = dot(c, vec3(.3, .5, .2));
    vec3 o = seen(vAt, n, g, c, rough, f0, 1.); if (k > 0) o += c * black_ * (k == 1 ? .5 : 1.6) * smoothstep(.0, .12, lum + .02); oOut = vec4(hazed(o, vAt), 1.); return; }
  if (s == 247) { float z = drift(vOwn.zy * vec2(5., 2.)), hang = clamp(1.2 - vOwn.y, 0., 1.4); if (z + chance(floor(vOwn.zy * 90.)) * .05 < hang * .48 - .12) discard; rough = .9; vec3 o = seen(vAt, n, g, c, rough, f0, 1.) + c * black_ * 1.1 * (.55 + .45 * pow(1. - abs(dot(g, e)), 2.)); oOut = vec4(hazed(o, vAt), 1.); return; }
  if (s == 248) { rough = .5; c *= .85 + .25 * drift(u * 9.); vec3 o = seen(vAt, n, g, c, rough, f0, 1.); o += c * black_ * 1.5 * (.35 + .65 * pow(max(dot(n, e), 0.), 1.4)) * (.7 + .3 * n.y); oOut = vec4(hazed(o, vAt), 1.); return; }
  if (s == 10) { float z = drift(u * 2.1 + vOwn.xz * .6), fine = drift(u * 23.); rough = .30 + .22 * z; c *= .86 + .2 * z; c = mix(c, c * .72 + .02, smoothstep(.66, .86, drift(u * vec2(1.7, .5) + 9.)) * .6); c *= mix(1., .96 + .08 * fine, exp(-d * .2)); }
  else if (s == 6 || s == 23) { float z = drift(u * 7. + vOwn.y); rough = .30 + .22 * z; f0 = c * (.8 + .3 * z); c *= .22; if (vHue.r > .8 && vHue.b < .45) { f0 = vec3(.92, .68, .30); rough = .16 + .12 * z; } }
  else if (s == 59 || s == 54 || s == 2) { vec2 q = a.y > .7 ? vOwn.xz : vec2(vOwn.x + vOwn.z, vOwn.y); float board = .14, k = floor((s == 54 && a.y < .7 ? q.x : q.y) / board), f = fract((s == 54 && a.y < .7 ? q.x : q.y) / board), along = s == 54 && a.y < .7 ? q.y : q.x; float grain = lumps(vec2(along * 1.3 + k * 17., f * 9.)) * .6 + lumps(vec2(along * 6., f * 40. + k * 9.)) * .4, far = smoothstep(.02, .10, fwidth(q.y) + fwidth(q.x)); c *= (.72 + .5 * grain) * (.88 + .24 * chance(vec2(k, 3.))); c *= mix(smoothstep(0., .07, f) * smoothstep(1., .93, f) * .55 + .45, .93, far); rough = .62; }
  else if (s == 1) { float z = drift(u * 5.); c *= .88 + .18 * z; rough = .85; n = normalize(n + (vec3(drift(u * 1.7), drift(u * 1.7 + 5.), drift(u * 1.7 + 9.)) - .5) * .22); float back = max(-dot(vLook, uSun), 0.) * .0; vec3 o = seen(vAt, n, g, c, rough, f0, 1.); vec3 through = c * sqrt(c) * (uSunlight * max(dot(-g, uSun), 0.) * .45 * shade(vAt, -g) + lamps_at(w + g * -1.4) * uLit * .35 + back); oOut = vec4(hazed(o + through, vAt), 1.); return; }
  else if (s == 52) { float k = sin((a.y > .7 ? vOwn.x : vOwn.x + vOwn.z) * 82.), far = smoothstep(.01, .05, fwidth(vOwn.x) + fwidth(vOwn.z)); n = normalize(n + (a.x > a.z ? vec3(0, 0, 1) : vec3(1, 0, 0)) * k * .5 * (1. - far)); c *= .75 + .4 * drift(u * vec2(1.3, .3)); f0 = vec3(.2); rough = .5; }
  else if (s == 56 || s == 55 || s == 8) { c = vec3(.02, .025, .03); f0 = vec3(.08); rough = .04; }
  else if (s == 90) { c = vec3(.01); f0 = vec3(.86, .88, .90); rough = .03; vec3 r = reflect(-e, n); vec3 room = lamps_at(w + r * 5.) * uLit * 1.1 + c; oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, 1.) + room, vAt), 1.); return; }
  else if (s == 67 || s == 71 || s == 53) { float z = drift(u * 1.1), z2 = drift(u * 17.); c *= .74 + .34 * z + .14 * z2; rough = .84; }
  else if (s == 246) { vec3 id = floor(vOwn / vec3(3.3, 3.1, 3.3)); float on = uLit > 0. ? step(.52, chance(id.xz + id.y * 7.3)) : 0.; c = vec3(.02, .025, .03); f0 = vec3(.08); rough = .08; vec3 o = seen(vAt, n, g, c, rough, f0, 1.) + mix(vec3(1., .62, .30), vec3(1., .80, .58), chance(id.xz + 3.)) * on * (.22 + .3 * chance(id.zx)); oOut = vec4(hazed(o, vAt), 1.); return; }
  else if (s == 244) { c *= .9 + .3 * drift(u * 14.); rough = .55; }
  else if (s == 245) { float nl = abs(dot(g, uSun)), sh = shade(vAt, g); vec3 o = c * (uSunlight * nl * sh * .9 + sky_light(vec3(0, 1, 0)) * .8) + c * vec3(1.2, 1.4, .5) * uSunlight * pow(max(dot(-e, uSun), 0.), 3.) * sh * .5; vec3 from; o += c * lamplight(vAt, g, from); oOut = vec4(hazed(o, vAt), 1.); return; }
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, open), vAt), 1.); }`;
const NONE_F = TOP_ + `void main() {}`;
// ---- fairy floss: keel-eating's cloud (research/keel-eating/lib/spun.cap), drawn in wherever a bite has been. What lies on it, combed as its threads run, comes from people/pack_floss.py. A few thin shells over it carry the threads that stand out ----
const FLOSS_V = TOP_ + `
layout(location=0) in vec4 aAt; layout(location=1) in vec4 aLook; layout(location=3) in vec4 aR0; layout(location=4) in vec4 aR1; layout(location=5) in vec4 aR2; layout(location=6) in vec4 aTint;
uniform mat4 uView; uniform vec3 uMid, uEye; uniform float uShell; out vec3 vAt, vLook, vWay, vFrom; flat out vec3 vTint; out float vDeep; flat out float vWide;
float chance3(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float puff(vec3 p) { vec3 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); float a = 0.; for (int k = 0; k < 8; k++) { vec3 o = vec3(k & 1, k >> 1 & 1, k >> 2); a += chance3(i + o) * mix(1. - f.x, f.x, o.x) * mix(1. - f.y, f.y, o.y) * mix(1. - f.z, f.z, o.z); } return a; }
// Sixteen bites from the top down, on the side towards the mouth first and then as the stick is turned.
vec3 bite(int k) { float a = float(k) * 2.399 * (k < 3 ? .22 : 1.), y = .95 - float(k) * .118; return normalize(vec3(cos(a) * (1. - .3 * abs(y)), y, sin(a) * (1. - .3 * abs(y)))); }
// How much is left out that way, and deep: how far in a bite has gone there.
float left_(vec3 d, out float deep) { float l = 1., eaten = aTint.r * 16.; deep = 0.; for (int k = 0; k < 16; k++) { float on = clamp(eaten - float(k), 0., 1.); if (on <= 0.) break; float m = smoothstep(.50, .86, dot(d, bite(k)) + .10 * puff(d * 7. + float(k))) * on; l *= 1. - .34 * m; deep = max(deep, m); } l *= mix(1., .62, aTint.r * aTint.r); return mix(l, min(l, .12), smoothstep(.93, 1., aTint.r)); }
void main() { vec3 p = aAt.xyz / 16000. - uMid, d = normalize(p + vec3(0., 1e-5, 0.)), n = normalize(aLook.xyz + vec3(0., 1e-4, 0.)); float deep, no, l = left_(d, deep); if (aTint.r > .001) { vec3 t = normalize(cross(d, abs(d.y) < .9 ? vec3(0., 1., 0.) : vec3(1., 0., 0.))), b = cross(d, t); const float E = .05; vec3 g = t * (left_(normalize(d + t * E), no) - left_(normalize(d - t * E), no)) + b * (left_(normalize(d + b * E), no) - left_(normalize(d - b * E), no)); n = normalize(n - g / (2. * E * max(l, .1)) * max(dot(n, d), .2)); }
  vec3 q = p * l + n * uShell * min(.0036, length(p) * l * .1); vec4 h = vec4(q + uMid, 1.); vAt = vec3(dot(aR0, h), dot(aR1, h), dot(aR2, h)) - uEye; vLook = vec3(dot(aR0.xyz, n), dot(aR1.xyz, n), dot(aR2.xyz, n)); vFrom = vec3(dot(aR0.xyz, q), dot(aR1.xyz, q), dot(aR2.xyz, q)); vWay = d; vDeep = deep; vWide = length(aR0.xyz) * mix(.072, .045, aTint.r);
  vTint = aTint.g < .62 ? vec3(1., .792, .847) : aTint.g < .84 ? vec3(.80, .90, .985) : vec3(.905, .835, .97); gl_Position = uView * vec4(vAt, 1.); }`;
const FLOSS_F = TOP_ + LIGHT_ + `
in vec3 vAt, vLook, vWay, vFrom; flat in vec3 vTint; in float vDeep; flat in float vWide; out vec4 oOut; uniform float uShell; uniform sampler2D uFloss;
void main() { vec3 g = normalize(vLook), e = normalize(-vAt), way = normalize(vWay); float lod = clamp(log2(max(length(dFdx(way)), length(dFdy(way))) * 163.), 0., 7.); vec4 f = textureLod(uFloss, vec2(atan(way.z, -way.x) / 6.28318 + .5, acos(clamp(way.y, -1., 1.)) / 3.14159), lod);
  float keep = uShell <= 0. ? 1. : smoothstep(-.16, .20, f.g - .28 - .42 * uShell); if (keep < .05) discard; if (dot(g, e) < 0.) g = normalize(g - e * dot(g, e) * 1.05);
  // Sunlight goes some 44 mm in and comes out again all round: what counts is how much floss it has come through, not which way the outside looks.
  float b = dot(vFrom, uSun), c2 = dot(vFrom, vFrom) - vWide * vWide, chord = max(-b + sqrt(max(b * b - c2, 0.)), 0.) * 1000., through = 44. / (44. + chord); through *= through; float nl = dot(g, uSun), sh = shade(vAt, g), open = mix(.45, 1., f.b) * mix(1., .8, vDeep);
  vec3 c = pow(vTint, vec3(2.2)); float thread = mix(.62, 1.06, clamp((f.r - .5) * 1.25 + .5, 0., 1.)); c = pow(c, vec3(.72 + .42 * (1. - through) + .35 * vDeep)) * thread; vec3 from, lamp = lamplight(vAt, g, from), sky = mix(sky_light(g), sky_light(vec3(0., 1., 0.)), .5); sky = mix(sky, vec3(dot(sky, vec3(.3333))), .7) * vec3(1.05, .99, .98);
  vec3 o = c * (uSunlight * through * (.80 + .20 * nl) * mix(.22, 1., sh) * 1.25 * open + sky * 1.3 * open + lamp * 1.3); o += c * uSunlight * pow(1. - max(dot(g, e), 0.), 3.) * pow(max(dot(-e, uSun), 0.), 2.) * sh * .5;
  oOut = vec4(hazed(o, vAt), keep); }`;
// ---- people: Keel's, bent by fifteen bones; set down by three rows, as everything is ----
const PEOPLE_V = TOP_ + `
layout(location=0) in vec4 aPlace; layout(location=1) in vec4 aLook; layout(location=2) in uvec4 aBone; layout(location=3) in vec4 aRgb;
layout(location=4) in vec4 aR0; layout(location=5) in vec4 aR1; layout(location=6) in vec4 aR2; layout(location=7) in vec4 aPose; layout(location=8) in vec4 aTint; layout(location=9) in vec4 aMore; layout(location=10) in vec4 aShare; layout(location=11) in uint aStuff;
uniform mat4 uView; uniform vec3 uEye; uniform float uLevel; uniform sampler2D uBones; out vec3 vAt, vLook, vRest; out vec3 vHue; flat out int vStuff; flat out float vLuck; out float vDeep;
// Where the 64 bones of keel-athletes' lib/borne take a place, between two ways of holding oneself.
mat3x4 bone(uint b, int row) { return mat3x4(texelFetch(uBones, ivec2(int(b) * 3, row), 0), texelFetch(uBones, ivec2(int(b) * 3 + 1, row), 0), texelFetch(uBones, ivec2(int(b) * 3 + 2, row), 0)); }
mat3x4 bones(uint b, int one, int two, float k) { return k < .004 ? bone(b, one) : bone(b, one) * (1. - k) + bone(b, two) * k; }
void main() { vec3 p = aPlace.xyz / 16000.; int a = int(aPose.x + .5), b = int(aPose.y + .5); mat3x4 m = bones(aBone.x, a, b, aPose.z) * aShare.x; if (aShare.y > 0.) m += bones(aBone.y, a, b, aPose.z) * aShare.y; if (aShare.z > 0.) m += bones(aBone.z, a, b, aPose.z) * aShare.z; if (aShare.w > 0.) m += bones(aBone.w, a, b, aPose.z) * aShare.w;
  vec4 q = vec4(vec4(p, 1.) * m * aPose.w, 1.); vec3 n = aLook.xyz * mat3(m);
  // aMore's last is 2, and how far the head is turned to its left, radians: the neck's joints take it up one after another.
  float look = aMore.w - 2.; vec4 far = clamp((vec4(aBone) - 2.) / 7., 0., 1.) * step(vec4(aBone), vec4(9.)); float turned = dot(far, aShare);
  if (turned > 0. && abs(look) > .001) { vec3 o = vec4(.012, uLevel - .11, 0., 1.) * bones(6u, a, b, aPose.z) * aPose.w; float c = cos(look * turned), s = sin(look * turned); q.xyz -= o; q.xz = vec2(q.x * c - q.z * s, q.x * s + q.z * c); q.xyz += o; n.xz = vec2(n.x * c - n.z * s, n.x * s + n.z * c); }
  vAt = vec3(dot(aR0, q), dot(aR1, q), dot(aR2, q)) - uEye; vLook = vec3(dot(aR0.xyz, n), dot(aR1.xyz, n), dot(aR2.xyz, n)); vRest = vec3(p.x, p.y, p.z); vStuff = int(aStuff); vLuck = aTint.w; vDeep = aRgb.a * 2.; vec3 h = aRgb.rgb; if (vStuff == 27) h = aTint.rgb; if (vStuff == 34) h = aMore.rgb;
  // Two in the same clothes have not washed them as often.
  if (vStuff == 28) { float t = (fract(vLuck * 7.3) - .5) * .9, cs = cos(t), sn = sin(t); vec3 k = vec3(.57735); h = h * cs + cross(k, h) * sn + k * dot(k, h) * (1. - cs); h = clamp(h * (.82 + .3 * fract(vLuck * 3.7)), 0., 1.); }
  vHue = h; gl_Position = uView * vec4(vAt, 1.); }`;
const PEOPLE_F = TOP_ + LIGHT_ + `
in vec3 vAt, vLook, vRest; in vec3 vHue; flat in int vStuff; flat in float vLuck; in float vDeep; out vec4 oOut; uniform sampler2D uFaces; uniform float uWho, uLevel; uniform vec3 uHair, uCrown; uniform sampler2D uLocks;
float cloth(vec3 p) { return drift(p.xy * 9. + p.z * 5. + vLuck * 40.); }
void main() {
  vec3 g = normalize(vLook), e = normalize(-vAt), c = pow(vHue, vec3(2.2)), f0 = vec3(.04), n = g; float rough = .8, open = 1., d = length(vAt), edge = smoothstep(-.15, .3, dot(g, e)); if (dot(g, e) < 0.) { g = normalize(g - e * dot(g, e) * 1.05); n = g; }
  open *= mix(.55, 1., smoothstep(-.9, .5, g.y)) * mix(.72, 1., smoothstep(.0, .9, vRest.y)); float hollow = clamp(vDeep, 0., 1.6); if (vStuff < 34) open *= clamp(hollow, .55, 1.); c *= mix(.86, 1.04, smoothstep(.35, 1.15, hollow));
  if (vStuff == 29) {
    // The picture of this one's face (people/pack.py): brows, lips and stubble finer than the corners carry.
    vec2 at = vec2(vRest.z / .17 + .5, (uLevel + .104 - vRest.y) / .22); vec4 f = textureLod(uFaces, (vec2(mod(uWho, 8.), floor(uWho / 8.)) + clamp(at, .012, .988)) / vec2(8., 2.), clamp(log2(max(length(dFdx(at)), length(dFdy(at))) * 384.), 0., 4.));
    if (vRest.x < .0 && at.x > 0. && at.x < 1. && at.y > 0. && at.y < 1.) c = mix(c, pow(f.rgb, vec3(2.2)), f.a * smoothstep(.0, -.03, vRest.x));
    float nl = dot(n, uSun), s = shade(vAt, g); vec3 soft = clamp((vec3(nl) + vec3(.34, .16, .10)) / (1. + vec3(.34, .16, .10)), 0., 1.); float mott = drift(vRest.xy * 60. + vRest.z * 40.); c *= .92 + .16 * mott;
    // Measured skin, which in the open is also lit from the paving and by what has come through it: a third more than the sky alone gives. Where a corner looks away, at a crack, nothing shines.
    c = min(c * 1.35, .8); vec3 o = seen(vAt, n, g, c, mix(1., .54 + .1 * mott, edge), vec3(.028) * edge, open * mix(.35, 1., edge)); o += c * uSunlight * max(soft - max(nl, 0.), 0.) * s; oOut = vec4(hazed(o, vAt), 1.); return; }
  if (vStuff == 27 || vStuff == 28 || vStuff == 34) { float far = 1. - smoothstep(1.5, 6., d); vec2 w = vec2(vRest.z + vRest.x * .8, vRest.y) * 1700.; c *= 1. + far * .10 * (sin(w.x) * sin(w.y)); vec3 wool = c * pow(1. - max(dot(n, e), 0.), 3.) * .35; c += wool; rough = .9; }
  else if (vStuff == 30 || vStuff == 35) {
    // Hair: a picture of this one's own hairs from all round the head (people/pack_people.py, comb), how light each is and how much they hide; and over it some that stand by themselves.
    float z = .5 + .5 * lumps(vRest.zy * 900.), hid = 1.; if (vStuff == 35) { vec3 way = normalize(vRest - uCrown); float lod = clamp(log2(max(length(dFdx(way)), length(dFdy(way))) * 81.5), 0., 4.); vec2 at = vec2(atan(way.z, -way.x) / 6.28318 + .5, acos(clamp(way.y, -1., 1.)) / 3.14159); at = clamp(at, .004, .996) * vec2(1., .5); vec2 cell = vec2(mod(uWho, 4.), floor(uWho / 4.)); z = textureLod(uLocks, (cell + at) / 4., lod).r; hid = textureLod(uLocks, (cell + at + vec2(0., .5)) / 4., lod).r; if (hid < .45) discard; }
    c = pow(uHair, vec3(2.2)) * pow(z * 2., 2.1); vec3 t = normalize(vec3(.15, -1., .1) - g * dot(g, vec3(.15, -1., .1))); vec3 h = normalize(uSun + e); float th = dot(t, h) + (z - .5) * .5; open *= .6 + .7 * z;
    c *= mix(.62, 1., smoothstep(-.7, .5, g.y)); vec3 o = seen(vAt, g, g, c, 1., vec3(.004), open * mix(.35, 1., edge)); o += (c * 1.6 + .004) * uSunlight * pow(max(1. - th * th, 0.), 30.) * max(dot(g, uSun) * .7 + .3, 0.) * shade(vAt, g) * .3 * z; oOut = vec4(hazed(o, vAt), 1.); return; }
  else if (vStuff == 31) { rough = .6; } else if (vStuff == 33) { rough = .35; }
  else if (vStuff == 32) { vec2 q = (vHue.rg * 255. - 128.) / 10.; float lid = smoothstep(6.5, 2.5, q.x); q.x -= 1.1;                                                  // the upper lid lies over the top of the iris, and shades it
    float r = length(q), z = lumps(vec2(atan(q.y, q.x) * 7., r * 1.5)); vec3 iris = (vHue.b < .15 ? vec3(.13, .19, .22) : vHue.b < .3 ? vec3(.15, .15, .075) : vHue.b < .46 ? vec3(.10, .045, .018) : vHue.b < .6 ? vec3(.14, .075, .032) : vec3(.17, .10, .045)) * (.7 + .7 * z); iris *= mix(1., .35, smoothstep(4.6, 5.9, r)); c = mix(vec3(.004), iris, smoothstep(1.7, 2.1, r)); c = mix(c, vec3(.46, .42, .39) * (1. - .05 * max(r - 6., 0.)), smoothstep(5.7, 6.2, r)); c *= mix(.45, 1., lid); rough = .07; open *= .6; }
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, open), vAt), 1.); }`;
// ---- the ground: paving, asphalt, grass, sand, and the bay ----
const LAND_V = TOP_ + `
layout(location=0) in vec2 aAt; uniform mat4 uView; uniform vec3 uEye; out vec3 vAt; void main() { vAt = vec3(aAt.x, 0., aAt.y) - uEye; gl_Position = uView * vec4(vAt, 1.); }`;
const LAND_F = TOP_ + LIGHT_ + `
in vec3 vAt; out vec4 oOut; uniform sampler2DArray uGround; uniform sampler2D uPlan;
vec3 stuff(vec2 p, float k, float wide, inout vec3 n, inout float rough, float near) { vec2 u = p / wide; vec3 c = texture(uGround, vec3(u, k)).rgb; vec2 v = mat2(.8, .6, -.6, .8) * u * .37; c = mix(c, texture(uGround, vec3(v, k)).rgb, .35); vec4 f = texture(uGround, vec3(u, k + 4.)); f.rgb = pow(f.rgb, vec3(1. / 2.2)); n = normalize(vec3((f.x * 2. - 1.) * near, 1., -(f.y * 2. - 1.) * near)); rough = max(f.z, .5); return c; }
void main() { vec3 w = vAt + uEye; vec2 p = w.xz; if (abs(p.x - 17.5) < 9.98 && p.y > 88.82 && p.y < 114.5) discard;                    // the ghost train has a floor of its own
  float d = length(vAt), near = exp(-d / 60.), rough = .8; vec3 n = vec3(0, 1, 0), g = n, c, m; float shore = p.y + 96. + 9. * sin(p.x * .013) + 3. * drift(p * .05);
  if (shore < 0.) { float a = exp(-d / 260.); vec2 s = (vec2(lumps(p * 1.3 + uTime * .5), lumps(p * 1.3 - uTime * .45 + 9.)) - .5) * .10 * a + (vec2(lumps(p * .31 + uTime * .16), lumps(p * .31 - uTime * .13 + 4.)) - .5) * .10; n = normalize(vec3(s.x, 1., s.y)); vec3 e = normalize(-vAt), r = reflect(-e, n); r.y = abs(r.y); float F = .02 + .98 * pow(1. - max(dot(n, e), 0.), 5.), sun = pow(max(dot(r, uSun), 0.), 500.) * 50., foam = smoothstep(-2.6, -.3, shore + sin(uTime * .5 + p.x * .05) * 1.1) * smoothstep(.45, .6, drift(p * 1.1 + uTime * .1)); vec3 o = mix(mix(vec3(.030, .062, .066), vec3(.10, .12, .09), smoothstep(-30., 0., shore)) * (uSunlight * uSun.y * .6 + sky_light(g)), sky_seen(r, 2.), F) + uSunlight * sun * F; o = mix(o, vec3(.7) * (uSunlight * uSun.y + sky_light(g)), foam); oOut = vec4(hazed(o, vAt), 1.); return; }
  vec4 q = texture(uPlan, (p - vec2(-80., -30.)) / vec2(160., 224.)); bool in_ = abs(p.x) < 79. && p.y > -29. && p.y < 193.; float big = drift(p * .09), mid = drift(p * .7);
  if (!in_) q = vec4(0., 1., 0., 0.);
  if (p.y < -34.) { c = stuff(p, 3., 2.2, n, rough, near * .5); c = vec3(dot(c, vec3(.33))) * vec3(1.75, 1.5, 1.12); c *= .8 + .4 * mid; float wet = smoothstep(7., 0., shore); c *= mix(1., .55, wet); rough = mix(.95, .35, wet); }
  else if (p.y < -9.5) { c = stuff(p, 0., 3., n, rough, near) * (.8 + .35 * big); float line = smoothstep(.09, .06, abs(p.y + 17.)) * step(fract(p.x / 6.), .5) * step(p.y, -10.); c = mix(c, vec3(.62), line * .8); if (p.y < -24.) { c = stuff(p, 2., 3.6, n, rough, near) * vec3(.62, .82, .42) * (.7 + .6 * mid); if (p.y > -27.) c = stuff(p, 1., 2.4, n, rough, near); } }
  else { vec3 n2 = n; float r2 = rough; c = stuff(p, 0., 3., n, rough, near) * vec3(1.25, 1.2, 1.14) * (.78 + .36 * big); c *= 1. - .22 * smoothstep(.66, .82, drift(p * .9 + 40.)); vec3 pave = stuff(p, 1., 2.4, n2, r2, near) * (.86 + .28 * big); float k = smoothstep(.45, .55, q.r); c = mix(c, pave, k); n = normalize(mix(n, n2, k)); rough = mix(rough, r2, k); float edge = q.g + (lumps(p * 5.) - .5) * .25; if (edge > .5) { c = stuff(p, 2., 3.2, n, rough, near) * vec3(.60, .86, .40) * (.72 + .55 * mid); if (!in_) c *= .8 + .3 * big; } c *= 1. - .62 * q.b; }
  // Drops, and paper trodden flat, for a fair is never clean.
  vec2 dc = floor(p * 5.), dq = fract(p * 5.) - .5; float da = chance(dc + 5.) * 6.28; dq = vec2(dq.x * cos(da) - dq.y * sin(da), dq.x * sin(da) + dq.y * cos(da)); float drop = step(.9972, chance(dc)) * step(abs(dq.x) * 1.6 + lumps(p * 60.) * .12, .24) * step(abs(dq.y), .19) * near * step(-9., p.y) * step(q.g, .4); c = mix(c, vec3(.62, .58, .55) * (.6 + .4 * chance(dc + 3.)), drop * .7);
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, vec3(.035), 1. - .5 * q.b), vAt), 1.); }`;
// ---- the sky ----
const SKY_V = TOP_ + `out vec2 vIn; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1.; vIn = p; gl_Position = vec4(p, .999999, 1.); }`;
const SKY_F = TOP_ + LIGHT_ + `
in vec2 vIn; out vec4 oOut; uniform mat4 uBack; uniform float uNight;
void main() { vec4 q = uBack * vec4(vIn, 1., 1.); vec3 d = normalize(q.xyz / q.w); vec3 c = sky_seen(vec3(d.x, max(d.y, .002), d.z), 0.); float sun = dot(d, uSun); if (uNight < .5) c += uSunlight * (smoothstep(.99996, .99999, sun) * 40. + pow(max(sun, 0.), 900.) * .8);
  else { vec2 s = vec2(atan(d.z, d.x) * 180., asin(clamp(d.y, -1., 1.)) * 180.); vec2 i = floor(s); float k = chance(i); float r = length(s - i - .5 - (vec2(chance(i + 7.), chance(i + 9.)) - .5) * .6); c += vec3(.8, .88, 1.) * smoothstep(.16, .02, r) * step(.985, k) * (k - .98) * 22. * smoothstep(.03, .25, d.y); float moon = smoothstep(.99985, .99990, sun); c = mix(c, vec3(1.15, 1.1, 1.) * (.75 + .4 * drift(d.xy * 90.)), moon); c += vec3(.10, .11, .13) * pow(max(sun, 0.), 240.); }
  oOut = vec4(c, 1.); }`;
