// Keel sneakers, for a page: squeaks and footfalls set off by how each foot lands, slides and turns. Every sound was worked out beforehand by programs/court_sound; nothing recorded.
//
//   const shoes = new Shoes(context, context.destination); await shoes.load('');          shoes.mp3, shoes.json and hall.mp3 beside the page
//   shoes.ears(eye, right);                                    where the listener is and which way is to the right, metres, y up; once a picture
//   shoes.moment(ms, people);                                  the game's own clock, once a picture, in order. people: [{ id, shoe, hips: [x, y, z], feet: [{ at: [x, y, z], turn }, { ... }] }]
//                                                              shoe: Shoes.BASKETBALL (Court high), HIGH_LEATHER, GUARD_LOW, KNIT_MID, BIG_HIGH or NETBALL; at: the ankle; turn: which way the foot points, radians about the upright
//   shoes.play(kind, shoe, { speed, push, at, loud });         or by hand: kind 'slide', 'turn' or 'step'; speed m/s; push newtons
// A game that jumps, rewinds or stops needs do nothing: a gap in the clock is taken as a fresh start.
//
// WHEN IT SQUEAKS. A shoe holds until the floor is asked for more sideways push than it can give, as a share of the weight on it. A body that slows, turns or sets off by a m/s2 asks for a / 9.81. Shoes grip by 0.7
// to 0.95 of the weight on a clean court (squeak.cap has the sources), and hardly ever evenly, so each landing draws its own limit from 0.7 to 1.1 (SUPPOSED), and past that the foot slides and squeaks. Held
// against sixteen people of the netball quarter that is some two or three squeaks a second, about what a clip of a real court has.
'use strict';
class Shoes {
  constructor(context, out) { this.to = context; this.sounds = []; this.who = new Map(); this.eye = [0, 1.6, 0]; this.right = [1, 0, 0]; this.last = -1; this.seed = 1; this.told = null;
    this.master = context.createGain(); this.master.gain.value = 1; this.master.connect(out); this.hall = context.createConvolver(); this.hall.normalize = false; this.hall.connect(this.master); }
  async load(from) {
    const [index, a, b] = await Promise.all([fetch(from + 'shoes.json').then(r => r.json()), ...['shoes.mp3', 'hall.mp3'].map(n => fetch(from + n).then(r => r.arrayBuffer()).then(x => this.to.decodeAudioData(x)))]);
    const h = b.getChannelData(0); for (let i = 0; i < h.length; i++) h[i] *= index.hall; this.hall.buffer = b; this.full = index.full; this.all = a; this.sounds = index.sounds; }
  ears(eye, right) { this.eye = eye; this.right = right; }
  chance() { this.seed = (Math.imul(this.seed, 1103515245) + 12345) & 0x7fffffff; return (this.seed >> 8) / 0x7fffff; }
  // No two pairs are alike: pitch goes as one over the rubber's height, and rubber wears down: pairs are taken to run from new, a tenth thicker than the one worked out, to a sixth thinner.
  static pair(id) { let h = 7; for (const c of String(id)) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; h = Math.imul(h ^ h >>> 15, 2246822519) >>> 0; return .9 + .3 * ((h >>> 8) % 1000) / 1000; }
  // The one worked out nearest to what is asked, and not always the same one.
  nearest(kind, shoe, speed, push) { let best = null, least = 1e9; for (const s of this.sounds) { if (s.kind !== kind || s.shoe !== shoe) continue; const d = Math.abs(s.speed - speed) + Math.abs(s.push - push) / 1200 + this.chance() * .5 + (s === this.was ? 1 : 0); if (d < least) { least = d; best = s; } } this.was = best; return best; }
  play(kind, shoe, { speed = 2.4, push = 1500, at = this.eye, loud = 1, pitch = 1 } = {}) {
    if (this.told) this.told(kind, shoe, speed, push, at); const s = this.all && this.nearest(kind, shoe, speed, push); if (!s) return; if (kind === 'step') loud *= Shoes.THUMP * Math.min(1.5, speed / s.speed); const c = this.to, d = at.map((x, i) => x - this.eye[i]), far = Math.max(1, Math.hypot(...d));
    const from = c.createBufferSource(), near = c.createGain(), room = c.createGain(); from.buffer = this.all; from.playbackRate.value = pitch * (kind === 'step' ? .97 + .06 * this.chance() : .9 + .2 * this.chance());
    // THUMP: microphones on a court are turned down in the bass, or the floor would hide the game. SUPPOSED.
    // A squeak comes from whatever part of the sole happens to slide, with legs and the other shoe in the way or not: from all of it down to a third of the sound. Real ones on one court are as far apart as that. SUPPOSED.
    if (kind !== 'step') loud *= Math.pow(10, -.5 * this.chance());
    // A pascal is a whole swing of the loudspeaker at a metre: loud, and so set down by `QUIET`. The straight sound weakens with distance; what the hall gives back hardly does. Eight metres off, the hall would drown the shoe,
    // and did. Courts are heard through microphones beside the floor that listen one way, so the straight sound is taken as from CLOSER times nearer than the eye.
    const level = loud * this.full * Shoes.QUIET; near.gain.value = level / Math.max(1, far / Shoes.CLOSER); room.gain.value = level * Shoes.ROOM; from.connect(near); from.connect(room); room.connect(this.hall); let end = near;
    if (c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = Math.max(-.8, Math.min(.8, (d[0] * this.right[0] + d[1] * this.right[1] + d[2] * this.right[2]) / far)); near.connect(p); end = p; }
    end.connect(this.master); from.start(c.currentTime + far / 343, Math.max(0, s.at - .01), s.long + .03); from.onended = () => { near.disconnect(); room.disconnect(); }; }
  moment(ms, people) {
    const gap = ms - this.last; if (gap <= 0 || gap > 200) this.who.clear(); this.last = ms;
    for (const p of people) { let m = this.who.get(p.id); if (!m) this.who.set(p.id, m = { hips: [], feet: [{}, {}], pitch: Shoes.pair(p.id) });
      m.hips.push([ms, p.hips[0], p.hips[1], p.hips[2]]); while (m.hips.length > 2 && ms - m.hips[1][0] >= 240) m.hips.shift();
      p.feet.forEach((f, i) => this.foot(ms, p, m, f, m.feet[i])); } }
  // How fast the hips went between two moments, level with the floor, from what has been kept.
  static going(h, a, b) { const at = t => { let i = h.length - 2; while (i > 0 && h[i][0] > t) i--; const p = h[i], q = h[i + 1], u = Math.max(0, Math.min(1, (t - p[0]) / (q[0] - p[0]))); return [p[1] + (q[1] - p[1]) * u, p[3] + (q[3] - p[3]) * u]; }; const p = at(a), q = at(b), s = (b - a) / 1000; return [(q[0] - p[0]) / s, (q[1] - p[1]) / s]; }
  // An easy running step is set down softly, for the foot rolls and the ankle gives; a hard landing is not. So the speed at which the sole meets the floor grows as the square of the ankle's. SUPPOSED.
  foot(ms, p, m, f, k) {
    const y = f.at[1]; if (k.y === undefined) { Object.assign(k, { y, low: y, ms, turn: f.turn, down: true, fall: 0, quiet: ms, spun: 0 }); return; }
    const dt = (ms - k.ms) / 1000, fall = (k.y - y) / dt; let turned = f.turn - k.turn; turned -= Math.round(turned / 6.2831853) * 6.2831853;
    // The lowest the ankle has lately been is where it stands; that creeps up, in case it was once too low.
    k.low = Math.min(y, k.low + dt * .01); const up = y - k.low;
    if (k.down) { if (up > .05) { k.down = false; k.fall = 0; } } else { k.fall = Math.max(fall, k.fall * .8); if (up < .025) { k.down = true; k.landed = ms; k.asks = true; k.holds = .8 + .5 * this.chance(); const v = Math.max(.4, Math.min(2.6, k.fall)); this.play('step', p.shoe, { speed: Math.min(1.6, .22 * v * v), push: 700 + 650 * v, at: f.at, pitch: Math.sqrt(m.pitch) }); } }
    const h = m.hips, long_ = h.length > 2 && h[h.length - 1][0] - h[0][0] > 150;
    // From 50 to 170 ms after it lands, while the body's weight is on it: does the body ask too much?
    if (k.asks && (!k.down || ms - k.landed > 170)) k.asks = false;
    if (k.asks && ms - k.landed >= 50) { if (long_ && ms > k.quiet) { const a = Shoes.going(h, ms - 200, ms - 100), b = Shoes.going(h, ms - 100, ms), need = Math.hypot(b[0] - a[0], b[1] - a[1]) / .1 / 9.81, holds = k.holds;
        if (need > holds && need < 4) { const was = Math.hypot(...a); k.asks = false; k.quiet = ms + 260; this.play('slide', p.shoe, { speed: Math.max(2, Math.min(3.2, 1.6 + was * .25 + (need - holds))), push: 1000 + 900 * Math.min(1, need), at: f.at, pitch: m.pitch }); } } }
    // A foot that stays down and turns: its heel sweeps round the ball of the foot, a fifth of a metre off.
    const by = 1 - Math.exp(-dt / .06); k.spun = k.down && dt > 0 ? k.spun * (1 - by) + by * Math.abs(turned) / dt : 0;
    if (k.down && ms - (k.landed || 0) > 60 && ms > k.quiet && k.spun * .2 > 1.1 + .5 * this.chance()) { k.quiet = ms + 380; this.play('turn', p.shoe, { speed: k.spun * .2, push: 1400, at: f.at, pitch: m.pitch }); }
    k.y = y; k.ms = ms; k.turn = f.turn; }
}
Shoes.BASKETBALL = 0; Shoes.NETBALL = 1; Shoes.HIGH_LEATHER = 10; Shoes.GUARD_LOW = 11; Shoes.KNIT_MID = 12; Shoes.BIG_HIGH = 13; Shoes.QUIET = .5; Shoes.CLOSER = 5; Shoes.THUMP = .07; Shoes.ROOM = .9;
if (typeof module !== 'undefined') module.exports = { Shoes };
