// Keel people: crowd. The ground people walk on, who may go where on it, and what they do when they stand. For any page that plays them with life.js.
//
//   const g = new Ground({ x: -70, z: -20, wide: 140, deep: 200 });     metres
//   g.solid(points, index, put);  g.settle();                           everything that is drawn and stands still: three numbers a corner, three corners a triangle, and what puts a corner where it stands (left out: it is there already)
//   g.gap(x, z);  g.push(x, z, r);                                      how far the nearest of it is, metres; and the way out of it for a body of radius r, or null if it touches nothing
//
// WALLS ARE WHAT IS DRAWN. Nobody types in where a wall is: a list by hand is out of date the first time somebody moves a stall, and then people walk through it. Whatever has a surface between shin and hat is in the way.
//
//   const c = new Crowd(people, (x, z, r) => g.push(x, z, r));          people: { x, z, alive, path, vx, vz, tall }, alive: from life.js; and what may not be touched. A page can add what only it knows, such as how far a ride swings
//   c.clear(p, c.way_of(p, true))                                       is there nothing where they would come to stand, did they go on one step more? Only then may they be told to go
//   c.claims(p);                                                        after each tick of theirs: the way that nobody else may have
//   c.free(p, way, most)                                                how much room there is that way
//
//   const m = new Manners(c, dice);                                     dice: () => 0 to 1
//   m.chat([p, q, r]);                                                  they talk: one at a time, and the others look at whoever does
//   m.strolls(p, dt, { sees });                                         and for whoever is on their way
//   m.tick(dt);  m.minds(p, dt, { sees, does });                        once for all of them, and then for each who stands. sees: p => [x, y, z] or null, something worth looking at that may move; does: which of the things in STANDS they are here for
'use strict';
class Ground {
  constructor({ x, z, wide, deep, low = .3, high = 1.85, fine = .1 }) { Object.assign(this, { x, z, fine, low, high }); this.W = Math.ceil(wide / fine); this.D = Math.ceil(deep / fine); this.full = new Uint8Array(this.W * this.D); this.near = null; }
  solid(points, index = null, put = null) {
    const { W, D, fine, low, high, full } = this, n = points.length / 3; let P = points; if (put) { P = new Float32Array(points.length); for (let i = 0; i < n; i++) { const q = put(points[i * 3], points[i * 3 + 1], points[i * 3 + 2]); P[i * 3] = q[0]; P[i * 3 + 1] = q[1]; P[i * 3 + 2] = q[2]; } }
    const many = index ? index.length : n; for (let t = 0; t < many; t += 3) {
      const a = (index ? index[t] : t) * 3, b = (index ? index[t + 1] : t + 1) * 3, c = (index ? index[t + 2] : t + 2) * 3, ay = P[a + 1], by = P[b + 1], cy = P[c + 1]; if (ay > high && by > high && cy > high || ay < low && by < low && cy < low) continue;
      const ux = P[b] - P[a], uy = by - ay, uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = cy - ay, vz = P[c + 2] - P[a + 2], long = Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz), Math.hypot(ux - vx, uy - vy, uz - vz)), m = Math.max(1, Math.ceil(long / (fine * .7)));
      for (let i = 0; i <= m; i++) for (let j = 0; j <= m - i; j++) { const e = i / m, f = j / m, y = ay + uy * e + vy * f; if (y < low || y > high) continue; const s = Math.floor((P[a] + ux * e + vx * f - this.x) / fine), k = Math.floor((P[a + 2] + uz * e + vz * f - this.z) / fine); if (s >= 0 && k >= 0 && s < W && k < D) full[k * W + s] = 1; } }
    this.near = null; }
  // From every bit of ground, which bit of a wall is nearest: gone over twice, down and up, each asking its neighbours (Danielsson, 1980).
  settle() {
    const { W, D, full } = this, X = this.nx = new Int16Array(W * D).fill(9999), Z = this.nz = new Int16Array(W * D).fill(9999); for (let i = 0; i < W * D; i++) if (full[i]) X[i] = Z[i] = 0;
    const ask = (i, j, a, c) => { const x = X[j] + a, z = Z[j] + c; if (x * x + z * z < X[i] * X[i] + Z[i] * Z[i]) { X[i] = x; Z[i] = z; } };
    for (let k = 0; k < D; k++) { const o = k * W; if (k) for (let s = 0; s < W; s++) { ask(o + s, o + s - W, 0, -1); if (s) ask(o + s, o + s - W - 1, -1, -1); if (s < W - 1) ask(o + s, o + s - W + 1, 1, -1); } for (let s = 1; s < W; s++) ask(o + s, o + s - 1, -1, 0); for (let s = W - 2; s >= 0; s--) ask(o + s, o + s + 1, 1, 0); }
    for (let k = D - 2; k >= 0; k--) { const o = k * W; for (let s = 0; s < W; s++) { ask(o + s, o + s + W, 0, 1); if (s) ask(o + s, o + s + W - 1, -1, 1); if (s < W - 1) ask(o + s, o + s + W + 1, 1, 1); } for (let s = 1; s < W; s++) ask(o + s, o + s - 1, -1, 0); for (let s = W - 2; s >= 0; s--) ask(o + s, o + s + 1, 1, 0); }
    this.near = true; }
  at_(x, z) { const s = Math.floor((x - this.x) / this.fine), k = Math.floor((z - this.z) / this.fine); return s < 0 || k < 0 || s >= this.W || k >= this.D ? -1 : k * this.W + s; }
  gap(x, z) { if (!this.near) this.settle(); const i = this.at_(x, z), f = this.fine; if (i < 0 || this.nx[i] > 9000) return 99; const s = i % this.W, k = (i - s) / this.W, dx = Math.abs(this.x + (s + this.nx[i] + .5) * f - x) - f / 2, dz = Math.abs(this.z + (k + this.nz[i] + .5) * f - z) - f / 2; return Math.hypot(Math.max(0, dx), Math.max(0, dz)); }
  push(x, z, r) { const g = this.gap(x, z); if (g >= r) return null; const i = this.at_(x, z), a = -this.nx[i], c = -this.nz[i], l = Math.hypot(a, c); if (!l) return this.out_(x, z, r); return [a / l * (r - g), c / l * (r - g)]; }
  // From inside a wall: to the nearest ground that is clear of it.
  out_(x, z, r) { for (let d = this.fine; d < 3; d += this.fine) for (let a = 0; a < 6.28; a += .4) { const u = Math.cos(a) * d, v = Math.sin(a) * d; if (this.gap(x + u, z + v) > .05) return [u * (1 + r / d), v * (1 + r / d)]; } return [r, 0]; }
}
class Crowd {
  constructor(people, touch, body = .27) { this.people = people; this.touch = touch; this.body = body; this.visitor = null; this.kept = new Map(); }
  // If anything stands there for somebody who walks, by eighths of a metre; found out once and kept.
  wall(x, z) { const i = Math.round(x * 8), j = Math.round(z * 8), k = i * 65536 + j; let w = this.kept.get(k); if (w === undefined) this.kept.set(k, w = !!this.touch(i / 8, j / 8, this.body + .05)); return w; }
  forget() { this.kept.clear(); }
  deep(x, z) { const t = this.touch(x, z, this.body + .1); return t ? Math.hypot(t[0], t[1]) : 0; }
  // Where somebody will have been by the time they stand, had they to stop as soon as they can (or `on`: did they take one step more): it is theirs, and nobody else sets out into it.
  way_of(p, on = false, to = null, straight = false) {
    const A = p.alive, l = [[p.x, p.z]]; let x = p.x, z = p.z, dir = to ?? A.dir, left = on ? A.ahead_if_on : A.ahead; if (left > 0) left += .16; const bends = !A.walking ? 0 : A.going && !straight ? A.round(A.way) : A.bend * -.1; let off = Math.max(-.65, Math.min(.65, bends));
    while (left > .02) { const d = Math.min(left, .2), t = Math.max(-.65 * d, Math.min(.65 * d, off)); dir += t / 2; x += Math.cos(dir) * d; z += Math.sin(dir) * d; dir += t / 2; off -= t; left -= d; l.push([x, z]); } return l; }
  // What is theirs until they have thought again: whoever has been told to go has the next step too, or two people could both be let into the same place; and whoever bends their way may yet have to stop straight on.
  claims(p) { const A = p.alive; p.path = A.standing && !A.going && !A.up ? null : this.way_of(p, A.going); if (A.walking) p.path.push(...this.way_of(p, A.going, null, true)); }
  clear(p, way) {
    // Whoever touches something already may go wherever that is less so. Looked at every tenth of a metre, or a thin wall would lie between two looks.
    let was = this.wall(p.x, p.z) ? this.deep(p.x, p.z) : 0; for (let i = 1; i < way.length; i++) for (const u of [.5, 1]) { const x = way[i - 1][0] + (way[i][0] - way[i - 1][0]) * u, z = way[i - 1][1] + (way[i][1] - way[i - 1][1]) * u; if (this.wall(x, z)) { const d = this.deep(x, z); if (d >= was) return false; was = d; } else was = 0; }
    const long = way.length * .2; if (this.visitor) { const [x, z] = this.visitor; for (const w of way) if (Math.hypot(w[0] - x, w[1] - z) < .75) return false; }
    for (const o of this.people) { if (o === p) continue; const l = o.path || [[o.x, o.z]], ox = p.x - o.x, oz = p.z - o.z, apart = Math.hypot(ox, oz); if (apart > long + l.length * .2 + .6) continue; for (let i = 1; i < way.length; i++) for (const q of l) { const r = Math.hypot(way[i][0] - q[0], way[i][1] - q[1]); if (r < .7 && r < Math.hypot(p.x - q[0], p.z - q[1])) return false; } }
    return true; }
  // How much room there is that way, metres, up to `most`, for somebody who looks ahead: whoever walks is looked for where they will be by then.
  free(p, way, most) {
    const c = Math.cos(way), s = Math.sin(way), pace = Math.max(p.alive.pace, .9);
    const who = this.people.filter(o => o !== p && Math.abs(o.x - p.x) < most + 3 && Math.abs(o.z - p.z) < most + 3); if (this.visitor) who.push({ x: this.visitor[0], z: this.visitor[1] });
    for (let d = .25; d <= most; d += .25) { const x = p.x + c * d, z = p.z + s * d, t = d / pace; if (this.wall(x, z)) return d - .25; for (const o of who) { const r = Math.hypot(x - o.x - (o.vx || 0) * t, z - o.z - (o.vz || 0) * t); if (r < .72 && (r < Math.hypot(p.x - o.x, p.z - o.z) || r < .5)) return d - .25; } }
    return most; }
  // Room to put an arm out to the front and the sides.
  roomy(p, far = .8) { for (const o of this.people) if (o !== p && Math.abs(o.x - p.x) < far && Math.abs(o.z - p.z) < far && Math.hypot(o.x - p.x, o.z - p.z) < far) return false; for (const a of [-1.3, 0, 1.3]) if (this.touch(p.x + Math.cos(p.dir + a) * .55, p.z + Math.sin(p.dir + a) * .55, .05)) return false; return !this.visitor || Math.hypot(this.visitor[0] - p.x, this.visitor[1] - p.z) > far; }
}
// What people do as they stand, by why they are there: how likely each is, and how long it is held, seconds. The shares are by eye.
const STANDS = {
  waits: [['phone', 5, 8, 22], ['folds', 3, 8, 20], ['clasps', 3, 6, 15], ['hip', 3, 5, 14], ['head', 1.6], ['watch', 1.6], ['chin', 1, 5, 10], [null, 4, 4, 9]],
  watches: [['folds', 3, 8, 22], ['clasps', 3, 7, 18], ['hip', 3, 6, 15], ['photo', 2.2, 4, 9], ['points', 1.8], ['waves', .9], ['cheers', .7], ['claps', .9, 1, 4], ['chin', 1, 4, 9], ['head', 1], [null, 4, 4, 10]],
  listens: [['folds', 3, 6, 16], ['clasps', 3, 6, 14], ['hip', 3, 5, 12], ['chin', 1, 4, 8], ['head', .7], [null, 5, 3, 8]],
  serves: [['clasps', 3, 5, 12], ['hip', 2, 5, 10], ['folds', 1.5, 5, 12], ['watch', .8], ['head', .8], [null, 4, 4, 9]] };
