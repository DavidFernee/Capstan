// Keel rowing, the page: the crews. How fast a boat goes at every moment comes from lib/stroke, a stroke at a time (strokes.json); this only decides where on the river she is and what the cox asks for.
const COURSE = [[-338, -51], [-300, -54.5], [-250, -57], [-200, -62], [-150, -65], [-100, -67], [-50, -62], [0, -47], [45, -30], [92, -4], [135, 32], [172, 74], [205, 118], [240, 166]];
const course = (() => { const p = [], n = COURSE.length; for (let i = 0; i + 1 < n; i++) for (let k = 0; k < 24; k++) { const t = k / 24, a = COURSE[Math.max(i - 1, 0)], b = COURSE[i], c = COURSE[i + 1], d = COURSE[Math.min(i + 2, n - 1)]; p.push([0, 1].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t))); } p.push(COURSE[n - 1]); const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, s, long: s[s.length - 1] }; })();
function placeOn(s) { s = Math.max(0, Math.min(course.long - .01, s)); let a = 0, b = course.s.length - 1; while (b - a > 1) { const m = a + b >> 1; course.s[m] <= s ? a = m : b = m; } const t = (s - course.s[a]) / (course.s[b] - course.s[a]), p = course.p[a], q = course.p[b], l = Math.hypot(q[0] - p[0], q[1] - p[1]); return { x: p[0] + (q[0] - p[0]) * t, z: p[1] + (q[1] - p[1]) * t, dx: (q[0] - p[0]) / l, dz: (q[1] - p[1]) / l }; }
const smooth = t => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const TURN = 65536;
// who: which of the people sits in each seat, the stroke first, nobody twice; cox: who steers; lane: metres to her right of the middle of the river, so that an oar's length of water is left between them; stop: how far short of the end of the course she turns; stiff: seconds she takes to turn about.
const CREWS = [
  { name: 'Eight', boat: 2, men: 1, who: [0, 1, 2, 3, 4, 5, 6, 7], cox: 14, stop: 0, lane: 6, s: 292, dir: -1, rate: 27, stiff: 46 },
  { name: 'Coxed four', boat: 1, men: 0, who: [8, 9, 10, 11], cox: 15, stop: 31, lane: 13.5, s: 150, dir: 1, rate: 27, stiff: 36 },
  { name: 'Single, men', boat: 0, men: 1, who: [12], stop: 58, lane: 20.5, s: 205, dir: 1, rate: 22.5, stiff: 20 },
  { name: 'Single, women', boat: 0, men: 0, who: [13], stop: 80, lane: 20.5, s: 330, dir: -1, rate: 22.5, stiff: 20 }];
