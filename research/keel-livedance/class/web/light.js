// What the graphics chip does for the class at the barre. Places are in metres. The rules of light are keel-studio's lib/daylight's own, written again for a chip that lays triangles instead of following rays.
//
// Light: 1024 is a white sheet in soft light. Six windows light the room, and the mirror throws the light of the same six back, so there are twelve lamps; the second six stand behind the glass.
export const LAMPS = 12, TILE = 256, PEOPLE = 6;
const SMALL = /* wgsl */`
fn un16(v: u32) -> vec2f { return vec2f(f32(i32(v << 16u) >> 16u), f32(i32(v) >> 16u)); }
fn un_octa(v: u32) -> vec3f { let e = un16(v) / 32767.0; var n = vec3f(e, 1.0 - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.0); n.x += select(t, -t, n.x >= 0.0); n.y += select(t, -t, n.y >= 0.0); return normalize(n); }
fn octa(n0: vec3f) -> u32 { let n = n0 / max(abs(n0.x) + abs(n0.y) + abs(n0.z), 1e-9); var e = n.xy; if (n.z < 0.0) { e = (1.0 - abs(n.yx)) * select(vec2f(-1.0), vec2f(1.0), n.xy >= vec2f(0.0)); } let q = vec2i(round(e * 32767.0)); return (u32(q.x) & 65535u) | (u32(q.y) << 16u); }
fn un_colour(c: u32) -> vec3f { let s = vec3f(f32(c & 2047u) / 2047.0, f32((c >> 11u) & 2047u) / 2047.0, f32(c >> 22u) / 1023.0); return s * s; }
fn a_colour(c: vec3f) -> u32 { let s = sqrt(clamp(c, vec3f(0.0), vec3f(1.0))); return u32(s.x * 2047.0 + 0.5) | (u32(s.y * 2047.0 + 0.5) << 11u) | (u32(s.z * 1023.0 + 0.5) << 22u); }
struct Corner { nor: u32, kind: u32, colour: u32, look: u32, grain: u32, stands: u32, a: u32, b: u32 }
`;
const FRAME = /* wgsl */`
struct Frame { eye: mat4x4f, stood: vec3f, seed: f32, size: vec2f, dot_: f32, glass: f32, blend: f32, turn: f32, people: f32, still: f32, probe0: vec4f, probe1: vec4f, probe2: vec4f, lamps: array<vec4f, 36>, bodies: array<vec4f, 6>, maps: array<mat4x4f, 72>, frames: array<vec4f, 24> }
@group(0) @binding(0) var<uniform> F: Frame;
const GLOW = vec3f(62.0, 58.0, 52.0); const LIT = 8192.0;
`;
// ---- carrying somebody: where each corner is, a sum over bones whose terms never change (forms.py); then which way it faces: bare skin that only follows bones is turned by them, and the rest goes by the faces round it ----
export const CARRY = SMALL + /* wgsl */`
struct Body { base: u32, many: u32, me: u32, pad: u32, hips: vec4f, by: array<vec4f, 33> }
@group(0) @binding(0) var<uniform> P: Body;
@group(0) @binding(1) var<storage, read> first: array<u32>;
@group(0) @binding(2) var<storage, read> terms: array<array<u32, 3>>;
@group(0) @binding(3) var<storage, read> gfirst: array<u32>;
@group(0) @binding(4) var<storage, read> gives: array<vec2u>;
@group(0) @binding(5) var<storage, read> bones: array<vec4f>;           // three rows to a bone; the last number of each is where its middle is, from the hips
@group(0) @binding(6) var<storage, read_write> posed: array<vec4f>;
@group(0) @binding(7) var<storage, read> ring_first: array<u32>;
@group(0) @binding(8) var<storage, read> ring: array<u32>;
@group(0) @binding(9) var<storage, read> V: array<Corner>;
@compute @workgroup_size(64) fn carry(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= P.many) { return; } var p = vec3f(0.0); var n = vec3f(0.0); let s = un_octa(V[P.base + i].stands);
  for (var k = first[i]; k < first[i + 1u]; k++) { let t = terms[k]; let b = (t[0] & 255u) * 3u; let v = vec4f(un16(t[1]) / 32000.0, un16(t[2]).x / 32000.0, un16(t[0]).y / 16384.0); p += vec3f(dot(bones[b], v), dot(bones[b + 1u], v), dot(bones[b + 2u], v)); n += vec3f(dot(bones[b].xyz, s), dot(bones[b + 1u].xyz, s), dot(bones[b + 2u].xyz, s)) * v.w; }
  for (var k = gfirst[i]; k < gfirst[i + 1u]; k++) { let e = gives[k]; let g = (e.y >> 16u) & 255u; let w = P.by[g >> 2u][g & 3u]; if (abs(w) < 6.0) { continue; } let b = (e.y >> 24u) * 3u; let v = vec3f(un16(e.x), un16(e.y).x) * (w / 524288000.0); p += vec3f(dot(bones[b].xyz, v), dot(bones[b + 1u].xyz, v), dot(bones[b + 2u].xyz, v)); }
  posed[P.base + i] = vec4f(p + P.hips.xyz, bitcast<f32>(octa(n / max(length(n), 1e-9)))); }
@compute @workgroup_size(64) fn slopes(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= P.many) { return; } let p = posed[P.base + i].xyz; var m = vec3f(0.0); let a = ring_first[i]; let z = ring_first[i + 1u]; if (a == z) { return; } var side = vec3f(0.0);
  for (var k = a; k < z; k++) { let e = ring[k]; let u = posed[P.base + (e & 65535u)].xyz - p; let v = posed[P.base + (e >> 16u)].xyz - p; if (k == a) { side = u; } m += cross(u * 1000.0, v * 1000.0); }
  m = m / max(length(m), 1e-12); var u = side - m * dot(side, m); u = u / max(length(u), 1e-12); let s = un_octa(V[P.base + i].stands); posed[P.base + i].w = bitcast<f32>(octa(u * s.x + cross(m, u) * s.y + m * s.z)); }
`;
// ---- shadows: from each lamp a small picture of each body and of whoever stands between, so many to a sheet ----
export const CAST = FRAME + /* wgsl */`
@group(0) @binding(1) var<storage, read> posed: array<vec4f>;
struct Which { map: u32, flip: u32, a: u32, b: u32 }
@group(1) @binding(0) var<uniform> W: Which;
@vertex fn thrown(@builtin(vertex_index) i: u32, @builtin(instance_index) k: u32) -> @builtin(position) vec4f { var p = posed[i].xyz; if (k == 1u) { p.z = 2.0 * F.glass - p.z; } return F.maps[W.map] * vec4f(p, 1.0); }
`;
const SHADE = /* wgsl */`
fn vogel(i: i32, n: i32, turn: f32) -> vec2f { let r = sqrt((f32(i) + 0.5) / f32(n)); let a = f32(i) * 2.39996323 + turn; return r * vec2f(cos(a), sin(a)); }
struct Pane { at: vec3f, broad: f32, way: vec3f, high: f32, colour: vec3f, glass: f32 }
fn pane(l: u32) -> Pane { let a = F.lamps[l * 3u]; let b = F.lamps[l * 3u + 1u]; let c = F.lamps[l * 3u + 2u]; return Pane(a.xyz, a.w, b.xyz, b.w, c.xyz, c.w); }
// How much light a window gives a place that faces n, before anything stands in its way: its four quarters one by one, for some of it may be behind the place. wrap: light goes a few mm through skin, and comes round a little past where a harder thing would be dark.
fn worth(q: Pane, p: vec3f, n: vec3f, wrap: f32) -> f32 { let side = vec3f(-q.way.z, 0.0, q.way.x); var sum = 0.0;
  for (var i = 0u; i < 4u; i++) { let s = vec3f(0.0, (f32(i >> 1u) - 0.5) * q.high, 0.0) + side * ((f32(i & 1u) - 0.5) * q.broad); let to = q.at + s - p; let d2 = dot(to, to); let w = to / sqrt(d2); let c = -dot(w, q.way); if (c <= 0.0) { continue; } var nl = dot(n, w); if (wrap > 0.0 && nl > -0.171 && nl < 0.5) { nl = (nl + 0.171) * 0.5 / 0.671; } if (nl <= 0.0) { continue; } sum += q.broad * q.high * 1.302 / d2 * c * nl; } return sum * 0.25; }
// How much of a lamp a place on or near body b sees. A window is broad, so an edge of shadow is as soft as what throws it is far off.
fn sees(l: u32, b: u32, p0: vec3f, n: vec3f, turn: f32, looks: i32, dots: i32) -> f32 {
  let m = b * 12u + l; let q = F.maps[m] * vec4f(p0 + n * 0.010, 1.0); let c = q.xyz / q.w; if (q.w <= 0.0 || any(abs(c.xy) >= vec2f(0.985))) { return 1.0; }
  let L = pane(l); let R = F.bodies[b].w; let far = distance(L.at, F.bodies[b].xyz); let near = far - R - select(0.0, 2.7, L.glass > 0.5); let back = far + R; let d = q.w; let k = 1.0 / tan(asin(min(R / far, 0.9))); let tile = vec2f(f32(l), f32(b)); let sheet = vec2f(12.0, 6.0);
  let uv = c.xy * vec2f(0.5, -0.5) + 0.5; let window = vec2f(L.broad, L.high) * 0.5 * k; let edge = vec2f(0.6 / 256.0); let depth = c.z - 0.0007;
  // The window over the depth of what blocks times how much further off this place is: how far apart on the picture the rays to two sides of the window pass what stands between.
  let widest = window * (d - max(near, d - 1.3)) / (d * max(near, d - 1.3)); var sum = 0.0; var hits = 0.0;
  for (var i = 0; i < looks; i++) { let z = textureLoad(sheet_, vec2i((clamp(uv + vogel(i, looks, turn) * widest, edge, 1.0 - edge) + tile) * ${TILE}.0), 0); if (z < depth) { sum += near * back / (back - z * (back - near)); hits += 1.0; } }
  if (hits == 0.0) { return 1.0; } let e = sum / hits; let wide = max(window * max(d - e, 0.0) / (d * e), vec2f(0.8 / 256.0)); var s = 0.0;
  for (var i = 0; i < dots; i++) { let o = vogel(i, dots, turn + 1.0); s += textureSampleCompareLevel(sheet_, close, (clamp(uv + o * wide, edge, 1.0 - edge) + tile) / sheet, depth); } return s / f32(dots); }
// Light that has been round the room: a grid of places, with what comes from each of six sides.
fn probe(p: vec3f, n: vec3f) -> vec3f { let lo = vec3f(F.probe0.x, F.probe1.x, F.probe2.x); let hi = vec3f(F.probe0.y, F.probe1.y, F.probe2.y); let many = vec3f(F.probe0.z, F.probe1.z, F.probe2.z); let g = clamp((p - lo) / (hi - lo), vec3f(0.0), vec3f(0.9999)) * (many - 1.0); let i = vec3u(g); let f = fract(g); let m = vec3u(many); let w = n * n; var o = vec3f(0.0);
  // the rows lie x first, then height, then z
  for (var k = 0u; k < 8u; k++) { let c = vec3u(k & 1u, (k >> 1u) & 1u, k >> 2u); let at = i + c; let e = mix(1.0 - f, f, vec3f(c)); let j = ((at.x * m.y + at.y) * m.z + at.z) * 18u; let u = j + select(3u, 0u, n.x > 0.0); let v = j + select(9u, 6u, n.y > 0.0); let t = j + select(15u, 12u, n.z > 0.0);
    o += e.x * e.y * e.z * (vec3f(probes[u], probes[u + 1u], probes[u + 2u]) * w.x + vec3f(probes[v], probes[v + 1u], probes[v + 2u]) * w.y + vec3f(probes[t], probes[t + 1u], probes[t + 2u]) * w.z); } return o; }
`;
// ---- the light on every corner of everybody, once for the picture and the mirror both ----
const LIGHT_IN = SMALL + FRAME + /* wgsl */`
struct Body { base: u32, many: u32, me: u32, spots: u32, hips: vec4f, by: array<vec4f, 33> }
struct Lit { broad: vec3f, hidden: f32, sees: vec3u, pad: u32 }
@group(0) @binding(1) var sheet_: texture_depth_2d;
@group(0) @binding(2) var close: sampler_comparison;
@group(0) @binding(3) var<storage, read> probes: array<f32>;
`;
export const LIGHT = LIGHT_IN + SHADE + /* wgsl */`
struct Spot { area: f32, r: f32, g: f32, b: f32, who: u32, a: u32, c: u32, d: u32 }
struct Placed { at: vec3f, area: f32, n: vec3f, pad: f32, sends: vec4f }
@group(1) @binding(0) var<uniform> P: Body;
@group(1) @binding(1) var<storage, read> posed: array<vec4f>;
@group(1) @binding(2) var<storage, read_write> lit: array<Lit>;
@group(1) @binding(3) var<storage, read> V: array<Corner>;
@group(1) @binding(4) var<storage, read> spots: array<Spot>;
@group(1) @binding(5) var<storage, read_write> placed: array<Placed>;
@group(1) @binding(6) var<storage, read_write> got: array<vec4f>;
@group(1) @binding(7) var<storage, read> near: array<array<u32, 3>>;
// Which light goes from one part of somebody to another, and how much of the room's they hide from each other.
@compute @workgroup_size(64) fn place(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= P.spots) { return; } let s = spots[i]; let q = posed[P.base + s.who]; let n = un_octa(bitcast<u32>(q.w)); let e = lit[P.base + s.who].broad; placed[i] = Placed(q.xyz, s.area, n, 0.0, vec4f(e * vec3f(s.r, s.g, s.b), 0.0)); }
@compute @workgroup_size(64) fn pass_on(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= P.spots) { return; } let me = placed[i]; var sum = vec3f(0.0); var hidden = 0.0;
  for (var j = 0u; j < P.spots; j++) { let o = placed[j]; let v = o.at - me.at; let c = dot(me.n, v); if (c <= 0.0) { continue; } let k = -dot(o.n, v); if (k <= 0.0) { continue; } let d2 = dot(v, v); let f = c * k * o.area / (d2 * (3.14159 * d2 + o.area) + 1e-9); sum += o.sends.xyz * f; hidden += f; }
  if (hidden > 1.0) { sum /= hidden; hidden = 1.0; } got[i] = vec4f(sum, hidden); }
@compute @workgroup_size(64) fn fall(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= P.many) { return; } let at = P.base + i; let q = posed[at]; let n = un_octa(bitcast<u32>(q.w)); let skin = select(0.0, 1.0, (V[at].kind & 255u) == 1u); let was = lit[at]; var seen = array<f32, 12>(); let turn = fract(f32(i) * 0.61803399 + F.turn) * 6.2832;
  var e = GLOW; for (var l = 0u; l < 12u; l++) { let L = pane(l); let w = worth(L, q.xyz, n, skin); let old = f32((was.sees[l >> 2u] >> ((l & 3u) * 8u)) & 255u) / 255.0; var s = old; if (w > 0.0005 && (F.blend > 0.45 || ((l + u32(F.still)) & 1u) == 0u)) { s = mix(old, sees(l, P.me, q.xyz, n, turn, 5, 6), min(F.blend * select(2.0, 1.0, F.blend > 0.45), 1.0)); } seen[l] = s; e += L.colour * (w * s); }
  let b = near[at]; let w = unpack4x8unorm(b[2]); let g = got[b[0] & 65535u] * w.x + got[b[0] >> 16u] * w.y + got[b[1] & 65535u] * w.z + got[b[1] >> 16u] * w.w; e += probe(q.xyz, n) * (1.0 - g.w) + g.xyz;
  var o: Lit; o.broad = e; o.hidden = g.w; for (var k = 0u; k < 3u; k++) { let v = k * 4u; o.sees[k] = pack4x8unorm(vec4f(seen[v], seen[v + 1u], seen[v + 2u], seen[v + 3u])); } lit[at] = o; }
`;
// ---- the floor's light: what the windows gave it with nobody there, less what people keep from it ----
export const FLOOR = LIGHT_IN + SHADE + /* wgsl */`
@group(1) @binding(0) var<storage, read> about: array<u32>;
@group(1) @binding(1) var<storage, read> through: array<u32>;
@group(1) @binding(2) var out: texture_storage_2d<rgba16float, write>;
@group(1) @binding(3) var was: texture_2d<f32>;
@group(1) @binding(4) var<storage, read> feet: array<vec4f>;
@compute @workgroup_size(8, 8) fn floor_(@builtin(global_invocation_id) id: vec3u) { let size = vec2f(textureDimensions(out)); if (any(vec2f(id.xy) >= size)) { return; } // every other place of the floor is worked out in one picture, and the rest in the next
  if (F.blend <= 0.45 && ((id.x + id.y + u32(F.still)) & 1u) == 0u) { textureStore(out, id.xy, textureLoad(was, id.xy, 0)); return; } let p = vec3f((f32(id.x) + 0.5) / size.x * 12.0 - 6.0, 0.0, (f32(id.y) + 0.5) / size.y * 8.0 - 4.0); let g = clamp((vec2f(id.xy) + 0.5) / size * vec2f(240.0, 160.0) - 0.5, vec2f(0.0), vec2f(238.99, 158.99)); let c = vec2u(g); let f = fract(g); let turn = fract(f32(id.x * 7u + id.y * 13u) * 0.61803399 + F.turn) * 6.2832;
  var ind = vec3f(0.0); var w = array<f32, 12>(); for (var k = 0u; k < 4u; k++) { let u = vec2u(k & 1u, k >> 1u); let e = mix(1.0 - f, f, vec2f(u)); let a = e.x * e.y; let j = (c.y + u.y) * 240u + c.x + u.x; ind += un_colour(about[j]) * (2048.0 * a); for (var l = 0u; l < 12u; l++) { let v = f32((through[j * 3u + (l >> 2u)] >> ((l & 3u) * 8u)) & 255u) / 255.0; w[l] += v * v * a / 16.0; } }
  var open_ = 1.0; let people = u32(F.people); for (var b = 0u; b < people; b++) { for (var s = 0u; s < 4u; s++) { let q = feet[b * 4u + s]; let v = q.xyz - p; let d2 = dot(v, v); open_ *= 1.0 - clamp(q.w * v.y / (d2 * sqrt(d2) + 1e-5), 0.0, 0.8); } }
  var e = (GLOW + ind) * open_; for (var l = 0u; l < 12u; l++) { if (w[l] < 0.0002) { continue; } var s = 1.0; for (var b = 0u; b < people; b++) { let o = F.bodies[b]; let to = pane(l).at - p; let v = o.xyz - p; let t = clamp(dot(v, to) / dot(to, to), 0.0, 1.0); let r = v - to * t; if (dot(r, r) > (o.w + 0.35) * (o.w + 0.35)) { continue; } s *= sees(l, b, p, vec3f(0.0, 1.0, 0.0), turn, 6, 8); } e += pane(l).colour * (w[l] * s); }
  let old = textureLoad(was, id.xy, 0); textureStore(out, id.xy, vec4f(mix(old.xyz, e, F.blend * select(2.0, 1.0, F.blend > 0.45)), 1.0)); }
`;
// ---- the light on hair, at places along each strand: after Kajiya and Kay, with a second, coloured gleam ----
export const HAIR = SMALL + FRAME + /* wgsl */`
struct Lit { broad: vec3f, hidden: f32, sees: vec3u, pad: u32 }
struct Head { base: u32, begins: u32, many: u32, me: u32, frame: mat4x4f }
@group(0) @binding(1) var<uniform> H: Head;
@group(0) @binding(2) var<storage, read> hair: array<vec4u>;
@group(0) @binding(3) var<storage, read> lit: array<Lit>;
@group(0) @binding(4) var<storage, read_write> shone: array<u32>;
@compute @workgroup_size(64) fn hairs(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= H.many) { return; } let h = hair[i]; let q = vec3f(un16(h.x), un16(h.y).x) / 128000.0; let nx = hair[min(i + 1u, H.many - 1u)]; let pv = hair[max(i, 1u) - 1u]; let a = vec3f(un16(nx.x), un16(nx.y).x); let b = vec3f(un16(pv.x), un16(pv.y).x);
  let p = (H.frame * vec4f(q, 1.0)).xyz; let t = normalize((H.frame * vec4f(a - b, 0.0)).xyz + vec3f(1e-6)); let deep = f32((h.w >> 16u) & 255u) / 255.0; let open_ = 1.0 - 0.72 * deep; let c = un_colour(h.z); let v = normalize(F.stood - p); let n = normalize(v - t * dot(t, v)); let k = lit[H.base + (h.w & 65535u)]; let tv = dot(t, v); let sv = sqrt(max(1.0 - tv * tv, 0.0));
  // Where many hairs share a dot, what is seen is the shine of them all and not the glint of one.
  let far = smoothstep(0.0003, 0.002, distance(F.stood, p) * F.dot_);
  let out_ = normalize(p - (H.frame * vec4f(0.0, 0.0, 0.0, 1.0)).xyz); var o = c * (GLOW + vec3f(430.0, 370.0, 300.0)) * open_;
  for (var l = 0u; l < 12u; l++) { let L = F.lamps[l * 3u]; let W = F.lamps[l * 3u + 1u]; let to = L.xyz - p; let d2 = dot(to, to); let w = to / sqrt(d2); let g = L.w * W.w * 1.302 / d2 * max(-dot(w, W.xyz), 0.0); let own = f32((k.sees[l >> 2u] >> ((l & 3u) * 8u)) & 255u) / 255.0; let round_ = clamp(dot(out_, w) * 1.6 + 0.55, 0.0, 1.0); let s = round_ * open_ * mix(1.0, own, 0.5); if (s <= 0.0) { continue; }
    let tl = dot(t, w); let sl = sqrt(max(1.0 - tl * tl, 0.0)); let wrap = clamp((dot(n, w) + 0.55) / 1.55, 0.0, 1.0); let one = max(sl * sv - tl * (tv - 0.067), 0.0); let g1 = mix(pow(one, 40.0), pow(one, 10.0) * 0.52, far); let g2 = pow(max(sl * sv - tl * (tv + 0.0916), 0.0), 8.0); o += F.lamps[l * 3u + 2u].xyz * (g * s * wrap) * (c * (sl * 0.8125) + g1 * 0.046 + c * (g2 * 0.52)); }
  shone[H.begins + i] = a_colour(o / LIT); }
`;
// ---- the picture ----
export const DRAW = SMALL + FRAME + /* wgsl */`
struct Lit { broad: vec3f, hidden: f32, sees: vec3u, pad: u32 }
@group(0) @binding(1) var<storage, read> V: array<Corner>;
@group(0) @binding(2) var<storage, read> posed: array<vec4f>;
@group(0) @binding(3) var<storage, read> lit: array<Lit>;
@group(0) @binding(4) var<storage, read> probes: array<f32>;
@group(0) @binding(5) var even: sampler;
@group(0) @binding(6) var boards: texture_2d<f32>;
@group(0) @binding(7) var floor_lit: texture_2d<f32>;
@group(0) @binding(8) var room: texture_cube<f32>;
@group(0) @binding(9) var<storage, read> shone: array<u32>;
override CUBE: bool = false;                                              // drawing the room as it is seen from the middle of it, for what shines
` + SHADE.replace(/fn sees[\s\S]*?return s \/ f32\(dots\); }/, '') + /* wgsl */`
fn hash2(p: vec2f) -> f32 { var q = fract(vec3f(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
fn erf_(x: f32) -> f32 { let a = abs(x); let t = 1.0 + a * (0.278393 + a * (0.230389 + a * (0.000972 + a * 0.078108))); return sign(x) * (1.0 - 1.0 / (t * t * t * t)); }
// As film takes it: keel-studio's film_tones, with the edges a little darker and very bright light going white.
fn filmed(c0: vec3f, at: vec2f) -> vec4f { if (CUBE) { return vec4f(c0, 1.0); } let u = (at * 2.0 - F.size) / F.size.y; var c = max(c0, vec3f(0.0)) * (1.0 - dot(u, u) * 0.07); let m = max(c.x, max(c.y, c.z)); if (m > 2200.0) { c += (vec3f(m) - c) * min((m - 2200.0) / 14000.0, 0.7); }
  let x = c / 1024.0 * 0.88; var y = clamp(x * (x * 2.51 + 0.03) / (x * (x * 2.43 + 0.59) + 0.14), vec3f(0.0), vec3f(1.0)); y = select(1.055 * pow(y, vec3f(0.41667)) - 0.055, y * 12.92, y < vec3f(0.0031308)); let g = (hash2(at + F.seed * 91.7) + hash2(at * 1.31 + F.seed * 47.3 + 17.0)) / 2.0 - 0.5; return vec4f(y + g * 0.0108, 1.0); }
fn stood(k: u32) -> vec3f { if (k == 1u) { return vec3f(F.stood.xy, 2.0 * F.glass - F.stood.z); } return F.stood; }
fn placed_at(p: vec3f, k: u32) -> vec4f { if (k == 1u) { return F.eye * vec4f(p.xy, 2.0 * F.glass - p.z, 1.0); } return F.eye * vec4f(p, 1.0); }
fn tint(k: u32) -> vec3f { if (k == 1u) { return vec3f(0.93, 0.95, 0.94); } return vec3f(1.0); }
// What is seen in the mirror is drawn behind it, and only where the glass is; and the wall behind the glass is left out.
override CUT: bool = true;                                                 // whether what lies outside the glass has to be cut here; the picture itself has a stencil for that
fn in_glass(p: vec3f, k: u32) -> bool { if (!CUT || k == 0u) { return true; } let e = stood(1u); let t = (F.glass - e.z) / (p.z - e.z); let q = e + (p - e) * t; return abs(q.x) < 5.0 && q.y > 0.09 && q.y < 2.31 && p.z > F.glass; }
// A window in something shiny: how much of it the way back covers, spread by how rough the thing is.
fn gleams(p: vec3f, r: vec3f, rough: f32, seen: vec3u, spread0: f32) -> vec3f { var o = vec3f(0.0); let al = max(rough * rough, 0.02);
  for (var l = 0u; l < 12u; l++) { let s = f32((seen[l >> 2u] >> ((l & 3u) * 8u)) & 255u) / 255.0; if (s <= 0.0) { continue; } let q = pane(l); let c = -dot(r, q.way); let to = q.at - p; let far = -dot(to, q.way); if (far <= 0.0) { continue; } let t = far / max(c, 0.08); let h = p + r * t - q.at; let side = vec3f(-q.way.z, 0.0, q.way.x); let x = dot(h, side); let wide = (al * 1.25 + spread0) * length(to) * 1.4142; let u = (erf_((x + q.broad) / wide) - erf_((x - q.broad) / wide)) * 0.5; let v = (erf_((h.y + q.high) / wide) - erf_((h.y - q.high) / wide)) * 0.5; o += q.colour * (u * v * s * smoothstep(-0.25, 0.15, c)); } return o; }
struct Out { @builtin(position) at: vec4f, @location(0) @interpolate(perspective, centroid) p: vec3f, @location(1) @interpolate(perspective, centroid) n: vec3f, @location(2) @interpolate(perspective, centroid) colour: vec3f, @location(3) @interpolate(perspective, centroid) look: vec4f, @location(4) @interpolate(perspective, centroid) grain: vec3f, @location(5) @interpolate(flat, either) kind: u32, @location(6) @interpolate(perspective, centroid) broad: vec3f, @location(7) @interpolate(flat, either) seen: vec3u, @location(8) @interpolate(perspective, centroid) hidden: f32, @location(9) @interpolate(perspective, centroid) cloth: vec2f, @location(10) @interpolate(flat, either) knit: u32 }
@vertex fn stand(@builtin(vertex_index) i: u32, @builtin(instance_index) k: u32) -> Out { let v = V[i]; let q = posed[i]; let l = lit[i]; var o: Out; o.p = q.xyz; o.n = un_octa(bitcast<u32>(q.w)); o.at = placed_at(q.xyz, k); o.colour = un_colour(v.colour); let s = f32((v.look >> 8u) & 255u) / 255.0; o.look = vec4f(f32(v.look & 255u) / 255.0, s * s, f32((v.look >> 16u) & 255u) / 255.0 * 0.31738, 0.0); let kind = v.kind & 255u; o.kind = kind | (k << 8u);
  if (kind == 2u) { o.grain = vec3f(un16(v.grain & 0x7FFF7FFFu) - 1024.0, f32(v.grain >> 31u)); } else if (kind == 4u) { o.grain = vec3f(f32(v.grain & 1023u), f32((v.grain >> 10u) & 1023u), f32(v.grain >> 20u)) / 1000.0; } else if (kind == 5u || v.b > 0u) { o.grain = vec3f(f32(v.grain), 0.0, 0.0); } let on = bitcast<vec2i>(vec2u(v.a << 16u, v.a)) >> vec2u(16u); o.cloth = vec2f(on) * 2.0; o.knit = v.b; o.broad = l.broad; o.seen = l.sees; o.hidden = l.hidden; return o; }
fn hash1(n: u32) -> f32 { var h = n * 747796405u + 2891336453u; h = ((h >> ((h >> 28u) + 4u)) ^ h) * 277803737u; return f32((h >> 22u) ^ h) / 4294967296.0; }
fn eye_of(g: vec3f, c: vec3f) -> vec3f { var r = length(g.xy); if (g.z > 0.5) { r = 1000.0; } let iris = 198.0; var k: vec3f;
  if (r > iris) { k = mix(vec3f(1190.0, 1080.0, 990.0), vec3f(1230.0, 760.0, 640.0), clamp((r - iris - 60.0) * 0.003, 0.0, 0.5)); k = mix(k, vec3f(700.0, 650.0, 650.0), clamp((iris + 26.0 - r) * 0.03, 0.0, 0.7)) / 4096.0; }
  else if (r > 56.0) { let a = atan2(g.y, g.x); let v = (hash1(u32(a * 40.0 + 200.0)) * 0.34 + hash1(u32(a * 17.0 + 700.0)) * 0.1 + 0.45 + (r - 56.0) * 0.002) * 1.25; k = c * v; let grey = dot(k, vec3f(1.0 / 3.0)); k = mix(k, vec3f(grey), 0.12) * 0.64 * (1.0 - clamp((r - iris + 44.0) * 0.02, 0.0, 0.64)); } else { k = vec3f(0.005); }
  return k * (1.0 - clamp((g.y - 30.0) * 0.004, 0.0, 0.48)); }
// ---- knitted cloth (keel-studio's lib/studiocloth and keel-wardrobe's lib/stretch_look): u across a piece and v down it, from its edge, and how wide a dot of the picture is there, all 1/32 mm ----
fn soft(p: vec2f, cell: f32) -> f32 { let q = p / cell + 4096.0; let i = vec2u(floor(q)); var f = fract(q); f = f * f * (3.0 - 2.0 * f); let a = hash1(i.x + i.y * 7919u); let b = hash1(i.x + 1u + i.y * 7919u); let c = hash1(i.x + (i.y + 1u) * 7919u); let d = hash1(i.x + 1u + (i.y + 1u) * 7919u); return mix(mix(a, b, f.x), mix(c, d, f.x), f.y) - 0.5; }
fn seen_at(dot_: f32, cell: f32) -> f32 { return clamp((cell * 0.875 - dot_) / (cell * 0.625), 0.0, 1.0); }
// Columns of loops, each a pair of legs that catch the light, and rows. 1 on the average.
fn loops(p: vec2f, wale: f32, course: f32) -> f32 { let side = abs(fract(p.x / wale) - 0.5); let y = abs(fract((p.y + side * course * 0.73) / course) - 0.5); return 1.035 + (0.25 - abs(side - 0.225)) * 0.86 - max(side - 0.39, 0.0) * 2.0 - max(y - 0.32, 0.0) * 0.5; }
struct Knit { c: f32, bloom: f32 }
fn knitted(knit: u32, p: vec2f, dot_: f32, edge: f32) -> Knit { var k = Knit(1.0, 1.0); let m = knit & 255u; let q = seen_at(dot_, 46.0);
  if (m == 70u) { k.c = (1.0 + soft(p * vec2f(1.0, 0.5), 900.0) * 0.086) * (1.0 + soft(p * vec2f(0.3333, 1.0), 150.0) * 0.058 * seen_at(dot_, 150.0) + soft(p * vec2f(1.0, 0.0833), 46.0) * 0.09 * q);
    if (edge < 250.0) { // the binding: a rolled edge, two rows of stitches, and the step where it ends
      let one = max(dot_, 1.0); k.bloom = 0.32; k.c *= 1.0 - max(26.0 - edge, 0.0) * 0.006 * seen_at(dot_, 60.0); if (edge > 238.0) { k.c *= 0.9; } k.c *= 1.0 - 0.36 * clamp((12.0 - abs(edge - 226.0)) / one + 0.5, 0.0, 1.0) * min(24.0 / one, 1.0);
      for (var r = 0; r < 2; r++) { let off = abs(edge - 150.0 - f32(r) * 48.0); let near = seen_at(dot_, 40.0); if (off < 5.0 && fract((p.x + p.y) / 72.0) > 0.21) { k.c *= 1.0 + 0.2 * near; } else if (off < 13.0) { k.c *= 1.0 - 0.15 * near; } } } }
  if (m == 71u) { k.c = (1.0 + soft(p * vec2f(1.0, 0.1667), 500.0) * 0.05) * (1.0 + soft(p * vec2f(1.0, 0.025), 16.0) * 0.05 * seen_at(dot_, 16.0)); if (edge < 900.0 && edge > 860.0) { k.c *= 0.8; } }
  var cell = select(vec2f(14.0, 11.0), vec2f(9.0), m == 71u);
  if (m < 70u) { let over = f32((knit >> 8u) & 1023u); let piece = (knit >> 18u) & 63u;
    if (m == 62u) { cell = vec2f(23.0, 18.0); k.c = 1.0 + soft(p * vec2f(1.0, 0.0625), 60.0) * 0.14 * seen_at(dot_, 60.0) + soft(p, 1400.0) * 0.08; } else if (m == 63u) { cell = vec2f(15.0, 12.0); k.c = 1.0 + soft(p * vec2f(1.0, 0.125), 240.0) * 0.05; }
    else if (m == 64u) { cell = vec2f(16.0); let up = abs(fract(p.x / 90.0) - 0.5) * 1.024; k.c = 1.0 + (0.09 - max(up - 0.3, 0.0) * (3.0 - min(over, 600.0) * 0.002)) * seen_at(dot_, 90.0); } else { cell = vec2f(12.0, 9.0); }
    if ((knit >> 24u) == 1u) { return k; }
    // The hem: darker for being double, a line of shade where it ends, two rows of stitches; a waistband has one. Then the seam of each piece, sewn flat with a zigzag.
    let one = max(dot_, 1.0); let waist = edge >= 3200.0; let e = select(edge, edge - 3200.0, waist); let deep = select(256.0, 1088.0, waist); if (e < deep) { k.c *= 0.955; } k.c *= 1.0 - 0.35 * clamp((18.0 - abs(e - deep - 14.0)) / one + 0.5, 0.0, 1.0) * min(36.0 / one, 1.0);
    let near = seen_at(dot_, 60.0); for (var r = 0; r < 2; r++) { if (r == 1 && waist) { break; } let off = abs(e - deep + 64.0 + f32(r) * 96.0); if (off < 6.0) { k.c *= 1.0 + select(-0.32, 0.23, fract((p.x + p.y) / 88.0) < 0.7) * near; } else if (off < 15.0) { k.c *= 1.0 - 0.14 * near; } }
    let across = select(p.x, -p.x, piece == 3u); let at = select(select(abs(across - 4000.0), abs(abs(p.x) - 4400.0), piece < 3u), abs(abs(p.x) - 7540.0), piece == 0u); if (at < 90.0) { let zig = abs(at - abs(fract(p.y / 80.0) - 0.5) * 160.0); k.c *= 1.0 + select(select(-0.07, 0.18, zig < 7.0), -0.28, at < 8.0) * near; } }
  let s = seen_at(dot_ * 1.6, cell.x); if (s > 0.0) { k.c *= 1.0 + (loops(p, cell.x, cell.y) - 1.0) * s; } return k; }
@fragment fn her(i: Out) -> @location(0) vec4f { let broad = fwidth(i.grain.x); let wide = fwidth(i.cloth); let mir = i.kind >> 8u; if (!in_glass(i.p, mir)) { discard; } let kind = i.kind & 255u; let e = stood(mir); let v = normalize(e - i.p); var n = normalize(i.n); let look = dot(n, v); if (look < 0.0244) { n = normalize(n + v * (0.028 - look)); } var c = i.colour; var rough = i.look.x; var shine = i.look.y; let nv = max(dot(n, v), 0.0122);
  if (kind == 2u) { c = eye_of(i.grain, vec3f(0.12, 0.055, 0.03)); rough = 0.07; shine = 0.0342; }
  // Tights: skin shows through where one looks straight at them, and hardly at all along their sides (keel-studio's lib/studiocloth).
  if (kind == 4u) { let through = 1.0 - i.grain.x; let q = clamp(nv, 0.117, 1.0); let bare = clamp(through * q * (1.3 - 0.3 / q), 0.0, through); let d = i.grain.y; c = mix(c, vec3f(2700.0 - d * 2300.0, 1760.0 - d * 1640.0, 1330.0 - d * 1270.0) / 4096.0, bare); }
  var bloom = i.look.z; if (i.knit > 0u) { let k = knitted(i.knit, i.cloth, max(wide.x, wide.y), select(i.grain.x, i.grain.z * 1000.0, kind == 4u)); c *= k.c; bloom *= k.bloom; }
  let graze = 1.0 - nv; let q5 = graze * graze * graze * graze * graze; let fr = shine + (1.0 - shine) * q5 * (1.0 - 0.8 * rough); let r = reflect(-v, n); let gleam = gleams(i.p, r, rough, i.seen, 0.0) + (probe(i.p, r) * 1.0 + GLOW) * (1.0 - i.hidden);
  // Looked at along it, a rough thing hides much of what it would send back (Smith). What isn't sent back goes in, or everybody would have a dark line around them. A brow is hairs, and has no polish.
  let kept = nv / mix((rough + 1.0) * (rough + 1.0) * 0.125, 1.0, nv) * select(select(1.0, 0.6, kind == 1u), 0.12, kind == 3u); return filmed((i.broad * c * (1.0 - fr * min(kept, 1.0) + bloom * q5) + gleam * fr * kept / (1.0 + rough * graze)) * tint(mir), i.at.xy); }
// ---- hair ----
struct Head { base: u32, begins: u32, many: u32, me: u32, frame: mat4x4f, wide: vec2f }
@group(1) @binding(0) var<uniform> H: Head; @group(1) @binding(1) var<storage, read> hair: array<vec4u>; @group(1) @binding(2) var<storage, read> seg: array<vec2u>;
struct Strand { @builtin(position) at: vec4f, @location(0) @interpolate(perspective, centroid) colour: vec3f, @location(1) p: vec3f, @location(2) @interpolate(flat, either) kind: u32, @location(3) @interpolate(flat, either) thick: f32 }
fn hair_at(i: u32) -> vec3f { let h = hair[i]; return (H.frame * vec4f(vec3f(un16(h.x), un16(h.y).x) / 128000.0, 1.0)).xyz; }
@vertex fn strand(@builtin(vertex_index) vi: u32, @builtin(instance_index) k: u32) -> Strand { let s = seg[vi / 6u]; let c = vi % 6u; let far = c == 1u || c == 2u || c == 4u; let left_ = c == 0u || c == 1u || c == 3u; let j = select(s.x, s.y, far); let a = hair_at(s.x); let b = hair_at(s.y); var p = select(a, b, far); let e = stood(k); var o: Strand; let v = normalize(e - p); let side = normalize(cross(b - a, v) + vec3f(1e-9)); let thin = f32(hair[j].y >> 16u) / 512000.0 * select(H.wide.x, H.wide.y, k == 1u); // Far off, the hairs that were left out are made up for in full, or the wall is seen through a head of short curls.
  let wide = thin * (1.0 + 1.2 * smoothstep(1.0, 4.0, distance(p, e) * F.dot_ / thin)); let w = max(wide, distance(p, e) * F.dot_ * 0.8); p += side * select(-0.5, 0.5, left_) * w; o.p = p; o.at = placed_at(p, k); o.colour = un_colour(shone[H.begins + j]) * LIT; o.kind = k; o.thick = min(wide / w, 1.0); return o; }
// The glass itself: first it marks the picture where it is seen, and then what stood behind it there is gone.
struct Gone { @builtin(position) at: vec4f }
@vertex fn glass_v(@builtin(vertex_index) i: u32) -> Gone { var c = array<vec2f, 6>(vec2f(-5.0, 0.09), vec2f(5.0, 0.09), vec2f(5.0, 2.31), vec2f(-5.0, 0.09), vec2f(5.0, 2.31), vec2f(-5.0, 2.31)); return Gone(F.eye * vec4f(c[i], F.glass, 1.0)); }
@fragment fn pane_f() { }
@fragment fn gone_f() -> @builtin(frag_depth) f32 { return 1.0; }
struct Some { @location(0) c: vec4f, @builtin(sample_mask) mask: u32 }
@fragment fn threads(i: Strand) -> Some { if (!in_glass(i.p, i.kind)) { discard; } var o: Some; let r = hash2(i.at.xy + i.p.xy * 977.0); let many = u32(i.thick * 4.0 + r); let turn = u32(r * 4.0) & 3u; let m = (1u << many) - 1u; o.mask = ((m << turn) | (m >> (4u - turn))) & 15u; if (o.mask == 0u) { discard; } o.c = filmed(i.colour * tint(i.kind), i.at.xy); return o; }
// ---- the room ----
struct Set { @builtin(position) at: vec4f, @location(0) p: vec3f, @location(1) n: vec3f, @location(2) colour: vec3f, @location(3) look: vec4f, @location(4) @interpolate(flat, either) kind: u32, @location(5) light: vec3f }
@vertex fn set_v(@location(0) p: vec3f, @location(1) n: u32, @location(2) c: u32, @location(3) r: u32, @location(4) l: u32, @location(5) m: u32, @builtin(instance_index) k: u32) -> Set { var o: Set; o.p = p; o.at = placed_at(p, k); o.n = un_octa(n); o.colour = un_colour(c); let s = f32((r >> 8u) & 255u) / 255.0; o.look = vec4f(f32(r & 255u) / 255.0, s * s, f32((r >> 16u) & 255u) / 255.0 * 0.31738, 0.0); o.light = un_colour(l) * LIT + GLOW; o.kind = (m & 255u) | (k << 8u); return o; }
// The room as something shiny sees it: a picture of it taken from its middle, looked up where the way back meets the walls.
fn round_about(p: vec3f, r: vec3f, rough: f32) -> vec3f { let lo = vec3f(-6.0, 0.0, -4.0); let hi = vec3f(6.0, 4.0, 4.0); let q = clamp(p, lo + 0.02, hi - 0.02); let a = (hi - q) / r; let b = (lo - q) / r; let t = max(a, b); let far = min(t.x, min(t.y, t.z)); return textureSampleLevel(room, even, q + r * far - vec3f(0.5, 1.6, 0.6), clamp(log2(max(rough * rough, 0.0001) * 180.0), 0.0, 7.0)).xyz; }
@fragment fn set_f(i: Set) -> @location(0) vec4f { let mir = i.kind >> 8u; if (!in_glass(i.p, mir)) { discard; } let m = i.kind & 255u; if (CUT && mir == 0u && i.p.z < -3.9995 && abs(i.p.x) < 5.0 && i.p.y > 0.09 && i.p.y < 2.31) { discard; } if (m == 81u) { let y = (i.p.y * 1000.0 - 900.0) * 1000.0 / 2400.0; let a = i.p.x * 0.9 + i.p.z * 0.9; let leaf = sin(a * 3.1 + 1.0) * 90.0 + sin(a * 7.7 + i.p.y * 5.0) * 60.0 + sin(a * 17.0 - i.p.y * 13.0) * 40.0; let w = clamp(((620.0 - y) * 2.0 + leaf * 2.0) / 1000.0, 0.0, 0.8); return filmed(mix(i.colour, i.colour * vec3f(0.56, 0.66, 0.46), w) * 5200.0 * tint(mir), i.at.xy); }
  let v = normalize(stood(mir) - i.p); var n = normalize(i.n); if (dot(n, v) < 0.0) { n = -n; } let nv = max(dot(n, v), 0.0122); let graze = 1.0 - nv; let q5 = graze * graze * graze * graze * graze; let rough = i.look.x; let fr = i.look.y + (1.0 - i.look.y) * q5 * (1.0 - 0.8 * rough); var c = i.light * i.colour * (1.0 - fr + i.look.z * q5); if (!CUBE) { c += round_about(i.p, reflect(-v, n), rough) * fr; } return filmed(c * tint(mir), i.at.xy); }
struct Plank { @builtin(position) at: vec4f, @location(0) p: vec3f, @location(1) @interpolate(flat, either) kind: u32 }
@vertex fn floor_v(@builtin(vertex_index) i: u32, @builtin(instance_index) k: u32) -> Plank { var c = array<vec2f, 6>(vec2f(-6.2, -4.0), vec2f(6.2, -4.0), vec2f(6.2, 4.2), vec2f(-6.2, -4.0), vec2f(6.2, 4.2), vec2f(-6.2, 4.2)); var o: Plank; o.p = vec3f(c[i].x, 0.0, c[i].y); o.at = placed_at(o.p, k); o.kind = k; return o; }
@fragment fn floor_f(i: Plank) -> @location(0) vec4f { let uv = (i.p.xz + vec2f(6.0, 4.0)) / vec2f(12.0, 8.0); let s = textureSampleGrad(boards, even, uv, dpdx(uv) * 0.6, dpdy(uv) * 0.6).xyz; if (!in_glass(i.p, i.kind)) { discard; } let light = textureSampleLevel(floor_lit, even, uv, 0.0).xyz; let c = s * s; let v = normalize(stood(i.kind) - i.p); let nv = max(v.y, 0.0122); let graze = 1.0 - nv; let q5 = graze * graze * graze * graze * graze; let rough = 0.335; let fr = 0.0366 + 0.9634 * q5 * (1.0 - 0.8 * rough); var o = light * c * (1.0 - fr); if (!CUBE) { o += round_about(i.p, reflect(-v, vec3f(0.0, 1.0, 0.0)), rough) * fr * min(dot(light, vec3f(0.33)) / 900.0, 1.0); } return filmed(o * tint(i.kind), i.at.xy); }
`;
export const SHRINK = /* wgsl */`
@group(0) @binding(0) var big: texture_2d<f32>; @group(0) @binding(1) var even: sampler;
@vertex fn whole(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4.0 - 1.0, f32(i >> 1u) * 4.0 - 1.0, 0.0, 1.0); }
@fragment fn shrink(@builtin(position) at: vec4f) -> @location(0) vec4f { let d = 1.0 / vec2f(textureDimensions(big)); let uv = at.xy * 2.0 * d; return (textureSampleLevel(big, even, uv + d * vec2f(-0.75, -0.25), 0.0) + textureSampleLevel(big, even, uv + d * vec2f(0.75, 0.25), 0.0) + textureSampleLevel(big, even, uv + d * vec2f(-0.25, 0.75), 0.0) + textureSampleLevel(big, even, uv + d * vec2f(0.25, -0.75), 0.0)) / 4.0; }
`;