const REACHES = new Set(['points', 'waves', 'cheers', 'tells', 'photo', 'shrugs']);
class Manners {
  constructor(crowd, dice) { this.crowd = crowd; this.dice = dice; this.chats = []; }
  chat(people) { if (people.length > 1) { const c = { people, says: null, left: this.dice() * 2, look: 0, at: null }; this.chats.push(c); for (const p of people) p.chat = c; } }
  leaves(p) { if (!p.chat) return; const c = p.chat; c.people = c.people.filter(q => q !== p); p.chat = null; if (c.says === p) { c.says = null; c.left = .5; } if (c.people.length < 2) { for (const q of c.people) q.chat = null; this.chats = this.chats.filter(o => o !== c); } }
  eyes(p) { const J = p.alive.body.joints; return [p.x, (J[28] + .06) * p.tall + (p.up || 0), p.z]; }
  // Something with their hands, if they are free and there is room for it.
  does(p, name, long = 0) { if (!name || p.floss || !p.alive.standing || REACHES.has(name) && !this.crowd.roomy(p)) return false; p.alive.does(name, long); return true; }
  picks(p, l) {
    // Everybody has a few things that they do more than others would.
    const near = this.crowd.people.filter(o => o !== p && o.alive && Math.hypot(o.x - p.x, o.z - p.z) < 2.5).map(o => o.alive.busy); let sum = 0; const w = l.map(([n, k], i) => { const own = .35 + 1.3 * ((p.luck * 97.13 + i * .618) % 1); const v = k * own * (n && near.includes(n) ? .3 : 1); sum += v; return v; }); let u = this.dice() * sum; for (let i = 0; i < l.length; i++) if ((u -= w[i]) <= 0) return l[i]; return l[l.length - 1]; }
  // Whoever has the word keeps it for a while, looks from one to another of those who listen, and beats time to it with their hands.
  tick(dt) {
    const l = this.dice; for (const c of this.chats) {
      if ((c.left -= dt) <= 0) { const were = c.says, all = c.people.filter(p => p !== were && p.alive.standing); if (were && l() < .3) for (const p of c.people) if (l() < .8) p.alive.laughs(); c.says = all[l() * all.length | 0] || null; c.left = 2.5 + l() * l() * 9; c.look = 0; c.beat = .2 + l() * .8; }
      const s = c.says; if (!s) continue; if ((c.look -= dt) <= 0) { const o = c.people.filter(p => p !== s); c.at = l() < .18 ? null : o[l() * o.length | 0]; c.look = c.at ? 1.4 + l() * 2.6 : .6 + l() * .8; }
      if ((c.beat -= dt) <= 0) { const u = l(); this.does(s, u < .45 ? 'talks' : u < .75 ? 'tells' : u < .86 ? 'shrugs' : u < .92 ? 'points' : null); c.beat = 2.6 + l() * 3.5; } } }
  minds(p, dt, { sees = null, does = 'waits' } = {}) {
    const A = p.alive, l = this.dice, m = p.mind ||= { hands: 1 + l() * 6, eyes: l() * 3, at: null, nod: 1 + l() * 4 }; m.hands -= dt; m.eyes -= dt; m.nod -= dt; const c = p.chat;
    if (c && c.says && c.says !== p) {
      if (m.eyes <= 0) { m.away = l() < .16; m.eyes = m.away ? .7 + l() * 1.2 : 2 + l() * 4; m.at = m.away ? this.passer(p) : null; } this.looks(p, m.away ? m.at : this.eyes(c.says)); if (m.nod <= 0) { m.nod = 2.5 + l() * 6; if (!m.away) A.nods(1 + (l() * 2.6 | 0)); } if (m.hands <= 0) this.idles(p, 'listens', m); return; }
    if (c && c.says === p) { m.hands = Math.max(m.hands, 1.5); if (A.busy && !['talks', 'tells', 'shrugs', 'points'].includes(A.busy)) A.lets_go(); this.looks(p, c.at ? this.eyes(c.at) : null); if (m.nod <= 0) { m.nod = 1 + l() * 2; A.nods(1); } return; }
    // Alone, or watching: what there is to see, somebody going by, or nothing much.
    if (m.eyes <= 0) { const u = l(), t = sees && sees(p); m.sees = t && u < .72; m.at = m.sees ? null : u < .9 ? this.passer(p) : null; m.eyes = m.sees ? 4 + l() * 9 : 1.2 + l() * 2.5; }
    if (m.hands <= 0) this.idles(p, does, m); const down = A.busy === 'phone' || A.busy === 'watch' || A.busy === 'photo' && !m.sees; this.looks(p, down ? null : m.sees ? sees(p) : m.at && this.eyes(m.at)); }
  // On their way: mostly where they are going, and before a bend that way first; but there are other people, and things to see.
  strolls(p, dt, { sees = null } = {}) {
    const A = p.alive, l = this.dice, m = p.mind ||= { hands: 1 + l() * 6, eyes: l() * 3, at: null, nod: 1 + l() * 4 }, off = A.going ? A.round(A.way) : 0; if (Math.abs(off) > .22) { A.looks_at(p.x + Math.cos(A.way) * 5, this.eyes(p)[1] - .3, p.z + Math.sin(A.way) * 5); m.eyes = Math.min(m.eyes, .4); m.at = m.sees = null; return; }
    if ((m.eyes -= dt) <= 0) { const u = l(); m.sees = u < .3 && sees && !!sees(p); m.at = !m.sees && u < .55 ? this.passer(p) : null; m.eyes = m.sees || m.at ? .8 + l() * 1.8 : 1.5 + l() * 4; } this.looks(p, m.sees ? sees(p) : m.at && this.eyes(m.at)); }
  idles(p, why, m) { const [name, , a = 0, b = 0] = this.picks(p, STANDS[why]), long = a + this.dice() * (b - a); if (!name) { p.alive.lets_go(); m.hands = long; return; } m.hands = this.does(p, name, long) ? long + 3 + this.dice() * 5 : 1; }
  passer(p) { let best = null, far = 6; for (const o of this.crowd.people) { if (o === p || !o.alive || o.alive.standing && this.dice() < .7) continue; const d = Math.hypot(o.x - p.x, o.z - p.z); if (d < far && Math.abs(p.alive.round(Math.atan2(o.z - p.z, o.x - p.x))) < 1.5) { far = d; best = o; } } return best; }
  looks(p, at) { if (at && at.x !== undefined) at = this.eyes(at); if (at) p.alive.looks_at(...at); else p.alive.looks_away(); }
}
if (typeof module !== 'undefined') module.exports = { Ground, Crowd, Manners, STANDS };
