// What the park looks like: every shader. Places are metres, y up, the front of the park to -z, and reach the shaders beside the eye, which keeps them fine.
'use strict';
const TOP_ = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DArrayShadow; precision highp sampler3D;
`;
const UNIT = { uDark: 0, skymap: 1, skysoft: 2, uGround: 3, uLamps: 4, uPlan: 5, uMoves: 6, uColours: 7, uSlopes: 8, uFloss: 9, uArt: 10 };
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
// Under the roof of a stand there is little sky, and pale walls and its own tubes instead. How far in a place is: nought outside.
const vec3 STAND_[5] = vec3[5](vec3(15., 27., 2.2), vec3(-13.5, 14., 1.7), vec3(9., 84., 2.2), vec3(-14., 86., 2.2), vec3(16.5, 13., 1.7));
float roofed(vec3 w) { float k = 0.; for (int i = 0; i < 5; i++) { vec3 b = STAND_[i]; if (abs(w.x - b.x) < b.z - .02 && w.z > b.y && w.z < b.y + 2.385 && w.y < 2.5) k = smoothstep(-.1, 1.1, w.z - b.y) * (.55 + .45 * smoothstep(0., 1., w.y)); } return k; }
vec3 house_lamps(vec3 w, vec3 n, vec3 e, float shine, vec3 f0, out vec3 glint) {
  vec3 sum = vec3(.0035, .003, .006); glint = vec3(0.); black_ = 0.; for (int i = 0; i < 8; i++) { vec4 h = uSpotHue[i], z = uZone[i]; if (h.r + h.g + h.b + h.a <= 0.) continue; vec2 in_ = min(w.xz - z.xy, z.zw - w.xz); float k = smoothstep(-.12, .12, min(in_.x, in_.y)); if (k <= 0.) continue;
    vec3 l = uSpot[i].xyz - w; float d2 = dot(l, l); l /= sqrt(d2); float far = max(1. - d2 / (uSpot[i].w * uSpot[i].w), 0.); k *= far * far / (d2 + .12); float wrap = max(dot(n, l) * .8 + .2, 0.); sum += h.rgb * k * wrap; black_ += h.a * k * (.35 + .65 * wrap); glint += h.rgb * k * max(dot(n, l), 0.) * min(bump_(max(dot(n, normalize(l + e)), 0.), max(shine, .02)), 12.) * .25 * f0; }
  black_ *= 3.8; glint *= 3.; return sum * 4.4 * (.72 + .28 * smoothstep(0., .5, w.y)); }
vec3 seen(vec3 at, vec3 n, vec3 g, vec3 c, float rough, vec3 f0, float open) {
  vec3 here = at + uEye; float room = housed(here), in_ = roofed(here); open *= (1. - room) * porch(here) * (1. - .72 * in_);
  vec3 e = normalize(-at); if (dot(n, e) < .02) n = normalize(n + e * (.02 - dot(n, e))); float nl = max(dot(n, uSun), 0.), nv = max(dot(n, e), .02), dark = nl > 0. ? shade(at, g) * smoothstep(-.02, .10, dot(g, uSun)) : 0.;
  vec3 h = normalize(uSun + e), F = f0 + (1. - f0) * pow(1. - max(dot(h, e), 0.), 5.); float a = max(rough * rough, .004), k = (rough + 1.) * (rough + 1.) / 8., vis = 1. / (4. * (nv * (1. - k) + k) * (max(nl, .001) * (1. - k) + k));
  vec3 glint = F * min(bump_(max(dot(n, h), 0.), a) * vis * nl, 24.), r = reflect(-e, n), Fe = f0 + (max(vec3(1. - rough), f0) - f0) * pow(1. - nv, 5.), from, lamp = lamplight(at, n, from);
  vec3 low = vec3(.16, .15, .14) * (uSunlight * uSun.y * .7 + sky_light(vec3(0, 1, 0))) + lamp * .12, mirror = mix(low, mix(sky_seen(vec3(r.x, abs(r.y), r.z), rough * 6.), sky_light(vec3(r.x, abs(r.y), r.z)), smoothstep(.5, .85, rough)), smoothstep(-.05 - rough * .3, .05 + rough * .3, r.y)) * open; vec3 far = lamps_at(at + uEye + r * 4.) * uLit * smoothstep(.85, .45, rough);
  if (in_ > 0.) { vec3 tubes = vec3(1., .90, .76) * in_ * mix(.5, .30, step(.01, uLit)); lamp += tubes * (.62 + .38 * n.y); mirror += tubes * vec3(.62, .58, .50) * (.7 + .5 * abs(r.y)); }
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
  if (s == 241 || globe) { float on = uLit > 0. || housed(w) > .5 || (vHue.r > .99 && abs(vHue.g - .541) < .01 && abs(vHue.b - .227) < .01) ? 1. : 0.; vec3 k = globe ? vec3(1., .76, .44) : c; float blink = .82 + .18 * sin(uTime * 5. + floor(vOwn.x * 1.7 + vOwn.y * 2.3 + vOwn.z * 1.3) * 2.1); vec3 glass = seen(vAt, n, g, c * .85, .12, vec3(.05), 1.); oOut = vec4(hazed(glass * (1. - on * .6) + k * on * 5.5 * blink, vAt), 1.); return; }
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
  else if (s == 52) { float k = sin((a.y > .7 ? vOwn.x : vOwn.x + vOwn.z) * 82.), far = smoothstep(.01, .05, fwidth(vOwn.x) + fwidth(vOwn.z)); n = normalize(n + (a.x > a.z ? vec3(0, 0, 1) : vec3(1, 0, 0)) * k * .5 * (1. - far)); c *= .75 + .4 * drift(u * vec2(1.3, .3)); f0 = vec3(.2); rough = .5;
    // A roof has lain in the weather for years: sheets of different ages, screwed down in rows, dull, with rust where they lap and run.
    if (g.y > .7) { vec2 q = vOwn.xz, sheet = floor(q / vec2(.76, 3.6)), f = fract(q / vec2(.76, 3.6)); float age = chance(sheet + 3.), lap = smoothstep(.03, .0, f.y) + smoothstep(.05, .0, f.x) * .6, run = drift(vec2(q.x * 3.1, q.y * .35)) * (.6 + .4 * age), rust = smoothstep(.50, .74, run + lap * .16 + drift(q * .32) * .14 - .07), row = abs(fract(q.y / .9) - .5);
      c = mix(vec3(.15, .16, .16) * (.78 + .34 * age), vec3(.17, .085, .045), rust * .8) * (.86 + .22 * drift(q * 5.)); c *= 1. - .35 * clamp(lap, 0., 1.); c = mix(c, vec3(.10), smoothstep(.022, .010, row) * step(.7, k) * (1. - far) * .7); f0 = vec3(.05); rough = .78; } }
  else if (s == 56 || s == 55 || s == 8) { c = vec3(.02, .025, .03); f0 = vec3(.08); rough = .04; }
  else if (s == 90) { c = vec3(.01); f0 = vec3(.86, .88, .90); rough = .03; vec3 r = reflect(-e, n); vec3 room = lamps_at(w + r * 5.) * uLit * 1.1 + c; oOut = vec4(hazed(seen(vAt, n, g, c, rough, f0, 1.) + room, vAt), 1.); return; }
  else if (s == 75 || s == 94 || s == 53) { float z = drift(u * 1.1), z2 = drift(u * 17.); c *= .74 + .34 * z + .14 * z2; rough = .84; }
  else if (s == 246) { vec3 id = floor(vOwn / vec3(3.3, 3.1, 3.3)); float on = uLit > 0. ? step(.52, chance(id.xz + id.y * 7.3)) : 0.; c = vec3(.02, .025, .03); f0 = vec3(.08); rough = .08; vec3 o = seen(vAt, n, g, c, rough, f0, 1.) + mix(vec3(1., .62, .30), vec3(1., .80, .58), chance(id.xz + 3.)) * on * (.22 + .3 * chance(id.zx)); oOut = vec4(hazed(o, vAt), 1.); return; }
  else if (s == 249) { // Oil that is frying: rings of bubbles come up, spread and burst, thickest in some places, and the oil shines between them.
    float froth = 0.; vec2 lean = vec2(0.); for (int k = 0; k < 3; k++) { float size = 70. + float(k) * 48.; vec2 v = vOwn.xz * size + float(k) * 7.3, id = floor(v), at = fract(v) - .5; float luck = chance(id + float(k) * 31.), t = fract(uTime * (.9 + luck) + luck * 9.), r = .10 + .36 * t; at -= (vec2(chance(id + 5.), chance(id + 9.)) - .5) * .24; float l = length(at), ring = smoothstep(.09, .0, abs(l - r)) * (1. - t * t) * step(.34, drift(vOwn.xz * 6. + uTime * .15) + luck * .3); froth += ring; lean += at / max(l, .01) * ring; }
    float near = exp(-d * .35); froth *= near; if (a.y > .7) n = normalize(n + vec3(lean.x, 0., lean.y) * .5 * near); c = mix(c, vec3(.92, .66, .30), clamp(froth * .55 + .12 * (1. - near), 0., .7)); rough = .10 + .25 * clamp(froth, 0., 1.); f0 = vec3(.05); }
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
  if (!in_) q = vec4(0., 1., 0., 0.); bool town = !in_ && p.y > -9.5; float kerb = 0.;
  if (p.y < -34.) { c = stuff(p, 3., 2.2, n, rough, near * .5); c = vec3(dot(c, vec3(.33))) * vec3(1.75, 1.5, 1.12); c *= .8 + .4 * mid; float wet = smoothstep(7., 0., shore); c *= mix(1., .55, wet); rough = mix(.95, .35, wet); }
  else if (p.y < -9.5) { c = stuff(p, 0., 3., n, rough, near) * (.8 + .35 * big); float line = smoothstep(.09, .06, abs(p.y + 17.)) * step(fract(p.x / 6.), .5) * step(p.y, -10.); c = mix(c, vec3(.62), line * .8); if (p.y < -24.) { c = stuff(p, 2., 3.6, n, rough, near) * vec3(.62, .82, .42) * (.7 + .6 * mid); if (p.y > -27.) c = stuff(p, 1., 2.4, n, rough, near); } }
  else { vec3 n2 = n; float r2 = rough; c = stuff(p, 0., 3., n, rough, near) * vec3(1.25, 1.2, 1.14) * (.78 + .36 * big); c *= 1. - .22 * smoothstep(.66, .82, drift(p * .9 + 40.)); vec3 pave = stuff(p, 1., 2.4, n2, r2, near) * (.86 + .28 * big); float k = smoothstep(.45, .55, q.r); c = mix(c, pave, k); n = normalize(mix(n, n2, k)); rough = mix(rough, r2, k); float edge = q.g + (lumps(p * 5.) - .5) * .25; if (edge > .5) { c = stuff(p, 2., 3.2, n, rough, near) * vec3(.60, .86, .40) * (.72 + .55 * mid); if (!in_) c *= .8 + .3 * big; } c *= 1. - .62 * q.b; }
  // The streets of the town (town.js, STREET): how far from the middle of the nearest, each way.
  if (town) { vec2 s = vec2(abs(mod(p.x + 42., 84.) - 42.), abs(mod(p.y - 198. + 26., 52.) - 26.)); float a = min(s.x, s.y), px = max(fwidth(a), .01), road = clamp((4.1 - a) / px + .5, 0., 1.), path = clamp((6.6 - a) / px + .5, 0., 1.); vec3 n3 = n; float r3 = rough; vec3 tar = stuff(p, 0., 3., n3, r3, near) * (.75 + .3 * big), flag = stuff(p, 1., 2.4, n3, r3, near) * vec3(1.05, 1.02, .98), yard = mix(stuff(p, 2., 3.2, n3, r3, near) * vec3(.62, .82, .42), flag * .8, smoothstep(.42, .58, drift(p * .11 + 3.)));
    c = mix(mix(yard * (.7 + .5 * mid), flag, path), tar, road); float along = s.x < s.y ? p.y : p.x, line = clamp((.07 - abs(a)) / px + .5, 0., 1.) * step(fract(along / 9.), .4) * step(8., max(s.x, s.y)); c = mix(c, vec3(.6), line * .7); n = normalize(mix(vec3(0, 1, 0), n3, .6)); rough = .9;  }
  // Drops, and paper trodden flat, for a fair is never clean.
  vec2 dc = floor(p * 5.), dq = fract(p * 5.) - .5; float da = chance(dc + 5.) * 6.28; dq = vec2(dq.x * cos(da) - dq.y * sin(da), dq.x * sin(da) + dq.y * cos(da)); float drop = step(.9972, chance(dc)) * step(abs(dq.x) * 1.6 + lumps(p * 60.) * .12, .24) * step(abs(dq.y), .19) * near * step(-9., p.y) * step(q.g, .4); c = mix(c, vec3(.62, .58, .55) * (.6 + .4 * chance(dc + 3.)), drop * .7);
  oOut = vec4(hazed(seen(vAt, n, g, c, rough, vec3(.035), 1. - .5 * q.b), vAt), 1.); }`;
