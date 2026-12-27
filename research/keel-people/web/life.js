// Keel people: life. People on their feet, who move only as far as their feet take them. Plays what living.py packed, which is what each body did by the rules of keel-athletes' lib/afoot.
//
//   const life = new Life(bytes);                          a .kll file (FORMAT.md)
//   const p = life.somebody(who, { x, z, dir, luck });     who: which of its people; dir: the way they face, an angle from +x to +z; luck: 0 to 1, no two alike
//   p.goes(way, how);  p.stays(way);                       what is asked of them, as often as you like: to go that way, at 0 (slowly) to 1 (at their own walk); or to stand, and face that way if it is given
//   p.steps_up();                                          one step forward and to a stand again, as in a queue: p.life.up metres
//   p.tick(dt);                                            seconds; then p.x, p.z, p.dir say where they are. Nothing else may move them: a foot that is down would slide
//   p.write(rows, at, held)                                their bones, 66 of three rows of four, into a Float32Array from `at` on, for figures.js's `moves`; draw them there with p.x, p.z and p.dir
//   p.does(name, long);  p.lets_go();                      something with their hands, while they stand (GESTURES in lib/gestures: talks, phone, folds, claps, ...), held for `long` seconds if it is a thing to hold; and to stop that
//   p.looks_at(x, y, z);  p.looks_away();                  where their eyes are, a place in the page; only as far round as a neck goes, and the head takes its time
//   p.phone();                                             where the phone is that they hold, for a page to draw
//   p.nods(times);  p.laughs();                            as somebody does who listens
//
// What is asked is done when a foot lands, and not before: p.ahead is how far on they would come to a stand if told to now, metres.
// held: { a, b, k, much, head } hands that are busy: two rows of bones (Float32Array and where in it: [rows, at]) and how far from one to the other; `much` of it (0 to 1); and whether the head goes with them.
'use strict';
const LIFE = (() => {
  const on = [-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, ...Array(56).fill(0)]; for (const s of [0, 1]) { const o = 10 + 27 * s; for (const [k, v] of [[0, -2], [1, 2], [2, -2], [3, o + 1], [4, -2], [5, o + 3], [6, -2], [7, 0], [8, -2], [9, o + 7], [10, -2], [11, o + 9]]) on[o + k] = v; for (let f = 0; f < 15; f++) on[o + 12 + f] = f % 3 ? o + 11 + f : o + 5; on[64 + s] = o + 11; }
  const between = []; for (const o of [10, 37]) between.push([o, 2, o + 1], [o + 2, o + 1, o + 3], [o + 4, o + 3, o + 5], [o + 6, 0, o + 7], [o + 8, o + 7, o + 9], [o + 10, o + 9, o + 11]); const arms = []; for (const o of [10, 37]) for (let k = 0; k < 27; k++) if (k < 6 || k > 11) arms.push(o + k);
  return { BONES: 66, ON: on, TURNS: on.map((v, i) => i).filter(i => on[i] !== -2), SLIDES: [0, 9, 11, 38], BETWEEN: between, ARMS: arms, HEAD: [3, 4, 5, 6, 7, 8, 9], WALKING: new Set(['talks', 'phone', 'waves']) };
})();
class Life {
  constructor(bytes) {
    const b = bytes instanceof Uint8Array ? bytes.slice().buffer : bytes, v = new DataView(b), said = (at, n) => new TextDecoder().decode(new Uint8Array(b, at, n)); if (said(0, 4) !== 'KLL1') throw Error('This is not how a Keel person lives.');
    const n = v.getUint32(4, true); this.about = JSON.parse(said(8, n)); if (this.about.version !== 2) throw Error('This page and its people are of different versions: rebuild them together.'); this.buffer = b; this.from = 8 + n; this.known = []; this.sums = new Float32Array(LIFE.TURNS.length * 3 + LIFE.SLIDES.length * 3); this.own = new Float32Array(LIFE.BONES * 12);
    // Where in the sums the arms' numbers are, in the order living.py's HANDS has them; and the head's.
    const at = b => LIFE.TURNS.indexOf(b) * 3, three = i => [i, i + 1, i + 2], arms = LIFE.TURNS.filter(b => b >= 10 && b < 64 && ((b - 10) % 27 < 6 || (b - 10) % 27 > 11)); this.hands = [...arms.flatMap(b => three(at(b))), ...[11, 38].flatMap(b => three(LIFE.TURNS.length * 3 + LIFE.SLIDES.indexOf(b) * 3))]; this.necks = LIFE.HEAD.map(at); this.backs = [1, 2].map(at);
  }
  get many() { return this.about.people.length; }
  // One of them, taken out of the file the first time they are asked for.
  body(who) {
    if (this.known[who]) return this.known[who]; const A = this.about, p = A.people[who], K = A.many, C = A.close, W = this.sums.length, N = p.n; let at = this.from + p.at; const part = (T, n) => { const o = new T(this.buffer, at, n); at += n * T.BYTES_PER_ELEMENT; return o; };
    const joints = part(Float32Array, LIFE.BONES * 3), mean = part(Float32Array, W), ways = part(Float32Array, W * K), s = part(Int16Array, N * 3), near = part(Int16Array, N * C), far = part(Int8Array, N * (K - C)), much = new Float32Array(N * K), sum = new Int32Array(K), steps = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) { for (let k = 0; k < K; k++) { sum[k] = k < C ? (sum[k] + near[i * C + k]) << 16 >> 16 : (sum[k] + far[i * (K - C) + k - C]) << 24 >> 24; much[i * K + k] = sum[k] / (k < C ? 32767 : 127); } steps[i * 3] = s[i * 3] / 32000; steps[i * 3 + 1] = s[i * 3 + 1] / 32000; steps[i * 3 + 2] = s[i * 3 + 2] / 1000 * Math.PI / 180; }
    // Only what moves is added up: most of the fingers don't.
    const busy = []; for (let w = 0; w < W; w++) { let m = 0; for (let k = 0; k < K; k++) m = Math.max(m, Math.abs(ways[k * W + w])); if (m > 2e-4) busy.push(w); }
    const hung = new Float32Array(LIFE.BONES * 3); for (const b of LIFE.TURNS) if (b) for (let i = 0; i < 3; i++) hung[b * 3 + i] = joints[b * 3 + i] - joints[LIFE.ON[b] * 3 + i];
    const pieces = {}, turns = []; let first = 0; for (const [name, n, ms] of p.pieces) { const o = pieces[name] = { name, first, n, ms: ms / 1000, far: 0 }; for (let i = 0; i < n - 1; i++) o.far += steps[(first + i) * 3]; if (name.startsWith('turn ')) turns.push(Object.assign(o, { by: -parseFloat(name.slice(5)) * Math.PI / 180 })); first += n; }
    // What the hands do, each moment told by itself.
    const H = A.hand_sums, D = A.hand_close, L = this.hands.length; at = this.from + p.hands; let many = 0; const does = {}; for (const [name, n, ms, from, to] of p.gestures) { does[name] = { name, first: many, n, ms: ms / 1000, from: from * ms / 1000, to: to * ms / 1000 }; many += n; }
    const [hand_most] = part(Float32Array, 1), hand_mean = part(Float32Array, L), hand_ways = part(Int16Array, L * H), fine = part(Int16Array, many * D), rough = part(Int8Array, many * (H - D + 1)), hands = new Float32Array(many * L), down = new Float32Array(many);
    for (let i = 0; i < many; i++) { for (let w = 0; w < L; w++) hands[i * L + w] = hand_mean[w]; for (let k = 0; k < H; k++) { const v = hand_most * (k < D ? fine[i * D + k] / 32767 : rough[i * (H - D + 1) + k - D] / 127); for (let w = 0; w < L; w++) hands[i * L + w] += v * hand_ways[k * L + w]; } down[i] = rough[i * (H - D + 1) + H - D] / 2 * Math.PI / 180; }
    return this.known[who] = { does, hands, down, joints, hung, mean, ways, busy, much, steps, pieces, turns, right: .5, up: pieces.up.far, stride: pieces.walk.far, pace: pieces.walk.far / (pieces.walk.ms * (pieces.walk.n - 1)) };
  }
  somebody(who, o = {}) { return new Alive(this, who, o); }
}
class Alive {
  constructor(life, who, { x = 0, z = 0, dir = 0, luck = 0, tall = 1, brisk = 1 } = {}) { this.look = { yaw: 0, tip: 0, much: 0, to: null }; this.act = null; this.nod = null; this.laugh = 0; this.life = life; this.K = life.about.many; this.now = new Float32Array(this.K); this.old = new Float32Array(this.K); this.gap = new Float32Array(this.K); Object.assign(this, { x, z, dir, luck, tall, brisk, way: null, how: 0, going: false, facing: null, up: false, bend: 0, slow: 0, left: 0, long: 1, pace: 0 }); this.is(who); }
  // Somebody else, in the same place: only while nobody looks.
  is(who) { this.who = who; this.body = this.life.body(who); this.left = 0; this.act = null; this.stands(this.luck * 38); this.look_up(); }
  stands(at = this.life.about && Math.random() * 38) { const P = this.body.pieces.stand; this.doing = 'stand'; this.piece = P; this.t = at % (P.ms * (P.n - 1)); this.pace = 0; }
  // Already walking when they are first seen.
  under_way(at = 0) { this.begins(this.body.pieces.walk, .01); this.t = at % 1; this.left = 0; this.look_up(); }
  goes(way, how = 1) { this.going = true; this.way = way; this.how = Math.max(0, Math.min(1, how)); this.facing = null; this.up = false; }
  stays(facing = null) { this.going = false; this.facing = facing; this.up = false; }
  steps_up() { this.going = false; this.facing = null; this.up = true; }
  // With their hands. Whoever is on their way does only what can be done walking. What is held for a while is held for `long` seconds; what they were doing before is let go of first.
  does(name, long = 0) { const g = this.body.does[name]; if (!g) throw Error('Nobody here knows how to do that: ' + name); if (this.doing !== 'stand' && !LIFE.WALKING.has(name)) return; if (this.act && this.act.g === g && !this.act.over && (!g.to || this.act.t < g.to - .3)) { this.act.long = Math.max(this.act.long, this.act.t + long); return; } if (this.act) { this.next = [name, long]; this.lets_go(); return; } this.act = { g, t: 0, long: g.from + long, much: 0, over: false, brisk: .88 + this.luck * .24 }; }
  // They finish it as people do, and a thing that is held is put down: from wherever they are in holding it (`was`), over a moment, and from half way up by giving up on it.
  lets_go() { const a = this.act; if (!a) return; a.long = 0; if (a.g.to && a.t < a.g.from) a.over = true; }
  get busy() { return this.act ? this.act.g.name : null; }
  looks_at(x, y, z) { this.look.to = [x, y, z]; }
  looks_away() { this.look.to = null; }
  nods(times = 2) { if (!this.nod) this.nod = { t: 0, long: times * .42, deep: .09 + this.luck * .08 }; }
  laughs() { if (!this.laugh) this.laugh = 1.5 + this.luck; }
  hands_and_head(dt) {
    const a = this.act; if (a) {
      if (this.doing !== 'stand' && !LIFE.WALKING.has(a.g.name)) a.over = true; a.t += dt * a.brisk; if (a.g.to && a.t > a.g.to && a.long > a.t + .5) { const round = a.g.to - a.g.from; a.was = a.g.to; a.skip = 1; a.t -= round; a.long -= round; } if (a.g.to && !a.over && a.long <= a.t && a.t < a.g.to - .3) { a.was = a.t; a.skip = 1; a.t = a.g.to - .3; } if (a.skip) a.skip = Math.max(0, a.skip - dt * 2.5);
      if (a.over || a.t > (a.g.n - 1) * a.g.ms - .4) a.much = Math.max(0, a.much - dt * (a.over ? 1.3 : 2.5)); else a.much = Math.min(1, a.much + dt * 2.5); if (a.over && a.much <= 0 || a.t >= (a.g.n - 1) * a.g.ms) { this.act = null; if (this.next) { const n = this.next; this.next = null; if (this.standing) this.does(...n); } } }
    // The head: quick at first and then slower, and never quicker than a neck goes.
    const L = this.look; let yaw = 0, tip = 0, much = 0; if (L.to) { const dx = L.to[0] - this.x, dz = L.to[2] - this.z, far = Math.hypot(dx, dz), off = far > .05 ? this.round(Math.atan2(dz, dx)) : 0; if (Math.abs(off) < 2.1) { much = 1; yaw = Math.max(-1.1, Math.min(1.1, -off)); tip = Math.max(-.75, Math.min(.55, -Math.atan2(L.to[1] - this.body.joints[28] * this.tall - .06, Math.max(far, .3)))); } }
    const eased = (is, to, v) => is + Math.max(-v * dt, Math.min(v * dt, (to - is) * Math.min(1, dt * 7))); L.yaw = eased(L.yaw, yaw, 3.2); L.tip = eased(L.tip, tip, 2.2); L.much = eased(L.much, much, 2.5);
    if (this.nod && (this.nod.t += dt) > this.nod.long) this.nod = null; this.laugh = Math.max(0, this.laugh - dt); }
  get standing() { return this.doing === 'stand'; }
  get walking() { return this.doing === 'walk'; }
  // The foot in the air is about to land, and what they do next is settled then.
  get lands_soon() { const t = this.t, r = this.body.right; return this.doing === 'walk' ? (t < r ? r - t : 1 - t) < .15 : this.doing === 'piece' && this.piece.name === 'go'; }
  // How far on they would be when they stand, were they told to now.
  get ahead() { const B = this.body; if (this.doing === 'stand') return 0; if (this.doing === 'walk') { const p = this.t, to = p < B.right ? B.right - p : 1 - p; return (to * B.stride + B.pieces[p < B.right ? 'stop_r' : 'stop_l'].far) * this.tall; } const P = this.piece, i = Math.min(Math.floor(this.t / P.ms), P.n - 1); let far = 0; for (let k = i; k < P.n - 1; k++) far += B.steps[(P.first + k) * 3]; return (far + (P.name === 'go' ? B.right * B.stride + B.pieces.stop_r.far : 0)) * this.tall; }
  // And how far on, did they set out, or go on past the foot that lands next: what has to be free before they are told to.
  get ahead_if_on() { const B = this.body, P = B.pieces, half = [B.right * B.stride + P.stop_r.far, (1 - B.right) * B.stride + P.stop_l.far]; if (this.doing === 'stand') return (P.go.far + half[0]) * this.tall; if (this.doing === 'walk') { const r = this.t < B.right; return this.ahead + (r ? half[1] - P.stop_r.far : half[0] - P.stop_l.far) * this.tall; } return this.ahead; }
  round(to) { let d = (to - this.dir) % 6.283185; if (d > Math.PI) d -= 6.283185; if (d < -Math.PI) d += 6.283185; return d; }
  // From one thing to the next: what is different goes out of it little by little, while whichever foot is down stays where it is.
  begins(piece, long) { this.old.set(this.now); this.doing = piece.name === 'walk' ? 'walk' : 'piece'; this.piece = piece; this.t = 0; this.fades(long); }
  fades(long) { this.look_up(false); for (let k = 0; k < this.K; k++) this.gap[k] = this.old[k] - this.now[k]; this.left = this.long = long;
    const f = this.doing === 'walk' ? +(this.t >= this.body.right) : this.piece.name === 'stop_l' ? 0 : this.piece.name === 'stop_r' ? 1 : -1; this.hung = null; if (f >= 0) { const a = this.sole(this.now, f), b = this.sole(this.old, f); this.hung = { a, off: b.map((v, i) => v - a[i]) }; } }
  get fading() { const u = this.left / this.long; return this.left > 0 ? u * u * u * (10 - 15 * u + 6 * u * u) : 0; }
  // What to do next, wherever a foot has just come down or they stand.
  thinks() {
    const B = this.body, P = B.pieces, turn = to => B.turns.reduce((a, b) => Math.abs(b.by - to) < Math.abs(a.by - to) ? b : a);
    if (this.doing === 'stand') { if (this.up) { this.up = false; this.begins(P.up, .5); return; } const to = this.going ? this.way : this.facing; if (to === null) return; const off = this.round(to); if (Math.abs(off) > (this.going ? .7 : .45)) this.begins(turn(off), .5); else if (this.going) this.begins(P.go, .5); }
  }
  // The middle of a sole from where they stand: how far ahead, how far to the left, and which way it points.
  sole(c, f) { const m = this.pose(c), b = f ? 48 : 21, o = b * 12, y = .01 - this.body.joints[b * 3 + 1], x = m[o], z = m[o + 8]; return [-(m[o + 3] - x * .04 + m[o + 1] * y), m[o + 11] - z * .04 + m[o + 9] * y, Math.atan2(-z, x)]; }
  // Where the foot that landed last is, by the stride they are in and however much of it is a bend or a slow one.
  treads() {
    const B = this.body, f = this.t < B.right ? 0 : 1, K = this.K, a = [0, 0, 0]; for (const [q, m] of this.shares()) {
      const l = (q.soles ||= [0, 1].map(f => Array.from({ length: q.n }, (_, i) => this.sole(B.much.subarray((q.first + i) * K, (q.first + i + 1) * K), f))))[f], at = this.t * (q.n - 1), i = Math.min(Math.floor(at), q.n - 2), u = at - i; for (let k = 0; k < 3; k++) a[k] += (l[i][k] * (1 - u) + l[i + 1][k] * u) * m; } return a; }
  // The way they hold themselves changes, and the foot that is down does not move for it: they do.
  keeps(was, is) { const go = (a, e) => { const c = Math.cos(this.dir), s = Math.sin(this.dir), f = a[0] * this.tall * e, l = a[1] * this.tall * e; this.x += f * c + l * s; this.z += f * s - l * c; }; go(was, 1); this.dir += is[2] - was[2]; go(is, -1); }
  moves(P, i, part) { const s = this.body.steps, o = (P.first + i) * 3; return [s[o] * part, s[o + 1] * part, s[o + 2] * part]; }
  goes_by(a) { const c = Math.cos(this.dir), s = Math.sin(this.dir), f = a[0] * this.tall, l = a[1] * this.tall; this.x += f * c + l * s; this.z += f * s - l * c; this.dir -= a[2]; if (this.dir > Math.PI) this.dir -= 6.283185; if (this.dir < -Math.PI) this.dir += 6.283185; }
  tick(dt) {
    dt = Math.min(dt, .1); const from_x = this.x, from_z = this.z, B = this.body, P = B.pieces; if (this.left > 0) { const was = this.fading, h = this.hung; this.left = Math.max(0, this.left - dt); if (h) { const is = this.fading; this.keeps(h.a.map((v, i) => v + h.off[i] * was), h.a.map((v, i) => v + h.off[i] * is)); } }
    if (this.doing === 'stand') { this.t += dt; const long = this.piece.ms * (this.piece.n - 1); if (this.t >= long) this.t -= long; this.thinks(); }
    else if (this.doing === 'walk') {
      // A bend and a pace are come to over a step or so, as somebody leans into them.
      const off = this.going ? this.round(this.way) : 0, want = Math.max(-1, Math.min(1, off * 2.2)), slow = this.going ? 1 - this.how : this.slow, eased = (a, b, v) => a + Math.max(-v * dt, Math.min(v * dt, b - a)); const bend = eased(this.bend, want, 2.4), slower = eased(this.slow, slow, 1.6); if (bend !== this.bend || slower !== this.slow) { const was = this.treads(); this.bend = bend; this.slow = slower; this.keeps(was, this.treads()); }
      let left = dt * this.brisk; while (left > 0) {
        const w = this.shares(), whole = w.reduce((a, [q, m]) => a + q.ms * (q.n - 1) * m, 0), was = this.t, next = was < B.right ? B.right : 1, i = Math.min(Math.floor(was * (P.walk.n - 1) + 1e-6), P.walk.n - 2), edge = Math.min((i + 1) / (P.walk.n - 1), next), part = Math.min(left / whole, edge - was), a = [0, 0, 0];
        for (const [q, m] of w) { const g = this.moves(q, i, part * (q.n - 1) * m); a[0] += g[0]; a[1] += g[1]; a[2] += g[2]; } this.goes_by(a); this.t = was + part; left -= part * whole + 1e-7;
        if (this.t >= next - 1e-6) { const right = next < 1; this.t = right ? B.right : 0; if (!this.going || Math.abs(this.round(this.way)) > 1.4) {         // whoever has to go back stops, and turns where they stand
          this.look_up(); this.begins(P[right ? 'stop_r' : 'stop_l'], .32); this.runs(left); break; } } }
    } else this.runs(dt * (this.piece.name === 'go' || this.piece.name.startsWith('stop') ? this.brisk : 1));
    this.look_up(); this.hands_and_head(dt); this.pace = Math.hypot(this.x - from_x, this.z - from_z) / dt;
  }
  // A piece that is gone through once.
  runs(dt) {
    const P = this.piece, end = P.n - 1 - (P.name === 'go' ? this.life.about.laps : 0); let left = dt; while (left > 1e-7) { const i = Math.floor(this.t / P.ms + 1e-6); if (i >= end) { this.look_up(); if (P.name === 'go') { this.bend = 0; this.slow = 0; this.begins(this.body.pieces.walk, .28); } else { this.old.set(this.now); this.stands(); this.fades(.9); } return; } const part = Math.min(left, (i + 1) * P.ms - this.t); this.goes_by(this.moves(P, i, part / P.ms)); this.t += part; left -= part; } }
  shares() { const P = this.body.pieces, u = Math.abs(this.bend), l = []; if (u > .001) l.push([this.bend < 0 ? P.left : P.right, u]); if (u < .999) { if (this.slow < .999) l.push([P.walk, (1 - u) * (1 - this.slow)]); if (this.slow > .001) l.push([P.slow, (1 - u) * this.slow]); } return l; }
  look_up(all = true) {
    const K = this.K, c = this.now, m = this.body.much; c.fill(0); const add = (P, at, share) => { const i = Math.min(Math.floor(at), P.n - 2), f = Math.min(at - i, 1), o = (P.first + i) * K; for (let k = 0; k < K; k++) c[k] += (m[o + k] * (1 - f) + m[o + K + k] * f) * share; };
    if (this.doing === 'walk') for (const [q, s] of this.shares()) add(q, this.t * (q.n - 1), s); else add(this.piece, this.t / this.piece.ms, 1);
    if (all && this.left > 0) { const s = this.fading; for (let k = 0; k < K; k++) c[k] += this.gap[k] * s; } }
  // How the bones stand for these sums, each told from where it begins.
  pose(c) {
    const B = this.body, L = LIFE, K = this.K, q = this.life.sums, W = q.length, m = this.life.own, w = B.ways; q.set(B.mean); for (const i of B.busy) { let v = q[i]; for (let k = 0, o = i; k < K; k++, o += W) v += c[k] * w[o]; q[i] = v; }
    if (this.showing) this.shows(q);
    const slid = L.TURNS.length * 3; for (let n = 0; n < L.TURNS.length; n++) {
      const b = L.TURNS[n], o = b * 12, x = q[n * 3], y = q[n * 3 + 1], z = q[n * 3 + 2], a2 = x * x + y * y + z * z, a = Math.sqrt(a2), s = a < 1e-4 ? 1 : Math.sin(a) / a, k = a < 1e-4 ? .5 : (1 - Math.cos(a)) / a2, r0 = 1 - k * (y * y + z * z), r1 = k * x * y - s * z, r2 = k * x * z + s * y, r3 = k * x * y + s * z, r4 = 1 - k * (x * x + z * z), r5 = k * y * z - s * x, r6 = k * x * z - s * y, r7 = k * y * z + s * x, r8 = 1 - k * (x * x + y * y), e = L.SLIDES.indexOf(b), hx = e < 0 ? B.hung[b * 3] : q[slid + e * 3], hy = e < 0 ? B.hung[b * 3 + 1] : q[slid + e * 3 + 1], hz = e < 0 ? B.hung[b * 3 + 2] : q[slid + e * 3 + 2];
      if (!b) { m[o] = r0; m[o + 1] = r1; m[o + 2] = r2; m[o + 3] = hx; m[o + 4] = r3; m[o + 5] = r4; m[o + 6] = r5; m[o + 7] = hy; m[o + 8] = r6; m[o + 9] = r7; m[o + 10] = r8; m[o + 11] = hz; continue; }
      const u = L.ON[b] * 12; for (let i = 0; i < 12; i += 4) { const p0 = m[u + i], p1 = m[u + i + 1], p2 = m[u + i + 2]; m[o + i] = p0 * r0 + p1 * r3 + p2 * r6; m[o + i + 1] = p0 * r1 + p1 * r4 + p2 * r7; m[o + i + 2] = p0 * r2 + p1 * r5 + p2 * r8; m[o + i + 3] = m[u + i + 3] + p0 * hx + p1 * hy + p2 * hz; } }
    return m; }
  // Over what the rest of them does: the arms from the chest outwards, and what the head and back do besides.
  shows(q) {
    const B = this.body, N = this.life.necks, S = this.life.backs, L = this.look, a = this.act; let tip = L.tip, yaw = L.yaw, back = 0;
    if (a) { const skip = a.skip ? a.skip * a.skip * (3 - 2 * a.skip) : 0; const H = this.life.hands, w = H.length, g = a.g, at = Math.min(a.t / g.ms, g.n - 1.001), i = Math.floor(at), f = at - i, o = (g.first + i) * w, h = B.hands, u = a.much * a.much * (3 - 2 * a.much), sat = skip ? Math.min(a.was / g.ms, g.n - 1.001) : 0, si = Math.floor(sat), sf = sat - si, so = (g.first + si) * w; for (let k = 0; k < w; k++) { let v = h[o + k] * (1 - f) + h[o + w + k] * f; if (skip) v += (h[so + k] * (1 - sf) + h[so + w + k] * sf - v) * skip; q[H[k]] += (v - q[H[k]]) * u; } tip += (B.down[g.first + i] * (1 - f) + B.down[g.first + i + 1] * f) * u; }
    if (this.nod) { const n = this.nod, u = n.t / n.long; tip += n.deep * (1 - Math.cos(n.t / .42 * 6.2832)) * (1 - u * .5); }
    if (this.laugh > 0) { const u = Math.min(1, this.laugh * 2, (1.5 + this.luck - this.laugh) * 3); tip -= .13 * u; back = (-.05 + .018 * Math.sin(this.laugh * 27)) * u; }
    // Who looks at something looks at it, and not where they would have been looking.
    for (let n = 0; n < N.length; n++) { const i = N[n], s = n === 6 ? .28 : .12; for (let k = 0; k < 3; k++) q[i + k] += (B.mean[i + k] - q[i + k]) * L.much * .8; q[i + 1] += yaw * s; q[i + 2] += tip * s; } for (const i of S) q[i + 2] += back; }
  write(rows, at, held = null) { this.last = { rows, at };
    // Each has been told from where it begins; a page tells them all from the ground.
    const L = LIFE, J = this.body.joints, m = (this.showing = true, this.pose(this.now)); this.showing = false; for (const [i, a, b] of L.BETWEEN) this.half(m, i * 12, a * 12, b * 12); for (let b = 0; b < L.BONES; b++) { const o = b * 12, j = L.ON[b] === -2 ? this.after(b) : b, x = J[j * 3], y = J[j * 3 + 1], z = J[j * 3 + 2]; for (let i = 0; i < 12; i += 4) { rows[at + o + i] = m[o + i]; rows[at + o + i + 1] = m[o + i + 1]; rows[at + o + i + 2] = m[o + i + 2]; rows[at + o + i + 3] = m[o + i + 3] - m[o + i] * x - m[o + i + 1] * y - m[o + i + 2] * z; } }
    if (held && held.much > 0) this.hold(rows, at, held); }
  // What is in their hands while they look at a phone or take a picture with one: { o: its middle, up: along its long side, out: the way its screen looks }, from where they stand, metres; or null. As they were last written.
  phone() {
    const a = this.act, w = this.last, J = this.body.joints; if (!a || !w || a.g.name !== 'phone' && a.g.name !== 'photo' || a.t < a.g.from * .45 || a.t > a.g.to + (a.g.n * a.g.ms - a.g.to) * .5 || a.much < .5) return null;
    const put = b => { const o = w.at + b * 12, m = w.rows; return [0, 4, 8].map(i => m[o + i] * J[b * 3] + m[o + i + 1] * J[b * 3 + 1] + m[o + i + 2] * J[b * 3 + 2] + m[o + i + 3]); }, sub = (p, q) => p.map((v, i) => v - q[i]), unit = p => { const l = Math.hypot(...p) || 1; return p.map(v => v / l); }, cross = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]], dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
    const eye = put(9); eye[1] += .07; const palms = [10, 37].map(o => { const wrist = put(o + 5), k = [12, 15, 18, 21, 24].map(f => put(o + f)).sort((p, q) => Math.hypot(...sub(q, wrist)) - Math.hypot(...sub(p, wrist))).slice(0, 4), mid = [0, 1, 2].map(i => (k[0][i] + k[1][i] + k[2][i] + k[3][i]) / 4); return { on: unit(sub(mid, wrist)), mid: mid.map((v, i) => v * .8 + wrist[i] * .2), wrist, k }; });
    if (a.g.name === 'photo') { const o = palms[0].mid.map((v, i) => (v + palms[1].mid[i]) / 2), up = unit(sub(palms[0].mid, palms[1].mid)), e = sub(eye, o), l = dot(e, up); return { o, up, out: unit(e.map((v, i) => v - up[i] * l)) }; }
    const h = palms[0].wrist[1] > palms[1].wrist[1] ? palms[0] : palms[1], e = sub(eye, h.mid); let side = sub(h.k[0], h.k[3]), n = unit(cross(h.on, side)); if (dot(n, e) < 0) n = n.map(v => -v); return { o: h.mid.map((v, i) => v + n[i] * .028 + h.on[i] * .02), up: h.on, out: n }; }
  after(b) { return b + 1; }
  // Half way between the turns of two bones, about where the second begins (keel-athletes lib/borne, half_).
  half(m, o, a, b) { let zx = m[a + 2] + m[b + 2], zy = m[a + 6] + m[b + 6], zz = m[a + 10] + m[b + 10], l = 1 / Math.hypot(zx, zy, zz); zx *= l; zy *= l; zz *= l; const yx = m[a + 1] + m[b + 1], yy = m[a + 5] + m[b + 5], yz = m[a + 9] + m[b + 9]; let xx = yy * zz - yz * zy, xy = yz * zx - yx * zz, xz = yx * zy - yy * zx; l = 1 / Math.hypot(xx, xy, xz); xx *= l; xy *= l; xz *= l; m[o] = xx; m[o + 4] = xy; m[o + 8] = xz; m[o + 1] = zy * xz - zz * xy; m[o + 5] = zz * xx - zx * xz; m[o + 9] = zx * xy - zy * xx; m[o + 2] = zx; m[o + 6] = zy; m[o + 10] = zz; m[o + 3] = m[b + 3]; m[o + 7] = m[b + 7]; m[o + 11] = m[b + 11]; }
  // Hands that are busy, carried by this chest as they were by the one they were posed on.
  hold(rows, at, { a, b = a, k = 0, much = 1, head = false }) {
    const h = this.held_ ||= new Float32Array(LIFE.BONES * 12), n = h.length; for (let i = 0; i < n; i++) h[i] = a[0][a[1] + i] * (1 - k) + b[0][b[1] + i] * k; const c = at + 24, g = 24, t = this.to_ ||= new Float32Array(12);
    for (let i = 0; i < 12; i += 4) { for (let j = 0; j < 3; j++) t[i + j] = rows[c + i] * h[g + j * 4] + rows[c + i + 1] * h[g + j * 4 + 1] + rows[c + i + 2] * h[g + j * 4 + 2]; t[i + 3] = rows[c + i + 3] - t[i] * h[g + 3] - t[i + 1] * h[g + 7] - t[i + 2] * h[g + 11]; }
    const put = b => { const o = b * 12; for (let i = 0; i < 12; i += 4) for (let j = 0; j < 4; j++) { const v = t[i] * h[o + j] + t[i + 1] * h[o + 4 + j] + t[i + 2] * h[o + 8 + j] + (j === 3 ? t[i + 3] : 0); rows[at + o + i + j] += (v - rows[at + o + i + j]) * much; } }; for (const b of LIFE.ARMS) put(b); if (head) for (const b of LIFE.HEAD) put(b); }
}
if (typeof module !== 'undefined') module.exports = { Life, Alive, LIFE };