class Crew {
  constructor(d, strokes, boats) { Object.assign(this, d); this.want = d.rate; this.all = strokes.filter(k => k.boat === d.boat && k.men === d.men && !k.part).sort((a, b) => a.rate - b.rate); this.parts = strokes.filter(k => k.boat === d.boat && k.men === d.men && k.part); this.drill = 'row'; this.rest = 0; this.gain = 1; this.info = boats[d.boat]; this.long = this.info[7] / 1000; this.now = this.all[1]; this.t = 0; this.state = 'row'; this.v = this.now.speed / 1000; this.side = 1; this.begun = 0; this.puddles = []; this.last = 0; this.pose = { turn: 0, wet: 0, roll: 0, pull: 0 }; const p = placeOn(this.s); this.off = this.lane * this.dir; this.head = Math.atan2(p.dz * this.dir, p.dx * this.dir); this.move(); }
  // Where her middle is and which way her bow points.
  move() { const p = placeOn(this.s); this.x = p.x - p.dz * this.off; this.z = p.z + p.dx * this.off; this.dx = Math.cos(this.head); this.dz = Math.sin(this.head); }
  nearest(rate) { return this.all.reduce((a, b) => Math.abs(b.rate - rate) < Math.abs(a.rate - rate) ? b : a); }
  // Whoever is in the way: turning about anywhere near ahead, or going the same way, slower, in the same water. How far off, or nothing.
  ahead(others) { let least = 1e9; for (const o of others) if (o !== this) { const on = (o.s - this.s) * this.dir - (o.long + this.long) / 2; if (on < -this.long) continue; if (o.state === 'spin' ? true : o.dir === this.dir && Math.abs(o.lane - this.lane) < 5) least = Math.min(least, on); } return least; }
  way() { return this.v * this.v / 1.04 + this.v * 1.6; }                                    // how far she runs on once the blades go in to stop her
  clear(others) { return others.every(o => o === this || Math.abs(o.s - this.s) > (o.long + this.long) / 2 + o.way() + (o.state === 'row' ? 14 + o.v * 9 : 4)); }
  live(dt, others = []) {
    const left = (this.dir > 0 ? course.long - this.s : this.s) - this.stop; const was = this.pose.wet; this.was = { k: this.now, t: this.t };
    if (this.state === 'row') {
      if (this.rest > 0) { this.rest -= dt; this.v -= this.v * this.v * this.now.drag / this.now.mass * dt; this.s += this.dir * this.v * dt; this.move(); if (this.rest <= 0) this.t += 1; return; }      // a pause with the hands away and the body over: she runs on, and only the water slows her
      const k = this.now, at = k.drive + (k.ms - k.drive) * .24, before = this.t; this.t += dt * 1000; if (this.drill === 'pause' && before < at && this.t >= at) { this.t = at; this.rest = 1.2; }
      const i = Math.min(Math.floor(this.t / 20), k.m.length - 1), a = k.m[i], b = k.m[Math.min(i + 1, k.m.length - 1)], f = Math.min(this.t / 20 - i, 1), mix = j => a[j] + (b[j] - a[j]) * f; const along = mix(3) / 1000; this.s += this.dir * Math.max(0, along - this.last) * this.gain; this.last = along; this.v = mix(2) / 1000 * this.gain;
      // the blade is turned flat as it comes out and square again before the catch
      const back = (this.t - k.drive) / (k.ms - k.drive); this.pose = { turn: mix(0), wet: mix(1) / 1000, pull: mix(4), roll: back < 0 || this.drill === 'square' ? 0 : smooth(back / .16) * (1 - smooth((back - .68) / .24)) };
      const p = placeOn(this.s); let to = Math.atan2(p.dz * this.dir, p.dx * this.dir) - this.head; to = Math.atan2(Math.sin(to), Math.cos(to)); this.head += to * Math.min(1, dt * .8);
      if (this.t >= k.ms) { this.t -= k.ms; this.last = 0; this.gain = Math.min(1, this.gain + .2); const part = ['', 'arms', 'body', 'half'].indexOf(this.drill), i = Math.max(this.all.indexOf(k), 0), j = this.all.indexOf(this.nearest(this.want)); this.now = part > 0 ? this.parts[part - 1] : this.all[i + Math.sign(j - i)]; const gap = this.ahead(others), end = left < this.way() + 8; if (end || gap < this.way() + this.v * 4.6 + 10) { this.state = 'hold'; this.begun = 0; this.wait = !end; } else if (gap < 45 && !part) this.now = this.all[0]; }
      this.watch(was);
    } else if (this.state === 'hold') {                                                      // blades in, and the water stops her
      this.begun += dt; const to = { turn: 900, wet: smooth((this.begun - .6) / .8), roll: .0, pull: 0 }; for (const q in to) this.pose[q] += (to[q] - this.pose[q]) * Math.min(1, dt * 3); this.v = Math.max(0, this.v - dt * (.02 + .5 * this.pose.wet)); this.s += this.dir * this.v * dt; if (this.v < .12 && this.wait) { this.v = 0; if (this.ahead(others) > 25) this.go(); } else if (this.v < .12 && this.clear(others)) { this.state = 'spin'; this.begun = 0; this.from = this.head; this.offs = [this.off, -this.off]; this.v = 0; }
    } else {                                                                                 // one side rows short while the other sits still, and round she comes
      this.begun += dt; const u = this.begun / this.stiff; this.head = this.from + Math.PI * (u < 1 ? .5 - .5 * Math.cos(Math.PI * (u * .75 + .25 * smooth(u))) : 1) * -this.dir * -1; this.off = this.offs[0] + (this.offs[1] - this.offs[0]) * smooth((u - .1) / .8);
      const c = this.begun * 1000 % 3000, drive = c < 1100, w = drive ? smooth(c / 1100) : 1 - smooth((c - 1100) / 1900), lo = this.now.from_ * .25, hi = this.now.to * .9; this.pose = { turn: lo + (hi - lo) * w, wet: drive ? smooth(c / 160) * (1 - smooth((c - 950) / 150)) : 0, roll: drive ? 0 : smooth((c - 1100) / 250) * (1 - smooth((c - 2500) / 400)), pull: 0, one: true }; this.watch(was);
      if (u >= 1) { this.dir = -this.dir; this.off = this.lane * this.dir; this.state = 'hold'; this.wait = true; this.begun = 9; }
    }
    this.move();
  }
  go() { this.state = 'row'; this.gain = .2;                                             // from rest she is brought up to her pace over four strokes, which is a guess: lib/stroke only knows boats already going
    this.now = this.all[0]; this.t = this.now.drive + 200; this.last = this.now.m[Math.floor(this.t / 20)][3] / 1000; }
  // Every blade that comes out leaves a swirl where it was.
  watch(was) { this.left = was > .5 && this.pose.wet <= .5; }
}