// ---- the town: a few shapes set down many times (town.js). uFlat: 1, laid along the sun's way on the ground instead, as its shadow ----
const TOWN_V = TOP_ + `
layout(location=0) in vec3 aAt; layout(location=1) in vec3 aLook; layout(location=2) in float aPart; layout(location=3) in vec4 aFoot; layout(location=4) in vec4 aSize; layout(location=5) in vec4 aHue; layout(location=6) in vec4 aKind;
uniform mat4 uView; uniform vec3 uEye, uSun; uniform float uFlat; out vec3 vAt, vLook, vOwn, vSide; flat out vec3 vHue, vSize; flat out float vLuck, vFloors, vFar; flat out int vKind, vPart;
void main() { vKind = int(aKind.x + .5); vPart = int(aPart + .5); float c = cos(aFoot.w), s = sin(aFoot.w); vec3 p = aAt * aSize.xyz, n = normalize(aLook / aSize.xyz);
  if (vKind == 12) p *= .86 + .3 * sin(aAt.x * 4.1 + aHue.w * 30.) * sin(aAt.y * 3.7 + aHue.w * 17.) * sin(aAt.z * 4.3 + 1.);
  mat2 r = mat2(c, s, -s, c); vOwn = p; vSide = aLook; vec3 w = vec3(r * p.xz, p.y).xzy + aFoot.xyz; vLook = vec3(r * n.xz, n.y).xzy; if (uFlat > .5) w = vec3(w.xz - uSun.xz * max(w.y, 0.) / max(uSun.y, .12), .035).xzy;
  vAt = w - uEye; vHue = aHue.rgb; vLuck = aHue.a; vSize = aSize.xyz; vFloors = aSize.w; vFar = max(aKind.y, 1.); gl_Position = uView * vec4(vAt, 1.); if (uFlat > .5 && (vKind == 5 || vFar > 1. || w.z < -80.)) gl_Position = vec4(2., 2., 2., 1.); }`;
