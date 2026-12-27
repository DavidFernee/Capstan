// What the graphics chip does. Places are in metres here; her rest shape and what moves it are in thirty-seconds of a millimetre, as Capstan has them.
// The rules of light are keel-swan's lib/limelight's own, written again for a chip that lays triangles rather than following rays; the names are kept where they are the same.
const COMMON = /* wgsl */`
fn un16(v: u32) -> vec2f { return vec2f(f32(i32(v << 16) >> 16), f32(i32(v) >> 16)); }
fn un_octa(v: u32) -> vec3f { let e = un16(v) / 32767.0; var n = vec3f(e, 1.0 - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.0); n.x += select(t, -t, n.x >= 0.0); n.y += select(t, -t, n.y >= 0.0); return normalize(n); }
fn octa(n0: vec3f) -> u32 { let n = n0 / max(abs(n0.x) + abs(n0.y) + abs(n0.z), 1e-9); var e = n.xy; if (n.z < 0.0) { e = (1.0 - abs(n.yx)) * select(vec2f(-1.0), vec2f(1.0), n.xy >= vec2f(0.0)); }
  let q = vec2i(round(e * 32767.0)); return (u32(q.x) & 65535u) | (u32(q.y) << 16u); }
struct Corner { a: u32, b: u32, nor: u32, bone: u32, share: u32, colour: u32, look: u32, grain: u32 }
`;
// ---- carrying her ----
export const CARRY = (MID, ROWS) => COMMON + /* wgsl */`
struct Now { by: array<vec4f, ${ROWS}>, does: array<vec4f, 2>, eye: array<vec4f, 2>, counts: vec4u }
@group(0) @binding(0) var<uniform> now: Now;
@group(0) @binding(1) var<storage, read> V: array<Corner>;
@group(0) @binding(2) var<storage, read> start: array<u32>;
@group(0) @binding(3) var<storage, read> gives: array<array<u32, 3>>;
@group(0) @binding(4) var<storage, read> lid: array<u32>;
@group(0) @binding(5) var<storage, read> learn: array<u32>;
@group(0) @binding(6) var<storage, read> bones: array<vec4f>;            // three rows to a bone, the shift last
@group(0) @binding(7) var<storage, read_write> posed: array<vec4f>;
fn weight(i: u32) -> f32 { return now.by[i >> 2u][i & 3u]; }
fn small(v: u32, s: u32) -> f32 { return f32(i32(v << (24u - s)) >> 24) * 128.0; }
fn learnt(k: u32, d: u32, c: u32) -> f32 { let i = k * 30u + d * 6u + c; return f32(i32(learn[i >> 1u] << (16u - (i & 1u) * 16u)) >> 16); }
@compute @workgroup_size(64) fn carry(@builtin(global_invocation_id) id: vec3u) {
  let i = id.x + id.y * 4194240u; if (i >= now.counts.x) { return; }
  let v = V[i]; let a = un16(v.a); let rest = vec3f(a.x, a.y + ${MID}.0, un16(v.b).x); var p = rest; var n = un_octa(v.nor) * 16384.0;
  // Her face: so much of each thing it has learnt to do, and a lid goes round the eye and not through it.
  let l = lid[i]; if (l != 0xFFFFFFFFu) { let k = l & 0x0FFFFFFFu; let about = l >> 28u; var q = vec3f(0.0); var m = vec3f(0.0); var r = 0.0; var g = vec3f(0.0); var r0 = 0.0; if (about > 0u) { g = now.eye[about - 1u].xyz; r0 = distance(rest, g); r = r0; }
    for (var d = 0u; d < 5u; d++) { let s = now.does[d >> 2u][d & 3u] / 1024.0; if (s == 0.0) { continue; } let go = vec3f(learnt(k, d, 0u), learnt(k, d, 1u), learnt(k, d, 2u)); q += go * s; m += vec3f(learnt(k, d, 3u), learnt(k, d, 4u), learnt(k, d, 5u)) * s; if (about > 0u) { r += (distance(rest + go, g) - r0) * s; } }
    p += q; if (about > 0u) { p = g + (p - g) * r / max(distance(p, g), 1.0); } n = normalize(n + m) * 16384.0; }
  for (var k = start[i]; k < start[i + 1u]; k++) { let e = gives[k]; let w = weight((e[1] >> 16u) & 255u); if (abs(w) < 6.0) { continue; } p += vec3f(un16(e[0]), un16(e[1]).x) * w / 16384.0; n += vec3f(small(e[1], 24u), small(e[2], 0u), small(e[2], 8u)) * w / 1024.0; }
  let s = vec3f(f32(v.share & 1023u), f32((v.share >> 10u) & 1023u), f32((v.share >> 20u) & 1023u)) / 1024.0; let b = vec4u(v.bone & 255u, (v.bone >> 8u) & 255u, (v.bone >> 16u) & 255u, v.bone >> 24u) * 3u; let w0 = 1.0 - s.x - s.y - s.z;
  let r0 = bones[b.x] * w0 + bones[b.y] * s.x + bones[b.z] * s.y + bones[b.w] * s.z; let r1 = bones[b.x + 1u] * w0 + bones[b.y + 1u] * s.x + bones[b.z + 1u] * s.y + bones[b.w + 1u] * s.z; let r2 = bones[b.x + 2u] * w0 + bones[b.y + 2u] * s.x + bones[b.z + 2u] * s.y + bones[b.w + 2u] * s.z;
  let o = vec4f(p, 1.0); posed[i] = vec4f(dot(r0, o), dot(r1, o), dot(r2, o), bitcast<f32>(octa(vec3f(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n))))); }
`;
// ---- the skin about her shoulders drawn smooth (keel-swan's lib/supple) ----
// Where a corner of a sheet drawn smooth ends up is a sum over her bones whose terms never change (pack.py's `eased` works them out), so all of it takes one step here.
export const EASE = (ROWS) => COMMON + /* wgsl */`
struct Term { more: vec4f, u: vec4f, v: vec4f, u0: vec4f, v0: vec4f }    // for one bone: what to add to the place, two edges of the smooth sheet there, and the same two as it was
@group(0) @binding(0) var<storage, read> first: array<vec4u>;            // which corner of hers, where its terms begin, where what gives with other bones than its own, and where what gives to its edges
@group(0) @binding(1) var<storage, read> bone: array<u32>;
@group(0) @binding(2) var<storage, read> terms: array<Term>;
@group(0) @binding(3) var<storage, read> bones: array<vec4f>;
@group(0) @binding(4) var<storage, read_write> posed: array<vec4f>;
@group(0) @binding(5) var<uniform> by: array<vec4f, ${ROWS}>;
@group(0) @binding(6) var<storage, read> gives: array<vec2u>;
@group(0) @binding(7) var<storage, read> tilts: array<array<vec4u, 2>>;
@group(0) @binding(8) var<storage, read> V: array<Corner>;
@compute @workgroup_size(64) fn ease(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i + 1u >= arrayLength(&first)) { return; } let c = first[i].x; var more = vec3f(0.0); var u = vec3f(0.0); var v = vec3f(0.0); var u0 = vec3f(0.0); var v0 = vec3f(0.0);
  for (var k = first[i].y; k < first[i + 1u].y; k++) { let b = bone[k] * 3u; let m = mat3x4f(bones[b], bones[b + 1u], bones[b + 2u]); let t = terms[k]; more += t.more * m; u += t.u * m; v += t.v * m; u0 += t.u0 * m; v0 += t.v0 * m; }
  for (var k = first[i].z; k < first[i + 1u].z; k++) { let e = gives[k]; let g = (e.y >> 16u) & 255u; let w = by[g >> 2u][g & 3u]; if (abs(w) < 6.0) { continue; } let b = (e.y >> 24u) * 3u; more += vec4f(un16(e.x), un16(e.y).x, 0.0) * mat3x4f(bones[b], bones[b + 1u], bones[b + 2u]) * (w / 16384.0); }
  if (first[i].w < first[i + 1u].w) { var d = array<vec3f, 4>(); for (var k = first[i].w; k < first[i + 1u].w; k++) { let e = tilts[k]; let w = by[e[1].z >> 2u][e[1].z & 3u]; if (abs(w) < 6.0) { continue; } let m = un16(e[0].y); let o = un16(e[1].x); d[0] += vec3f(un16(e[0].x), m.x) * w; d[1] += vec3f(m.y, un16(e[0].z)) * w; d[2] += vec3f(un16(e[0].w), o.x) * w; d[3] += vec3f(o.y, un16(e[1].y)) * w; }
    let q = V[c]; let s = vec3f(f32(q.share & 1023u), f32((q.share >> 10u) & 1023u), f32((q.share >> 20u) & 1023u)) / 1024.0; let b = vec4u(q.bone & 255u, (q.bone >> 8u) & 255u, (q.bone >> 16u) & 255u, q.bone >> 24u) * 3u; let w0 = 1.0 - s.x - s.y - s.z; let m = mat3x4f(bones[b.x] * w0 + bones[b.y] * s.x + bones[b.z] * s.y + bones[b.w] * s.z, bones[b.x + 1u] * w0 + bones[b.y + 1u] * s.x + bones[b.z + 1u] * s.y + bones[b.w + 1u] * s.z, bones[b.x + 2u] * w0 + bones[b.y + 2u] * s.x + bones[b.z + 2u] * s.y + bones[b.w + 2u] * s.z);
    u += vec4f(d[0], 0.0) * m / 4194304.0; v += vec4f(d[1], 0.0) * m / 4194304.0; u0 += vec4f(d[2], 0.0) * m / 4194304.0; v0 += vec4f(d[3], 0.0) * m / 4194304.0; }
  let p = posed[c]; let is = cross(u, v); let out = cross(u0, v0); posed[c] = vec4f(p.xyz + more, bitcast<f32>(octa(un_octa(bitcast<u32>(p.w)) + is / max(length(is), 1e-20) - out / max(length(out), 1e-20)))); }
`;
// ---- the skirt (keel-swan's lib/tutu): the sheet drawn finer, then net and feathers hung from it ----
export const SKIRT = COMMON + /* wgsl */`
struct Put { net_at: u32, plume_at: u32, nets: u32, plumes: u32, per: f32, a: f32, b: f32, c: f32 }
@group(0) @binding(0) var<uniform> put_: Put;
@group(0) @binding(1) var<storage, read> x: array<f32>;                  // 576 places, then their speeds
@group(0) @binding(2) var<storage, read_write> f: array<vec4f>;          // the finer sheet: 17 rows of 384 places, then their slopes
@group(0) @binding(3) var<storage, read> net: array<vec4i>;
@group(0) @binding(4) var<storage, read> plume: array<vec4i>;
@group(0) @binding(5) var<storage, read_write> posed: array<vec4f>;
@group(0) @binding(6) var<storage, read> limbs: array<vec4f>;            // her twelve limbs, five to each: where it begins and how long it is; which way it goes and the most it is thick; then its thickness at nine places. Then her hips and her chest: middle and lowest, three ways with the highest, how many heights and the most it is wide; then how far the skin is, sixteen ways round at each height
// How far the skin of her hips or chest is from the middle at a height and a way, both in its own frame (keel-athletes' cloth_limbs, reach). The sixteen ways are equal steps along the sides of a square.
fn trunk_at(o: u32, i: u32) -> f32 { return limbs[o + 4u + i / 4u][i % 4u]; }
fn reach(o: u32, h: vec3f) -> f32 { let n = limbs[o + 2u].w; let v = clamp((h.y - limbs[o].w) * (n - 1.0) / (limbs[o + 1u].w - limbs[o].w), 0.0, n - 1.0); let k = min(u32(v), u32(n) - 2u); let m = max(max(abs(h.x), abs(h.z)), 1.0); var e = 0.0; if (h.x == m) { e = h.z / m + 1.0; } else if (h.z == m) { e = 3.0 - h.x / m; } else if (h.x == -m) { e = 5.0 - h.z / m; } else { e = 7.0 + h.x / m; }
  e = e * 2.0; let i = u32(max(e, 0.0)) & 15u; let j = (i + 1u) & 15u; let u = fract(e); let q = k * 16u; return mix(mix(trunk_at(o, q + i), trunk_at(o, q + j), u), mix(trunk_at(o, q + 16u + i), trunk_at(o, q + 16u + j), u), v - f32(k)); }
fn out_of(o: u32, p: vec3f, more: f32) -> vec3f { let e = p - limbs[o].xyz; let h = vec3f(dot(e, limbs[o + 1u].xyz), dot(e, limbs[o + 2u].xyz), dot(e, limbs[o + 3u].xyz)); if (h.y < limbs[o].w || h.y > limbs[o + 1u].w) { return p; } let far = length(h.xz); if (far > limbs[o + 3u].w + more || far < 16.0) { return p; }
  let by = reach(o, h) + more - far; if (by <= 0.0) { return p; } return p + (limbs[o + 1u].xyz * h.x + limbs[o + 3u].xyz * h.z) * (by / far); }
// What is in a limb is laid on its skin, "more" off it (keel-swan's lib/tutu). Three turns, since what one leg puts aside may be in the other.
fn laid(p0: vec3f, more: f32) -> vec3f { var p = p0; for (var turn = 0; turn < 3; turn++) { var still = true;
  for (var k = 0u; k < 12u; k++) { let a = limbs[k * 5u]; let d = limbs[k * 5u + 1u]; let e = p - a.xyz; let t = clamp(dot(e, d.xyz), 0.0, a.w); let c = e - d.xyz * t; let far = length(c); if (far >= d.w + more || far < 1.0) { continue; }
    let u = t * 8.0 / max(a.w, 1.0); let i = min(u32(u), 7u); let j = i + 1u; let by = mix(limbs[k * 5u + 2u + i / 4u][i % 4u], limbs[k * 5u + 2u + j / 4u][j % 4u], u - f32(i)) + more - far; if (by <= 0.0) { continue; } p += c * (by / far); p.y = max(p.y, 2.0 * put_.per); still = false; }
    if (turn < 2) { for (var o = 60u; o <= 88u; o += 28u) { let q = out_of(o, p, more + 3.0 * put_.per); if (any(q != p)) { p = vec3f(q.x, max(q.y, 2.0 * put_.per), q.z); still = false; } } }
    if (still) { break; } } return p; }
const A = 384; const R = 16; const G = 6528; const UNIT = 1.0 / 32000.0;
fn coarse(j: i32, a: i32, o: i32) -> vec3f { let k = (j * 64 + ((a + 128) % 64) + o) * 3; return vec3f(x[k], x[k + 1], x[k + 2]) / 128.0; }
fn row(j: i32, a: i32) -> vec3f { let r0 = j / 2; if (j % 2 == 0) { return coarse(r0, a, 0); } return (9.0 * (coarse(r0, a, 0) + coarse(r0 + 1, a, 0)) - coarse(max(r0 - 1, 0), a, 0) - coarse(min(r0 + 2, 8), a, 0)) / 16.0; }
@compute @workgroup_size(64) fn finer(@builtin(global_invocation_id) id: vec3u) { let k = i32(id.x); if (k >= G) { return; } let j = k / A; let i = k % A; let a = i / 6; let t = f32(i % 6) / 6.0; let t2 = t * t; let t3 = t2 * t;
  f[k] = vec4f(row(j, a - 1) * (-t3 + 2.0 * t2 - t) / 2.0 + row(j, a) * (3.0 * t3 - 5.0 * t2 + 2.0) / 2.0 + row(j, a + 1) * (-3.0 * t3 + 4.0 * t2 + t) / 2.0 + row(j, a + 2) * (t3 - t2) / 2.0, 0.0); }
@compute @workgroup_size(64) fn slopes(@builtin(global_invocation_id) id: vec3u) { let k = i32(id.x); if (k >= G) { return; } let j = k / A; let i = k % A;
  let e = f[min(j + 1, R) * A + i].xyz - f[max(j - 1, 0) * A + i].xyz; let w = f[j * A + (i + 1) % A].xyz - f[j * A + (i + A - 1) % A].xyz; f[G + k] = vec4f(normalize(cross(normalize(w), normalize(e))), 0.0); }
@compute @workgroup_size(64) fn hang(@builtin(global_invocation_id) id: vec3u) { let k = id.x; if (k >= put_.nets) { return; } let q = net[k]; let o = q.y * A + q.x; var p = f[o].xyz + f[G + o].xyz * f32(q.z); p.y = max(p.y, 2.0 * put_.per); var one = 0u; var end = 6528u; while (k >= end && one < 5u) { one++; end += (17u - one) * 384u; } p = laid(p, f32(9u - one) * put_.per); posed[put_.net_at + k] = vec4f(p * UNIT, 0.0); }
@compute @workgroup_size(64) fn net_slopes(@builtin(global_invocation_id) id: vec3u) { let k = i32(id.x); if (k >= i32(put_.nets)) { return; } let q = net[k]; let b = i32(put_.net_at) + k; var last = 0; if (k + A < i32(put_.nets) && net[k + A].y > q.y) { last = 1; }
  let up = posed[b + last * A].xyz - posed[b - min(q.y, 1) * A].xyz; let side = posed[b - q.x + (q.x + 1) % A].xyz - posed[b - q.x + (q.x + A - 1) % A].xyz; posed[b].w = bitcast<f32>(octa(cross(normalize(side), normalize(up)))); }
fn on_sheet(o: i32, j_: f32, a_: f32) -> vec3f { let j = clamp(j_, 0.0, 16384.0) / 1024.0; let a = a_ / 1024.0; let j0 = min(i32(j), R - 1); let af = floor(a); let a0 = (i32(af) + A * 4) % A; let a1 = (a0 + 1) % A; let u = j - f32(j0); let v = a - af; return mix(mix(f[o + j0 * A + a0].xyz, f[o + j0 * A + a1].xyz, v), mix(f[o + (j0 + 1) * A + a0].xyz, f[o + (j0 + 1) * A + a1].xyz, v), u); }
fn speed(j_: f32, a_: f32) -> vec3f { let j = clamp(j_ / 2.0, 0.0, 8192.0) / 1024.0; let a = a_ / 6144.0; let j0 = min(i32(j), 7); let af = floor(a); let a0 = i32(af) + 64; let u = j - f32(j0); let v = a - af; return mix(mix(coarse(j0, a0, 576), coarse(j0, a0 + 1, 576), v), mix(coarse(j0 + 1, a0, 576), coarse(j0 + 1, a0 + 1, 576), v), u); }
@compute @workgroup_size(64) fn plumes(@builtin(global_invocation_id) id: vec3u) { let k = id.x; if (k >= put_.plumes) { return; } let q = vec4f(plume[k * 3u]); let r = vec4f(plume[k * 3u + 1u]); let s = plume[k * 3u + 2u]; let p = put_.per; let j = q.x; let a = q.y;
  let at = on_sheet(0, j, a); let out_ = normalize(on_sheet(G, j, a)); let along = normalize(on_sheet(0, j + 500.0, a + q.z) - on_sheet(0, j - 500.0, a - q.z)); let side = normalize(cross(along, out_));
  let lag = dot(speed(j, a), out_) * 8.0; let up0 = q.w; let high = up0 + max((r.x - clamp(lag, -14.0 * p, 14.0 * p)) * r.y / 1024.0, 3.0 * p - up0);
  var c = at + out_ * high + side * r.z + out_ * max(r.w, 3.0 * p - high); c.y = max(c.y, 3.0 * p); c = laid(c, 12.0 * p); posed[put_.plume_at + k] = vec4f(c * UNIT, bitcast<f32>(octa(out_ + side * f32(s.x) / 1024.0))); }
`;
// ---- drawing ----
const SEEN = COMMON + /* wgsl */`
struct Lamp { at: vec3f, edge: f32, way: vec3f, full: f32, colour: vec3f, size: f32, map: i32, still: i32, shows: f32, reach: f32, eye: mat4x4f, still_eye: mat4x4f }
struct Frame { eye: mat4x4f, back: mat4x4f, stood: vec3f, stops: f32, size: vec2f, dot_: f32, seed: f32, glow: vec3f, haze: f32, mid: vec3f, round_: f32, head: mat4x4f, flags: vec4f, floor_: vec4f, lamps: array<Lamp, 18> }
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var<storage, read> V: array<Corner>;
@group(0) @binding(2) var<storage, read> posed: array<vec4f>;
@group(0) @binding(3) var near_map: texture_depth_2d_array;
@group(0) @binding(4) var still_map: texture_depth_2d_array;
@group(0) @binding(5) var thin_map: texture_2d_array<f32>;
@group(0) @binding(6) var even: sampler;
@group(0) @binding(7) var close: sampler_comparison;
@group(0) @binding(8) var cloth_tex: texture_2d<f32>;
@group(0) @binding(9) var boards_tex: texture_2d<f32>;
@group(0) @binding(10) var<storage, read> hair: array<array<u32, 3>>;
@group(0) @binding(11) var<storage, read> seg: array<vec2u>;
@group(0) @binding(12) var<storage, read> bounce: array<vec4f>;
@group(0) @binding(13) var<storage, read> of_bounce: array<array<u32, 3>>;
@group(0) @binding(14) var<storage, read> lit: array<vec4f>;             // the light on each corner of the net and the skirt's feathers, once for the whole picture
`;
export const LIGHT = /* wgsl */`
fn hash2(p: vec2f) -> f32 { var q = fract(vec3f(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
fn hash1(n: u32) -> f32 { var h = n * 747796405u + 2891336453u; h = ((h >> ((h >> 28u) + 4u)) ^ h) * 277803737u; return f32((h >> 22u) ^ h) / 4294967296.0; }
fn gauss_part(x: f32) -> f32 { let t = 1.0 / (1.0 + 0.3275911 * abs(x)); let y = 1.0 - (((1.061405429 * t - 1.453152027) * t + 1.421413741) * t * t + (-0.284496736 * t + 0.254829592) * t) * exp(-x * x); return 0.5 + 0.5 * sign(x) * y; }
const DOTS = 12;
fn vogel(i: i32, n: i32, turn: f32) -> vec2f { let r = sqrt((f32(i) + 0.5) / f32(n)); let a = f32(i) * 2.39996323 + turn; return r * vec2f(cos(a), sin(a)); }
// How much of a lamp a place sees past her and the hangings. A lamp has breadth, so the edge of a shadow is as soft as what throws it is far off.
fn sees(l: i32, p0: vec3f, n: vec3f, turn: f32, dots: i32) -> f32 {
  let L = F.lamps[l]; var lit = 1.0;
  if (L.still >= 0) { let q = L.still_eye * vec4f(p0 + n * 0.03, 1.0); let c = q.xyz / q.w; if (q.w > 0.0 && all(abs(c.xy) < vec2f(1.0))) { let uv = c.xy * vec2f(0.5, -0.5) + 0.5; let wide = L.size * L.reach; let d = q.w; var far_ = 0.0; var hits = 0.0;
      for (var i = 0; i < 8; i++) { let z = textureLoad(still_map, vec2i(clamp(uv + vogel(i, 8, turn) * wide / 2.5, vec2f(0.0), vec2f(0.9999)) * 2048.0), L.still, 0); let e = 9.0 / (30.0 - z * 29.7); if (e < d - 0.05) { far_ += e; hits += 1.0; } }
      if (hits > 0.0) { let e = far_ / hits; let r = max(wide * (d - e) / (e * d), 0.0006); lit = 0.0; for (var i = 0; i < 10; i++) { lit += textureSampleCompareLevel(still_map, close, uv + vogel(i, 10, turn) * r, L.still, c.z - 0.0004) * 0.1; } if (lit <= 0.0) { return 0.0; } } } }
  if (L.map < 0) { return lit; }
  let far = distance(L.at, F.mid); let texel = 2.0 * F.round_ / F.flags.x; let q = L.eye * vec4f(p0 + n * texel * 1.2, 1.0); if (q.w <= 0.0) { return lit; } let c = q.xyz / q.w; if (any(abs(c.xy) >= vec2f(0.995))) { return lit; }
  let uv = c.xy * vec2f(0.5, -0.5) + 0.5; let d = distance(p0, L.at); let zed = min(c.z, 0.9999); let slack = texel * 0.9 / (2.0 * F.round_); let widest = L.size * min(2.2 * F.round_, max(d - far + F.round_, 0.02)) / (far - F.round_) / (2.0 * F.round_);
  // what stands between, and how far off
  var sum = 0.0; var hits = 0.0; let look = max(widest, 1.5 * texel / (2.0 * F.round_)); for (var i = 0; i < 6; i++) { let s = textureLoad(near_map, vec2i((uv + vogel(i, 6, turn) * look) * F.flags.x), L.map, 0); if (s < zed - slack) { sum += s; hits += 1.0; } }
  if (hits > 0.0) { let gap = max(zed - sum / hits, 0.0) * 2.0 * F.round_ + max(d - far - F.round_, 0.0); let wide = max(L.size * gap / max(d - gap, 0.5) / (2.0 * F.round_) * far / d, 0.9 * texel / (2.0 * F.round_)); var s = 0.0; for (var i = 0; i < dots; i++) { let o = vogel(i, dots, turn); s += textureSampleCompareLevel(near_map, close, uv + o * wide, L.map, zed - slack * (1.0 + length(o) * wide * F.flags.x * 0.35)); } lit *= s / f32(dots); }
  if (lit > 0.0 && F.flags.w > 0.5) { let m = textureSampleLevel(thin_map, even, uv, L.map, 0.0); if (m.x > 0.001) { let mean = m.y / m.x; let wide = sqrt(max(m.z / m.x - mean * mean, 0.00002)); let z = (d - far) / F.round_; lit *= exp(-m.x * gauss_part((z - mean - 0.004) / wide * 0.7071)); } }
  return lit; }
fn softened(k: Look, s: f32) -> f32 { return select(s, 0.28 + 0.72 * s, k.through > 0.25); }
struct Look { colour: vec3f, rough: f32, shine: f32, sheen: f32, through: f32, thread: f32 }
struct Shed { broad: vec3f, gleam: vec3f }
// One lamp's light at a place, before anything stands in its way.
fn beam(l: i32, p: vec3f) -> vec4f { let L = F.lamps[l]; let to = L.at - p; let d = length(to); let c = -dot(to, L.way) / d; if (c <= L.edge) { return vec4f(to / d, 0.0); } var e = clamp((c - L.edge) / (L.full - L.edge), 0.0, 1.0); e = e * e * (3.0 - 2.0 * e); return vec4f(to / d, e * 100.0 / (d * d)); }
fn shine_on(k: Look, p: vec3f, n: vec3f, g: vec3f, thread: vec3f, turn: f32, flesh: bool, dots: i32) -> Shed {
  let v = normalize(F.stood - p); var o: Shed; let nv = max(dot(n, v), 0.0122); let graze = 1.0 - nv; let q5 = graze * graze * graze * graze * graze; let fr = k.shine + (1.0 - k.shine) * q5 * (1.0 - 0.8 * k.rough); let al = max(k.rough * k.rough, 0.02);
  for (var l = 0; l < 18; l++) { let b = beam(l, p); if (b.w <= 0.0) { continue; } let w = b.xyz; var nl = dot(n, w); let gl = dot(g, w); var skip = nl <= 0.0; if (flesh && nl > -0.171 && nl < 0.5) { nl = (nl + 0.171) * 0.5 / 0.671; skip = false; }
    let light = F.lamps[l].colour * b.w;
    if (k.through > 0.0 && gl < 0.0) { let s = softened(k, sees(l, p, -g, turn, dots)); o.broad += light * (-gl * k.through * s); continue; } if (skip) { continue; }
    let s = softened(k, sees(l, p, g, turn, dots)); if (s <= 0.0) { continue; } let a = light * s; o.broad += a * ((1.0 - fr) * nl + k.sheen * q5 * nl);
    let h = normalize(w + v); let nh = dot(n, h); if (nh > 0.0) { let a2 = max(al * al, 0.0005); var dd = 0.0; if (k.thread > 0.0) { var ht = dot(thread, h); ht = ht * ht; let broad = k.thread * k.thread; let hb = max(1.0 - nh * nh - ht, 0.0); let dn = nh * nh + hb / max(broad * broad, 0.0005) + ht / a2; dd = 0.3183 / max(al * broad, 0.001) / max(dn * dn, 0.0001); } else { let den = 1.0 - nh * nh * (1.0 - a2); dd = a2 * 0.3183 / (den * den); }
      o.gleam += a * (min(dd * fr / max(4.0 * (nv + (1.0 - nv) * al / 2.0), 0.1465), 7.3) * nl); } }
  return o; }
fn hair_lit(colour: vec3f, p: vec3f, t: vec3f, turn: f32, dots: i32) -> vec3f { let v = normalize(F.stood - p); let n = normalize(v - t * dot(t, v)); var o = colour * F.glow; let tv = dot(t, v); let sv = sqrt(max(1.0 - tv * tv, 0.0));
  for (var l = 0; l < 18; l++) { let b = beam(l, p); if (b.w <= 0.0) { continue; } let tl = dot(t, b.xyz); let sl = sqrt(max(1.0 - tl * tl, 0.0)); let wrap = clamp((dot(n, b.xyz) + 0.55) / 1.55, 0.0, 1.0); if (wrap <= 0.0) { continue; } let s = sees(l, p, n, turn, dots); if (s <= 0.0) { continue; }
    let g1 = pow(max(sl * sv - tl * (tv - 0.067), 0.0), 64.0); let g2 = pow(max(sl * sv - tl * (tv + 0.0916), 0.0), 8.0); o += F.lamps[l].colour * (b.w * s * wrap) * (colour * (sl * 0.8125) + g1 * 0.046 + colour * (g2 * 0.33 * 1.575)); } return o; }
fn un_colour(c: u32) -> vec3f { let s = vec3f(f32(c & 2047u) / 2047.0, f32((c >> 11u) & 2047u) / 2047.0, f32(c >> 22u) / 1023.0); return s * s; }
fn un_look(r: u32) -> vec4f { let s = f32((r >> 8u) & 255u) / 255.0; return vec4f(f32(r & 255u) / 255.0, s * s, f32((r >> 16u) & 255u) / 255.0 * 0.31738, f32(r >> 24u) / 255.0); }
// Which way it faces whoever looks. Thin stuff is seen from both sides; skin and cloth over her only from without.
fn facing(n0: vec3f, p: vec3f, thin: bool) -> vec3f { let v = normalize(F.stood - p); var n = normalize(n0); if (thin && dot(n, v) < 0.0) { n = -n; } let look = dot(n, v); if (look < 0.0244) { n = normalize(n + v * (0.028 - look)); } return n; }
`;
export const DRAW = SEEN + LIGHT + /* wgsl */`
struct Out { @builtin(position) at: vec4f, @location(0) @interpolate(perspective, centroid) p: vec3f, @location(1) @interpolate(perspective, centroid) n: vec3f, @location(2) @interpolate(perspective, centroid) colour: vec3f, @location(3) @interpolate(perspective, centroid) look: vec4f, @location(4) @interpolate(perspective, centroid) grain: vec3f, @location(5) @interpolate(perspective, centroid) thread: vec3f, @location(6) @interpolate(flat, either) kind: u32, @location(7) @interpolate(perspective, centroid) bounce: vec3f, @location(8) @interpolate(perspective, centroid) rest: vec3f }
@vertex fn stand(@builtin(vertex_index) i: u32) -> Out { let v = V[i]; let q = posed[i]; var o: Out; o.p = q.xyz; o.n = un_octa(bitcast<u32>(q.w)); o.at = F.eye * vec4f(q.xyz, 1.0); o.colour = un_colour(v.colour); o.look = un_look(v.look); let k = (v.b >> 16u) & 255u; o.kind = k; let a = un16(v.a); o.rest = vec3f(a.x, a.y, un16(v.b).x);
  if (k == 2u) { let g = un16(v.grain & 0x7FFF7FFFu) - 1024.0; o.grain = vec3f(g, f32(v.grain >> 31u)); } else if (k == 3u) { o.grain = vec3f(f32(v.grain & 1023u), f32((v.grain >> 10u) & 2047u) - 1000.0, f32(v.grain >> 21u)); } else if (k == 5u) { o.grain = vec3f(f32(v.grain & 65535u), f32(v.grain >> 16u), 0.0); } else if (k == 8u) { o.grain = vec3f(f32(v.grain) / 1000.0, 0.0, 0.0); } else if (k == 1u) { o.grain = vec3f(un16(v.grain), 0.0); }
  if (k == 6u) { o.thread = un_octa(v.grain); } let b = of_bounce[i]; let w = unpack4x8unorm(b[2]); o.bounce = bounce[b[0] & 65535u].xyz * w.x + bounce[b[0] >> 16u].xyz * w.y + bounce[b[1] & 65535u].xyz * w.z + bounce[b[1] >> 16u].xyz * w.w; if (i >= u32(F.flags.z)) { o.colour = lit[i - u32(F.flags.z)].xyz; if (k == 3u) { o.kind = 9u; } } return o; }
struct Seen { @location(0) other: vec4f, @location(1) flesh: vec4f, @location(2) skin: vec4f }
struct Seen_part { @location(0) other: vec4f, @location(1) flesh: vec4f, @location(2) skin: vec4f, @builtin(sample_mask) mask: u32 }
fn some_of(w: f32, r: f32) -> u32 { let many = u32(w * 4.0 + r); let turn = u32(r * 4.0) & 3u; let m = (1u << many) - 1u; return ((m << turn) | (m >> (4u - turn))) & 15u; }
fn cell(x: f32, y: f32) -> f32 { let i = floor(vec2f(x, y)); let f = fract(vec2f(x, y)); let u = f * f * (3.0 - 2.0 * f); return mix(mix(hash2(i), hash2(i + vec2f(1.0, 0.0)), u.x), mix(hash2(i + vec2f(0.0, 1.0)), hash2(i + vec2f(1.0, 1.0)), u.x), u.y); }
fn feather_covers(g: vec3f) -> f32 { let across = abs(g.y); let own = u32(g.z); let split = cell(g.x * 9.0 / 260.0 + across * 5.0 / 260.0 + g.z * 11.5, g.z * 3.5 + 40.0); let edge = 520.0 + split * 430.0; var w = 1.0; if (across > edge) { w = 1.0 - (across - edge) / 256.0; }
  for (var n = 0u; n < 3u; n++) { let cut = 260.0 + hash1(own * 7u + n) * 760.0; let off = abs(g.x - across * 0.19 - cut); if ((g.y < 0.0) == (hash1(own * 13u + n + 90u) > 0.5) && across > 200.0 && off < across * 0.013) { w = 0.06; } } if (g.x < 260.0) { w *= (420.0 + g.x * 2.32) / 1024.0; } if (g.x > 930.0) { w *= max(1.0 - (g.x - 930.0) / 128.0, 0.0); } return clamp(w, 0.06, 1.0); }
fn eye_look(g: vec3f) -> Look { var k: Look; k.rough = 0.23; k.shine = 0.0427; var r = length(g.xy); if (g.z > 0.5) { r = 1000.0; } let iris = 198.0; let c = EYES_;
  if (r > iris) { k.colour = mix(vec3f(1190.0, 1080.0, 990.0), vec3f(1230.0, 760.0, 640.0), clamp((r - iris - 60.0) * 0.003, 0.0, 0.5)); k.colour = mix(k.colour, vec3f(700.0, 650.0, 650.0), clamp((iris + 26.0 - r) * 0.03, 0.0, 0.7)) / 4096.0; }
  else if (r > 56.0) { let a = atan2(g.y, g.x); let v = (hash1(u32(a * 40.0 + 200.0)) * 0.34 + hash1(u32(a * 17.0 + 700.0)) * 0.1 + 0.45 + (r - 56.0) * 0.002) * 1.25; k.colour = c * v; let grey = dot(k.colour, vec3f(1.0 / 3.0)); k.colour = mix(k.colour, vec3f(grey), 0.12) * 0.64 * (1.0 - clamp((r - iris + 44.0) * 0.02, 0.0, 0.64)); } else { k.colour = vec3f(0.005); }
  if (r > iris) { k.colour *= vec3f(1.523, 1.562, 1.602); } else if (r > 56.0) { k.colour *= vec3f(1.465, 1.416, 1.367); }       // keel-swan's moist_eye
  k.colour *= 1.0 - clamp((g.y - 30.0) * 0.004, 0.0, 0.48); return k; }
// Lips, and the black round her eyes (keel-swan's lib/limelight, rouged and blacked).
fn painted_face(k0: Look, g: vec2f) -> Look { var k = k0; let red = select(0.0, clamp(g.x * 1.3 - 200.0, 0.0, 1000.0) / 1000.0, g.x > 0.0); k.colour = mix(k.colour, vec3f(1560.0, 520.0, 520.0) / 4096.0, red * 0.62); k.rough -= red * 0.09; if (g.y > 1000.0) { k.colour = mix(k.colour, vec3f(60.0, 46.0, 44.0) / 4096.0, clamp((g.y - 1000.0) * 0.0013, 0.0, 0.94)); k.rough = 0.52; } return k; }
fn worn(i: Out) -> Look { var k: Look; k.colour = i.colour; k.rough = i.look.x; k.shine = i.look.y; k.sheen = i.look.z; k.through = i.look.w; if (i.kind == 1u) { k.through = 0.0; k = painted_face(k, i.grain.xy); }
  let fine = max(length(fwidth(i.rest)), 1.0); let one = max(fwidth(i.grain.x), 1.0);
  if (i.kind == 4u) { let near = clamp((24.0 - fine) / 12.0, 0.0, 1.0); let q = i.rest; if (near > 0.0) { let u = fract((q.x + q.z + q.y * 2.0) / 26.0); let w = fract(q.y / 30.0); if (u < 0.346 || w < 0.267) { k.colour *= 1.0 - 0.07 * near; } } }
  if (i.kind == 5u) { let s = abs(fract((i.grain.x + 2048.0) / 4096.0) * 4096.0 - 2048.0); let sewn = select(clamp((34.0 - s) / one + 0.5, 0.0, 1.0) * min(68.0 / one, 1.0), 0.0, one > 1500.0); if (s < 230.0) { k.colour *= 1.04 - (230.0 - s) / 6000.0; } k.colour *= 1.0 - 0.3 * sewn; }
  if (i.kind == 6u) { k.thread = 0.52; } return k; }
fn seen_as(i: Out, k0: Look) -> Seen { let n = facing(i.n, i.p, i.kind == 3u); let turn = hash2(i.at.xy + F.seed) * 6.2832; var k = k0; if (i.kind == 2u) { k = eye_look(i.grain); } var o: Seen;
  if (i.kind == 7u) { o.other = vec4f(hair_lit(k.colour, i.p, normalize(i.n), turn, 6), 1.0); return o; }
  let t = normalize(i.thread + vec3f(1e-6)); let s = shine_on(k, i.p, n, n, t, turn, i.kind == 1u, DOTS); let broad = min(max(s.broad + F.glow + i.bounce, vec3f(0.0)), vec3f(60000.0)); let gleam = min(max(s.gleam, vec3f(0.0)), vec3f(30000.0)); k.colour = max(k.colour, vec3f(0.0));
  if (i.kind == 1u) { o.other = vec4f(gleam, 1.0); o.flesh = vec4f(broad, 1.0); o.skin = vec4f(k.colour, 1.0); } else { o.other = vec4f(broad * k.colour + gleam, 1.0); } return o; }
@fragment fn her(i: Out) -> Seen { return seen_as(i, worn(i)); }
fn barbs(i: Out) -> f32 { let fine = max(length(fwidth(i.rest)), 1.0); if (fine >= 40.0) { return 0.0; } let b = fract((i.grain.x * 10.0 - abs(i.grain.y) * 1.9 + 4000.0) / 130.0) * 130.0; return (abs(b - 65.0) - 32.0) * 4.0 / 4096.0 * clamp((40.0 - fine) / 20.0, 0.0, 1.0); }
// Feathers, whose edges leave some of a dot open. Those of the skirt have been lit corner by corner.
@fragment fn airy(i: Out) -> Seen_part { let line = barbs(i); var o: Seen_part; o.mask = some_of(feather_covers(i.grain), hash2(i.at.yx + F.seed * 3.7)); if (o.mask == 0u) { discard; } if (i.kind == 9u) { o.other = vec4f(i.colour * (1.0 + line / 0.834), 1.0); return o; } o.other = seen_as(i, Look(i.colour + line, i.look.x, i.look.y, i.look.z, i.look.w, 0.0)).other; return o; }
// Net: so thin that most of the light goes by it. All its layers are added up, and how much each lets by multiplied.
struct Veil { @location(0) sum: vec4f, @location(1) left_: f32 }
@fragment fn veil(i: Out) -> Veil { let v = normalize(F.stood - i.p); let w = min(i.grain.x / max(abs(dot(normalize(i.n), v)), 0.254), 1.0); let c = i.colour;
  let near = pow(max(1.0 - (distance(i.p, F.stood) - distance(F.mid, F.stood) + F.round_) / (2.0 * F.round_), 0.01), 3.0) + 0.0005; var o: Veil; o.sum = vec4f(c, 1.0) * w * near; o.left_ = w; return o; }
// Hair, each a ribbon that faces whoever looks.
struct Strand { @builtin(position) at: vec4f, @location(0) p: vec3f, @location(1) t: vec3f, @location(2) colour: vec3f, @location(3) @interpolate(flat, either) thick: f32, @location(4) @interpolate(flat, either) own: u32 }
fn hair_at(i: u32) -> vec3f { let h = hair[i]; return (F.head * vec4f(vec3f(un16(h[0]), un16(h[1]).x) / 4.0, 1.0)).xyz; }
@vertex fn strand(@builtin(vertex_index) vi: u32) -> Strand { let s = seg[vi / 6u]; let c = vi % 6u; let far = c == 1u || c == 2u || c == 4u; let left_ = c == 0u || c == 1u || c == 3u; let k = select(s.x, s.y, far); let a = hair_at(s.x); let b = hair_at(s.y); let p = select(a, b, far); var o: Strand; let t = normalize(b - a); let v = normalize(F.stood - p); let side = normalize(cross(t, v)); let wide = f32((hair[k][1] >> 16u) & 32767u) / 16.0 / 32000.0 * F.flags.y; let dot_ = distance(p, F.stood) * F.dot_; let w = max(wide, dot_ * 0.75);
  o.p = p + side * select(-0.5, 0.5, left_) * w; o.thick = min(wide / w, 1.0); o.at = F.eye * vec4f(o.p, 1.0); o.t = t; o.colour = un_colour(hair[k][2]); o.own = s.x; return o; }
struct Threads { @location(0) other: vec4f, @location(1) flesh: vec4f, @location(2) skin: vec4f, @builtin(sample_mask) mask: u32 }
@fragment fn threads(i: Strand) -> Threads { var o: Threads; let r = hash1(i.own * 31u + u32(i.at.x) * 7u + u32(i.at.y) * 131u + u32(F.seed * 977.0)); o.mask = some_of(i.thick, r); if (o.mask == 0u) { discard; } o.other = vec4f(hair_lit(i.colour, i.p, normalize(i.t), hash2(i.at.xy + F.seed) * 6.2832, 5), 1.0); return o; }
// The stage.
struct Set { @builtin(position) at: vec4f, @location(0) p: vec3f, @location(1) n: vec3f, @location(2) colour: vec3f, @location(3) look: vec4f, @location(4) @interpolate(flat, either) matter: u32 }
@vertex fn set_v(@location(0) p: vec3f, @location(1) n: u32, @location(2) c: u32, @location(3) r: u32, @location(4) m: u32) -> Set { var o: Set; o.p = p / 32000.0; o.at = F.eye * vec4f(o.p, 1.0); o.n = un_octa(n); o.colour = un_colour(c); o.look = un_look(r); o.matter = m; return o; }
fn painted(i: Set) -> vec3f { if (i.matter == 41u) { let c = textureSampleLevel(cloth_tex, even, vec2f((i.p.x + 8.5) / 17.0, 1.0 - i.p.y / 10.5), 0.0).xyz; return c * c; } return i.colour; }
// The light on the stage changes slowly from dot to dot, so it is worked out at half the size, without the paint, and the paint laid over it at full size. Reeds are too thin for that.
struct Shed_ { @location(0) broad: vec4f, @location(1) gleam: vec4f }
@fragment fn set_light(i: Set) -> Shed_ { if (i.matter == 47u) { discard; } let v = normalize(F.stood - i.p); var n = normalize(i.n); if (dot(n, v) < 0.0) { n = -n; } let k = Look(vec3f(1.0), i.look.x, i.look.y, i.look.z, i.look.w, 0.0); let s = shine_on(k, i.p, n, n, vec3f(1.0, 0.0, 0.0), hash2(i.at.xy + F.seed) * 6.2832, false, 8); return Shed_(vec4f(s.broad, 1.0), vec4f(s.gleam, 1.0)); }
@fragment fn floor_light(i: Set) -> Shed_ { let turn = hash2(i.at.xy + F.seed) * 6.2832; let m = vec2f(cell(i.p.x * 533.0, i.p.z * 533.0), cell(i.p.z * 533.0 + 99.0, i.p.x * 533.0)) - 0.5; let n = normalize(vec3f(m.x * 0.0055, 1.0, m.y * 0.0055)); let k = Look(vec3f(1.0), 0.43, 0.0342, 0.0, 0.0, 0.0); let s = shine_on(k, i.p, n, vec3f(0.0, 1.0, 0.0), vec3f(1.0, 0.0, 0.0), turn, false, DOTS); return Shed_(vec4f(s.broad, 1.0), vec4f(s.gleam, 1.0)); }
@group(1) @binding(1) var half_broad: texture_2d<f32>;
@group(1) @binding(2) var half_gleam: texture_2d<f32>;
fn set_lit(i: Set) -> vec3f { let v = normalize(F.stood - i.p); var n = normalize(i.n); if (dot(n, v) < 0.0) { n = -n; } var k = Look(i.colour, i.look.x, i.look.y, i.look.z, i.look.w, 0.0); k.colour = painted(i); let s = shine_on(k, i.p, n, n, vec3f(1.0, 0.0, 0.0), hash2(i.at.xy + F.seed) * 6.2832, false, 8); return (s.broad + F.glow) * k.colour + s.gleam; }
@fragment fn set_f(i: Set) -> Seen { var o: Seen; if (i.matter == 47u) { o.other = vec4f(set_lit(i), 1.0); return o; } let at = i.at.xy / F.size; let b = textureSampleLevel(half_broad, even, at, 0.0); let g = textureSampleLevel(half_gleam, even, at, 0.0).xyz; o.other = vec4f((b.xyz + F.glow) * painted(i) + g, 1.0); return o; }
@group(1) @binding(0) var mirror: texture_2d<f32>;
@vertex fn floor_v(@builtin(vertex_index) i: u32) -> Set { let c = array<vec2f, 6>(vec2f(-30.0, -12.0), vec2f(30.0, -12.0), vec2f(-30.0, 1.5), vec2f(-30.0, 1.5), vec2f(30.0, -12.0), vec2f(30.0, 1.5))[i]; var o: Set; o.p = vec3f(c.x, 0.0, c.y); o.at = F.eye * vec4f(o.p, 1.0); o.n = vec3f(0.0, 1.0, 0.0); return o; }
@fragment fn floor_f(i: Set) -> Seen { let uv = vec2f((i.p.x + 9.0) / 18.0, (i.p.z + 11.0) / 12.5); let g = fwidth(uv) * vec2f(4096.0, 2816.0); let c = textureSampleLevel(boards_tex, even, uv, clamp(log2(max(g.x, g.y) * 0.6), 0.0, 8.0)).xyz; let k = Look(c * c * 0.25, 0.43, 0.0342, 0.0, 0.0, 0.0); let half_ = i.at.xy / F.size; let broad = textureSampleLevel(half_broad, even, half_, 0.0).xyz; let gleam = textureSampleLevel(half_gleam, even, half_, 0.0).xyz;
  let v = normalize(F.stood - i.p); let gr = 1.0 - max(v.y, 0.0); let q5 = gr * gr * gr * gr * gr; let fr = k.shine + (1.0 - k.shine) * q5 * (1.0 - 0.8 * k.rough); var o: Seen;
  // What stands on it seen in it, blurred the more the higher it is.
  let at = i.at.xy / F.size; let low = textureSampleLevel(mirror, even, at, 4.0); let up = low.w; let wide = up * 0.13 / max(distance(F.stood, i.p) + up, 0.5) / F.dot_ * 0.5; let seen = textureSampleLevel(mirror, even, at, clamp(log2(max(wide, 1.0)), 0.0, 6.0)).xyz;
  o.other = vec4f((broad + F.glow) * k.colour + gleam + seen * fr, 1.0); return o; }
// The same, seen in the floor: plainly lit, since it is only ever seen blurred. How high each place is goes along.
@fragment fn her_low(i: Out) -> @location(0) vec4f { if (i.p.y < 0.0) { discard; } let v = normalize(F.stood - i.p); var n = normalize(i.n); if (dot(n, v) < 0.0) { n = -n; } if (i.kind == 8u && hash2(i.at.xy + f32(i.at.z) * 999.0) > i.grain.x * 1.6) { discard; } if (i.kind >= 8u) { return vec4f(i.colour, i.p.y); } var k = Look(i.colour, i.look.x, i.look.y, i.look.z, i.look.w, 0.0); if (i.kind == 1u) { k = painted_face(k, i.grain.xy); } let s = shine_on(k, i.p, n, n, vec3f(1.0, 0.0, 0.0), 0.0, i.kind == 1u, 3); return vec4f((s.broad + F.glow + i.bounce) * k.colour + s.gleam, i.p.y); }
@fragment fn set_low(i: Set) -> @location(0) vec4f { return vec4f(set_lit(i), i.p.y); }
// Shadows.
struct Cast { @builtin(position) at: vec4f, @location(0) grain: vec3f, @location(1) @interpolate(flat, either) kind: u32, @location(2) n: vec3f, @location(3) p: vec3f, @location(4) @interpolate(flat, either) which: u32 }
@vertex fn thrown(@builtin(vertex_index) i: u32, @builtin(instance_index) l: u32) -> Cast { let q = posed[i]; let v = V[i]; var o: Cast; o.at = F.lamps[l].eye * vec4f(q.xyz, 1.0); o.kind = (v.b >> 16u) & 255u; o.p = q.xyz; o.which = l; o.n = un_octa(bitcast<u32>(q.w)); if (o.kind == 3u) { o.grain = vec3f(f32(v.grain & 1023u), f32((v.grain >> 10u) & 2047u) - 1000.0, f32(v.grain >> 21u)); } if (o.kind == 8u) { o.grain = vec3f(f32(v.grain) / 1000.0, 0.0, 0.0); } return o; }
@fragment fn cast_f(i: Cast) { if (i.kind == 3u && feather_covers(i.grain) < 0.5) { discard; } }
@fragment fn cast_thin(i: Cast) -> @location(0) vec4f { let L = F.lamps[i.which]; let to = normalize(L.at - i.p); let w = min(i.grain.x / max(abs(dot(normalize(i.n), to)), 0.254), 0.96); let t = -log(1.0 - w); if (i.at.z > textureLoad(near_map, vec2i(i.at.xy * 2.0), L.map, 0) + 0.004) { discard; } let z = (distance(i.p, L.at) - distance(L.at, F.mid)) / F.round_; return vec4f(t, t * z, t * z * z, 1.0); }
@vertex fn cast_still(@location(0) p: vec3f, @builtin(instance_index) l: u32) -> @builtin(position) vec4f { return F.lamps[l].still_eye * vec4f(p / 32000.0, 1.0); }
@vertex fn cast_hair(@builtin(vertex_index) vi: u32, @builtin(instance_index) l: u32) -> @builtin(position) vec4f { let s = seg[vi / 6u]; let c = vi % 6u; let far = c == 1u || c == 2u || c == 4u; let left_ = c == 0u || c == 1u || c == 3u; let a = hair_at(s.x); let b = hair_at(s.y); let p = select(a, b, far); let side = normalize(cross(b - a, F.lamps[l].at - p)); return F.lamps[l].eye * vec4f(p + side * select(-1.0, 1.0, left_) * F.floor_.w, 1.0); }
`;
// ---- after ----
const WHOLE = /* wgsl */`@vertex fn whole(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4.0 - 1.0, f32(i >> 1u) * 4.0 - 1.0, 0.0, 1.0); }
`;
export const HAZE = SEEN + LIGHT + WHOLE + /* wgsl */`
@group(1) @binding(0) var deep: texture_depth_multisampled_2d;
// The haze in the air shows where the beams go.
@fragment fn haze(@builtin(position) at: vec4f) -> @location(0) vec4f { let size = vec2f(textureDimensions(deep)); let uv = at.xy * 4.0 / size; let z = textureLoad(deep, vec2i(min(at.xy * 4.0, size - 1.0)), 0); let q = F.back * vec4f(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0, z, 1.0); let end = q.xyz / q.w; let ray = end - F.stood; let far = min(length(ray), 37.5); let d = normalize(ray); var sum = vec3f(0.0); let n = 20; let j = fract(52.9829189 * fract(dot(at.xy, vec2f(0.06711056, 0.00583715))) + F.seed * 0.618);
  for (var i = 0; i < n; i++) { let p = F.stood + d * far * (f32(i) + j) / f32(n); for (var l = 0; l < 4; l++) { if (F.lamps[l].shows < 0.5) { continue; } let b = beam(l, p); if (b.w <= 0.0) { continue; } let fwd = -dot(b.xyz, d); let phase = (900.0 - min(fwd, 0.0) * 1400.0 - max(fwd, 0.0) * 200.0) / 1024.0; sum += F.lamps[l].colour * (b.w * phase * sees_plain(l, p)); } }
  return vec4f(sum * far * 32000.0 / 256.0 * F.haze / 1024.0 / 4096.0 / f32(n), distance(end, F.stood)); }
fn sees_plain(l: i32, p: vec3f) -> f32 { let L = F.lamps[l]; if (L.still >= 0) { let q = L.still_eye * vec4f(p, 1.0); let c = q.xyz / q.w; if (q.w > 0.0 && all(abs(c.xy) < vec2f(1.0)) && textureSampleCompareLevel(still_map, close, c.xy * vec2f(0.5, -0.5) + 0.5, L.still, c.z) < 0.5) { return 0.0; } } if (L.map >= 0) { let q = L.eye * vec4f(p, 1.0); let c = q.xyz / q.w; if (q.w > 0.0 && all(abs(c.xy) < vec2f(0.99))) { return textureSampleCompareLevel(near_map, close, c.xy * vec2f(0.5, -0.5) + 0.5, L.map, min(c.z, 0.9999)); } } return 1.0; }
`;
// ---- the light that comes to one part of her from another ----
export const BOUNCE = SEEN.replace('@group(0) @binding(12) var<storage, read> bounce: array<vec4f>;', '') + LIGHT + /* wgsl */`
struct Spot { area: f32, r: f32, g: f32, b: f32, who: u32, below: u32, flip: u32, through: f32 }
struct Placed { at: vec3f, area: f32, n: vec3f, below: f32, sends: vec4f }
@group(1) @binding(0) var<storage, read> spots: array<Spot>;
@group(1) @binding(1) var<storage, read_write> placed: array<Placed>;
@group(1) @binding(2) var<storage, read_write> got: array<vec4f>;
@compute @workgroup_size(64) fn first_light(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= arrayLength(&spots)) { return; } let s = spots[i]; let q = posed[s.who]; var n = un_octa(bitcast<u32>(q.w)); if (s.flip == 1u) { n = -n; } var e = F.glow; let turn = f32(i) * 2.4;
  for (var l = 0; l < 18; l++) { let b = beam(l, q.xyz); if (b.w <= 0.0) { continue; } let nl = dot(n, b.xyz); if (nl <= 0.0) { if (s.through > 0.0) { e += F.lamps[l].colour * (b.w * -nl * s.through * sees(l, q.xyz, -n, turn, 4)); } continue; } e += F.lamps[l].colour * (b.w * nl * sees(l, q.xyz, n, turn, 4)); }
  placed[i] = Placed(q.xyz, s.area, n, f32(s.below), vec4f(e * vec3f(s.r, s.g, s.b), 0.0)); got[i] = vec4f(0.0); }
@compute @workgroup_size(64) fn pass_on(@builtin(global_invocation_id) id: vec3u) { let i = id.x; let many = arrayLength(&spots); if (i >= many) { return; } let me = placed[i]; var sum = vec3f(0.0); var hidden = 0.0;
  for (var j = 0u; j < many; j++) { let o = placed[j]; if (o.below != me.below || j == i) { continue; } let v = o.at - me.at; let d2 = dot(v, v); let c = dot(me.n, v); if (c <= 0.0) { continue; } let k = -dot(o.n, v); if (k <= 0.0) { continue; } let f = c * k * o.area / (d2 * (3.14159 * d2 + o.area) + 1e-9); sum += o.sends.xyz * f; hidden += f; }
  // Where the parts about it more than fill what it sees, they hide each other.
  if (hidden > 1.0) { sum /= hidden; hidden = 1.0; } let floor_ = F.floor_.xyz * (0.5 - 0.5 * me.n.y); got[i] = vec4f(sum + (F.glow / 3.0 + floor_) * (1.0 - hidden), hidden); }
@compute @workgroup_size(64) fn again(@builtin(global_invocation_id) id: vec3u) { let i = id.x; if (i >= arrayLength(&spots)) { return; } let s = spots[i]; let c = vec3f(s.r, s.g, s.b); let first_ = placed[i].sends; if (first_.w == 0.0) { placed[i].sends = vec4f(first_.xyz + got[i].xyz * c, 1.0); } }
`;
// ---- the light on her net and the feathers of her skirt, corner by corner ----
export const NET_LIGHT = SEEN.replace('var<storage, read> lit:', 'var<storage, read_write> lit:') + LIGHT + /* wgsl */`
@compute @workgroup_size(64) fn thin_lit(@builtin(global_invocation_id) id: vec3u) { let j = id.x; if (j >= arrayLength(&lit)) { return; } let i = j + u32(F.flags.z); let v = V[i]; let q = posed[i]; let n = facing(un_octa(bitcast<u32>(q.w)), q.xyz, true); let k = un_look(v.look); let colour = un_colour(v.colour); let b = of_bounce[i]; let w = unpack4x8unorm(b[2]); let about = bounce[b[0] & 65535u].xyz * w.x + bounce[b[0] >> 16u].xyz * w.y + bounce[b[1] & 65535u].xyz * w.z + bounce[b[1] >> 16u].xyz * w.w;
  let s = shine_on(Look(colour, k.x, k.y, k.z, k.w, 0.0), q.xyz, n, n, vec3f(1.0, 0.0, 0.0), f32(j) * 2.4, false, 10); lit[j] = vec4f(clamp((s.broad + F.glow + about) * colour + s.gleam, vec3f(0.0), vec3f(8000.0)), 1.0); }
`;
export const SOAK = WHOLE + /* wgsl */`
// Light that enters skin comes out a little way off: red about 1.7 mm, green 0.7, blue 0.4 (keel-swan's soaked, after Jensen and others 2001).
struct Step { go: vec2f, dot_: f32, near: f32, far: f32, a: f32, b: f32, c: f32 }
@group(0) @binding(0) var<uniform> S: Step; @group(0) @binding(1) var light: texture_2d<f32>; @group(0) @binding(2) var deep: texture_depth_multisampled_2d;
fn away(p: vec2i) -> f32 { let z = textureLoad(deep, p, 0); return S.near * S.far / (S.far - z * (S.far - S.near)); }
@fragment fn soak(@builtin(position) at: vec4f) -> @location(0) vec4f { let p = vec2i(at.xy); let o = textureLoad(light, p, 0); if (o.w <= 0.0) { return o; } let size = vec2i(textureDimensions(light)); let d = away(p); let mm = d * S.dot_ * 1000.0; let reach = vec3f(1.7, 0.7, 0.4); if (mm > 3.0) { return o; } var s = o.xyz; var w = vec3f(o.w); let n = i32(clamp(ceil(4.2 / mm), 1.0, 12.0)); let step = max(4.2 / mm / 12.0, 1.0);
  for (var j = 1; j <= n; j++) { for (var q = -1; q <= 1; q += 2) { let off = f32(j * q) * step; let c = p + vec2i(round(S.go * off)); if (any(c < vec2i(0)) || any(c >= size)) { continue; } let l = textureLoad(light, c, 0); if (l.w <= 0.0) { continue; } let deeper = (away(c) - d) * 1000.0; let r = sqrt(off * off * mm * mm + deeper * deeper * 1.0) / reach; let e = 1.0 / (1.0 + r * r * (1.0 + r / 2.0)); s += l.xyz * e; w += l.w * e; } }
  return vec4f(s / w * o.w, o.w); }
`;
export const FILM = WHOLE + /* wgsl */`
struct After { size: vec2f, exposure: f32, seed: f32, frames: f32, still: f32, wide: f32, b: f32 }
@group(0) @binding(0) var<uniform> A: After; @group(0) @binding(1) var other: texture_2d<f32>; @group(0) @binding(2) var flesh: texture_2d<f32>; @group(0) @binding(3) var skin: texture_2d<f32>; @group(0) @binding(4) var sum: texture_2d<f32>; @group(0) @binding(5) var left_: texture_2d<f32>; @group(0) @binding(6) var haze: texture_2d<f32>; @group(0) @binding(7) var even: sampler;
@fragment fn join(@builtin(position) at: vec4f) -> @location(0) vec4f { let p = vec2i(at.xy); var c = textureLoad(other, p, 0).xyz; let f = textureLoad(flesh, p, 0); if (f.w > 0.0) { c += f.xyz / f.w * textureLoad(skin, p, 0).xyz; } let s = textureLoad(sum, p, 0); let t = textureLoad(left_, p, 0).x; if (s.w > 0.0) { c = c * t + s.xyz / s.w * (1.0 - t); } return vec4f(c + textureSampleLevel(haze, even, at.xy / A.size, 0.0).xyz, 1.0); }
@group(0) @binding(8) var done: texture_2d<f32>;
fn dice(p: vec2f) -> f32 { var q = fract(vec3f(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
@fragment fn film(@builtin(position) at: vec4f) -> @location(0) vec4f { var c = max(textureLoad(done, vec2i(at.xy), 0).xyz - 3.0, vec3f(0.0)); let u = (at.xy * 2.0 - A.size) / A.size.y; c *= 1.0 - dot(u, u) * 0.07; let m = max(c.x, max(c.y, c.z)); if (m > 2200.0) { c += (vec3f(m) - c) * min((m - 2200.0) / 14000.0, 0.7); }
  let x = max(c, vec3f(0.0)) / 1024.0 * 0.88; var y = clamp(x * (x * 2.51 + 0.03) / (x * (x * 2.43 + 0.59) + 0.14), vec3f(0.0), vec3f(1.0)); y = select(1.055 * pow(y, vec3f(0.41667)) - 0.055, y * 12.92, y < vec3f(0.0031308)); let g = (dice(at.xy + A.seed * 91.7) + dice(at.xy * 1.31 + A.seed * 47.3 + 17.0)) / 2.0 - 0.5; return vec4f(y + g * 0.0108, 1.0); }
`;
export const SHRINK = WHOLE + /* wgsl */`
@group(0) @binding(0) var big: texture_2d<f32>; @group(0) @binding(1) var even: sampler;
@fragment fn shrink(@builtin(position) at: vec4f) -> @location(0) vec4f { let d = 1.0 / vec2f(textureDimensions(big)); let uv = at.xy * 2.0 * d; return (textureSampleLevel(big, even, uv + d * vec2f(-0.75, -0.25), 0.0) + textureSampleLevel(big, even, uv + d * vec2f(0.75, 0.25), 0.0) + textureSampleLevel(big, even, uv + d * vec2f(-0.25, 0.75), 0.0) + textureSampleLevel(big, even, uv + d * vec2f(0.25, -0.75), 0.0)) / 4.0; }
`;