const TOWN_F = TOP_ + LIGHT_ + `
in vec3 vAt, vLook, vOwn, vSide; flat in vec3 vHue, vSize; flat in float vLuck, vFloors, vFar; flat in int vKind, vPart; out vec4 oOut; uniform float uFlat; uniform int uLeafy;
float band(float x, float a, float b, float w) { return clamp((x - a) / w + .5, 0., 1.) * clamp((b - x) / w + .5, 0., 1.); }
void main() {
  float d = length(vAt); vec3 g = normalize(vLook), e = normalize(-vAt), c = vHue, n = g; if (uLeafy == 0 && dot(g, e) < 0.) { g = -g; n = g; }
  if (uLeafy == 1) { // Leaves: clumps that let the sky through at the edge of the crown.
    float edge = abs(dot(g, e)), z = lumps(vOwn.xy * 2.6 + vOwn.z * 1.9 + vLuck * 50.) * .45 + lumps(vOwn.zy * 6. + vOwn.x * 5.) * .3 + lumps(vOwn.xy * 15. + vOwn.z * 11.) * .25; float gone = smoothstep(.75, .0, edge) * .72 + .16; if (d < 420. && z < gone) discard; if (uFlat > .5) { oOut = vec4(vec3(.42), 1.); return; }
    float deep = smoothstep(.25, .75, z); n = normalize(g + (vec3(chance(floor(vOwn.xy * 9.)), chance(floor(vOwn.yz * 9.) + 3.), chance(floor(vOwn.zx * 9.) + 7.)) - .5) * 1.1 * exp(-d / 160.)); c *= mix(.5, 1.35, deep) * mix(.62, 1.1, smoothstep(-.8, .7, g.y)); vec3 o = seen(vAt, n, g, c, .8, vec3(.02), mix(.55, 1., smoothstep(-.8, .4, g.y))); o += c * vec3(1., 1.15, .4) * uSunlight * max(dot(-n, uSun), 0.) * .25; oOut = vec4(hazed(o, vAt), 1.); return; }
  if (uFlat > .5) { oOut = vec4(vec3(.42), 1.); return; }
  float rough = .85, open = mix(.62, 1., smoothstep(0., 3.5, vOwn.y)), lit = 0.; vec3 f0 = vec3(.04); bool wall = abs(vSide.y) < .5;
  if (vKind == 13) { if (vPart == 1) { c = vec3(.012, .014, .016); rough = .06; } else if (vPart == 2) { c = vec3(.02); } else if (vPart == 3) { c = vec3(.6); rough = .1; } else if (vPart == 4) { c = vec3(.35, .02, .02); rough = .2; } else if (vPart == 5) { c = vec3(.3); rough = .3; f0 = vec3(.3); } else if (vPart == 6) { c = vec3(.025); rough = .55; } else rough = .22; }
  else if (vKind == 10) { vec2 q = abs(vSide.z) > .01 ? vec2(vOwn.x, vOwn.z) : vec2(vOwn.z, vOwn.x); float near = exp(-d / 130.), row = fract(abs(q.y) * 3.1), col = fract(q.x * 3.6 + floor(abs(q.y) * 3.1) * .5); c *= 1. - .35 * near * smoothstep(.80, 1., row) - .18 * near * smoothstep(.86, 1., col); c *= .8 + .4 * drift(vOwn.xz * .8 + vLuck * 30.); open = 1.; }
  else if (vKind < 6) {
    vec2 u = abs(vSide.x) > .5 ? vec2(vOwn.z, vSize.z) : vec2(vOwn.x, vSize.x); bool front = vSide.z < -.5; float px = max(length(vec2(length(dFdx(vOwn)), length(dFdy(vOwn)))), .002);
    if (!wall) { c = mix(vec3(.30, .29, .28), c, .3) * (.7 + .5 * drift(vOwn.xz * .7)); }
    else {
      // Brick, or render that has weathered; then a row of windows for every floor.
      float mottle = drift(vec2(u.x, vOwn.y) * .45 + vLuck * 70.); c *= .80 + .36 * mottle; if (vKind == 1 || vKind == 2) { vec2 b = vec2(u.x, vOwn.y) / vec2(.24, .086); b.x += .5 * mod(floor(b.y), 2.); vec2 q = fract(b); float near = clamp(1. - px / .05, 0., 1.); c *= mix(1., .82 + .4 * chance(floor(b)), near); c = mix(c, vec3(.42, .39, .35), near * max(step(.93, q.x), step(.86, q.y)) * .7); } c *= 1. - .3 * smoothstep(1.2, 0., vOwn.y) - .16 * smoothstep(.5, .0, vSize.y - vOwn.y) * mottle;
      float tall = (vSize.y - (vKind < 2 ? .5 : .7)) / vFloors, wide = vKind == 5 ? 1.5 * .21 : vKind == 4 ? 3.1 : vKind > 1 ? 3.4 : 3.0, many = max(1., floor(u.y / wide)), cell = u.y / many; vec2 q = vec2((u.x + u.y * .5) / cell, vOwn.y / tall), id = floor(q); q = fract(q) * vec2(cell, tall); float storey = id.y; vec2 half_, mid; mid = vec2(cell * .5, tall * .52);
      float which = chance(id + vec2(vLuck * 91., vSide.x * 7. + vSide.z * 13.)); half_ = vec2(vKind < 2 ? .52 : .85, vKind < 2 ? .78 : .72); if (vKind == 4) half_ = vec2(cell * .40, tall * .33); if (vKind == 5) half_ = vec2(cell * .42, tall * .36);
      bool door = vKind < 4 && storey < .5 && front && abs(id.x - floor(many * vLuck)) < .5; if (door) { mid = vec2(cell * .5, 1.1); half_ = vec2(.5, 1.1); } bool none = vKind < 4 && !front && which < .35 || storey >= vFloors; float w = max(px * 1.4, .01);
      // How deep in the wall the glass is set shows at the side and the top, where the reveal is seen and shades it.
      vec3 v = -e; float along = abs(vSide.x) > .5 ? dot(v, normalize(vec3(-vLook.z, 0., vLook.x))) * sign(vSide.x) : dot(v, normalize(vec3(vLook.z, 0., -vLook.x))) * -sign(vSide.z), into = max(dot(v, -g), .15), set = vKind == 5 ? .02 : .16; vec2 z = q - mid;
      float hole = band(z.x, -half_.x, half_.x, w) * band(z.y, -half_.y, half_.y, w), glassy = band(z.x, -half_.x + .06, half_.x - .06, w) * band(z.y, -half_.y + .06, half_.y - .06 - set * .6, w), bar = vKind == 5 ? 0. : max(band(z.x, -.035, .035, w), vKind < 2 ? band(z.y, -.03, .03, w) : 0.); if (none) { hole = 0.; glassy = 0.; }
      float sill = none || door || vKind > 3 ? 0. : band(z.x, -half_.x - .1, half_.x + .1, w) * band(z.y, -half_.y - .13, -half_.y, w); c = mix(c, vec3(.62, .60, .55), sill * .8);
      // Some flats have a balcony on every floor, with its rail and the dark behind it.
      if ((vKind == 3 || vKind == 4) && front) { float bay = step(.5, fract(id.x * .5 + floor(vLuck * 2.) * .5) * 2.); if (bay > .5 && storey > .5) { float slab = band(q.y, 0., .2, w), rail = band(q.y, .2, 1.15, w); c = mix(c, c * .42, band(q.y, 1.15, tall, w) * .8); c = mix(c, vec3(.55), slab * .7); c = mix(c, mix(vHue * .7, vec3(.5), step(.5, vLuck)), rail * .75); glassy *= 1. - max(rail, slab); hole *= 1. - max(rail, slab); } }
      vec3 frame = vKind == 5 ? c * .8 : door ? mix(vec3(.10, .03, .02), vec3(.03, .06, .10), step(.5, vLuck)) : mix(vec3(.62, .61, .58), vec3(.12, .12, .13), step(.7, vLuck)); c = mix(c, frame * .8, hole); float pane = glassy * (1. - bar); if (door) pane *= band(z.y, .35, 1., w);
      float blind = step(which, .45) * step(half_.y * (1. - which * 3.), z.y); vec3 in_ = mix(vec3(.018, .020, .022), vec3(.36, .33, .28), blind * .8); c = mix(c, in_, pane); rough = mix(rough, .06, pane); f0 = mix(f0, vec3(.055), pane); if (vKind == 5) f0 = mix(f0, vec3(.22), pane); open = mix(open, 1., pane * .5);
      n = normalize(mix(g, g + (vec3(chance(id + vLuck), chance(id + 5. + vLuck), chance(id + 9.)) - .5) * .05, pane)); lit = pane * step(.52, fract(which * 7.7 + vLuck * 3.)) * uLit; } }
  else if (vKind == 9 || vKind == 11) c *= .8 + .35 * drift(vOwn.xz * 1.3 + vOwn.y);
  vec3 o = seen(vAt, n, g, c, rough, f0, open); if (vKind == 13 && vPart == 4) o += vec3(.25, .01, .005) * uLit * .3; o += lit * mix(vec3(1.0, .62, .28), vec3(.85, .82, .72), step(.6, fract(vLuck * 9.7))) * (.35 + .5 * vLuck) * .9;
  if (vKind == 8) o += vec3(1., .74, .42) * uLit * (vLook.y < .5 ? 9. : 2.);
  oOut = vec4(hazed(o, vAt * vFar), 1.); }`;
// ---- the sky ----
const SKY_V = TOP_ + `out vec2 vIn; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1.; vIn = p; gl_Position = vec4(p, .999999, 1.); }`;
const SKY_F = TOP_ + LIGHT_ + `
in vec2 vIn; out vec4 oOut; uniform mat4 uBack; uniform float uNight;
void main() { vec4 q = uBack * vec4(vIn, 1., 1.); vec3 d = normalize(q.xyz / q.w); vec3 c = sky_seen(vec3(d.x, max(d.y, .002), d.z), 0.); float sun = dot(d, uSun); if (uNight < .5) c += uSunlight * (smoothstep(.99996, .99999, sun) * 40. + pow(max(sun, 0.), 900.) * .8);
  else { vec2 s = vec2(atan(d.z, d.x) * 180., asin(clamp(d.y, -1., 1.)) * 180.); vec2 i = floor(s); float k = chance(i); float r = length(s - i - .5 - (vec2(chance(i + 7.), chance(i + 9.)) - .5) * .6); c += vec3(.8, .88, 1.) * smoothstep(.16, .02, r) * step(.985, k) * (k - .98) * 22. * smoothstep(.03, .25, d.y); float moon = smoothstep(.99985, .99990, sun); c = mix(c, vec3(1.15, 1.1, 1.) * (.75 + .4 * drift(d.xy * 90.)), moon); c += vec3(.10, .11, .13) * pow(max(sun, 0.), 240.); }
  oOut = vec4(c, 1.); }`;
