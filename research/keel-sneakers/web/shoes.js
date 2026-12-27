// Keel sneakers, for a page: squeaks and footfalls set off by how each foot lands, slides and turns. Every sound was worked out beforehand by programs/court_sound; nothing recorded.
//
//   const shoes = new Shoes(context, context.destination); await shoes.load('');          shoes.mp3, shoes.json and hall.mp3 beside the page
//   shoes.ears(eye, right);                                    where the listener is and which way is to the right, metres, y up; once a picture
//   shoes.moment(ms, people);                                  the game's own clock, once a picture, in order. people: [{ id, shoe, hips: [x, y, z], feet: [{ at: [x, y, z], turn }, { ... }], kg }]
//                                                              shoe: Shoes.BASKETBALL (Court high), HIGH_LEATHER, GUARD_LOW, KNIT_MID, BIG_HIGH or NETBALL; at: the ankle; turn: which way the foot points, radians about the upright; kg: what they weigh, 75 if left out
//   shoes.air();                                             a hall is never quite silent: leave out if the game has its own crowd or air
//   shoes.play(kind, shoe, { speed, push, at, loud });         or by hand: kind 'slide', 'turn' or 'step'; speed m/s, or for a slide `ask`, 1 to 1.45; push newtons
// A game that jumps, rewinds or stops needs do nothing: a gap in the clock is taken as a fresh start.
//
// WHEN IT SQUEAKS. Seldom: only when a shoe slides, and it slides only when the body asks the floor for more push along it than the rubber can give. What a body asks is worked out from how its hips slow, turn or set off: a m/s2 takes a / 9.81 of
// its weight along the floor. An easy running step asks 0.2 to 0.5, a hard stop or a turn 0.7 to 0.9; measured cuts ask 0.53 to 0.77 of the load at that moment, 0.74 give or take 0.20 at their worst. A clean court gives 0.785
// (squeak.cap): past that a shoe starts to slip, but so slowly at first that it makes no sound, and only from LETS_GO on is there anything to play. A step does not press down by just the body's need: it varies by some 17 in 100 from step to
// step, and from pair to pair as much again (SUPPOSED, within the measured spread). How far past the grip it was picks the slide, worked out from that push, that load, the rubber's own grip and the leg: just past it the shoe slips under 4 cm and
// chirps faintly; well past it 8 cm at 1.6 m/s, some 40 dB louder. PEAKS: what is seen of the hips is their change over a tenth of a second, and the push at its height is more than that: by 15 in 100 (SUPPOSED). ASKS_MOST: nobody leans further than they can stand up again from.
// Real practices, by the same count: 12 and 19 clear squeaks a minute, unevenly spaced, and a few dozen faint ones.
'use strict';
class Shoes {
  constructor(context, out) { this.to = context; this.sounds = []; this.who = new Map(); this.eye = [0, 1.6, 0]; this.right = [1, 0, 0]; this.last = -1; this.seed = 1; this.told = null;
    this.master = context.createGain(); this.master.gain.value = 1; this.master.connect(out); this.hall = context.createConvolver(); this.hall.normalize = false; this.hall.connect(this.master); }
  async load(from) {
    const [index, a, b] = await Promise.all([fetch(from + 'shoes.json').then(r => r.json()), ...['shoes.mp3', 'hall.mp3'].map(n => fetch(from + n).then(r => r.arrayBuffer()).then(x => this.to.decodeAudioData(x)))]);
    const h = b.getChannelData(0); for (let i = 0; i < h.length; i++) h[i] *= index.hall; this.hall.buffer = b; this.full = index.full; this.all = a; this.sounds = index.sounds; }
  // The hall's own quiet: fans and pipes, a rush that falls 6 dB an octave above 200 a second. For a page that has no crowd of its own; `loud` 1 is some 40 dB under the footfalls. Returns what stops it. A quiet made up, not worked out.
  air(loud = 1) {
    const c = this.to, b = c.createBuffer(1, 6 * c.sampleRate, c.sampleRate), x = b.getChannelData(0); let r = 9, low = 0; const by = 1 - Math.exp(-2 * Math.PI * 200 / c.sampleRate); for (let i = 0; i < x.length; i++) { r = (Math.imul(r, 1664525) + 1013904223) | 0; low += by * (r / 2147483648 - low); x[i] = low; }
    const from = c.createBufferSource(), g = c.createGain(); from.buffer = b; from.loop = true; g.gain.value = loud * Shoes.AIR; from.connect(g); g.connect(this.master); from.start(c.currentTime, 0); return () => from.stop(); }
  ears(eye, right) { this.eye = eye; this.right = right; }
  chance() { this.seed = (Math.imul(this.seed, 1103515245) + 12345) & 0x7fffffff; return (this.seed >> 8) / 0x7fffff; }
  // How much more or less than its share a step presses: a bell curve near enough, from six even chances.
  varies() { let s = -3; for (let i = 0; i < 6; i++) s += this.chance(); return Math.exp(Shoes.VARIES * s * 1.414); }
  // No two pairs are alike: pitch goes as one over the rubber's height, and rubber wears down: pairs are taken to run from new, a tenth thicker than the one worked out, to a sixth thinner.
  static pair(id) { let h = 7; for (const c of String(id)) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; h = Math.imul(h ^ h >>> 15, 2246822519) >>> 0; return .9 + .3 * ((h >>> 8) % 1000) / 1000; }
  // Some pairs squeak more than others, cleaner or more worn, whoever is in them: by up to 12 in 100 of what it takes. SUPPOSED.
  static keen(id) { const p = Shoes.pair(id + ' keen'); return 1 + (p - 1.05) * .8; }
  // The one worked out nearest to what is asked, and not always the same one.
  nearest(kind, shoe, speed, push, ask) { let best = null, least = 1e9; for (const s of this.sounds) { if (s.kind !== kind || s.shoe !== shoe) continue; const d = (kind === 'slide' ? Math.abs(s.ask - ask) * 12 : Math.abs(s.speed - speed)) + Math.abs(s.push - push) / 1200 + this.chance() * .5 + (s === this.was ? 1 : 0); if (d < least) { least = d; best = s; } } this.was = best; return best; }
  play(kind, shoe, { speed = 2.4, ask = 1.05, push = 1500, at = this.eye, loud = 1, pitch = 1 } = {}) {
    if (this.told) this.told(kind, shoe, kind === 'slide' ? ask : speed, push, at); const s = this.all && this.nearest(kind, shoe, speed, push, ask); if (!s) return; if (kind === 'step') loud *= Shoes.THUMP * Math.min(1.5, speed / s.speed); const c = this.to, d = at.map((x, i) => x - this.eye[i]), far = Math.max(1, Math.hypot(...d));
    const from = c.createBufferSource(), near = c.createGain(), room = c.createGain(); from.buffer = this.all; from.playbackRate.value = pitch * (kind === 'step' ? .97 + .06 * this.chance() : .9 + .2 * this.chance());
    // THUMP: microphones on a court are turned down in the bass, or the floor would hide the game. SUPPOSED.
    // A squeak comes from whatever part of the sole happens to slide, with legs and the other shoe in the way or not: from all of it down to a half of the sound. SUPPOSED.
    if (kind !== 'step') loud *= Math.pow(10, -.3 * this.chance());
    // A shoe that turns about its ball slides fast only at its far end, where little of the weight is: half the sound of one that slides whole. SUPPOSED.
    if (kind === 'turn') loud *= .5;
    // A pascal is a whole swing of the loudspeaker at a metre: loud, and so set down by `QUIET`. The straight sound weakens with distance; what the hall gives back hardly does. Eight metres off, the hall would drown the shoe,
    // and did. Courts are heard through microphones beside the floor that listen one way, so the straight sound is taken as from CLOSER times nearer than the eye.
    const level = loud * this.full * Shoes.QUIET; near.gain.value = level / Math.max(1, far / Shoes.CLOSER); room.gain.value = level * Shoes.ROOM; from.connect(near); from.connect(room); room.connect(this.hall); let end = near;
    if (c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = Math.max(-.8, Math.min(.8, (d[0] * this.right[0] + d[1] * this.right[1] + d[2] * this.right[2]) / far)); near.connect(p); end = p; }
    end.connect(this.master); from.start(c.currentTime + far / 343, Math.max(0, s.at - .01), s.long + .03); from.onended = () => { near.disconnect(); room.disconnect(); }; }
  moment(ms, people) {
    const gap = ms - this.last; if (gap <= 0 || gap > 200) this.who.clear(); this.last = ms;
    for (const p of people) { let m = this.who.get(p.id); if (!m) this.who.set(p.id, m = { hips: [], feet: [{}, {}], pitch: Shoes.pair(p.id), keen: Shoes.keen(p.id), quiet: 0 });
      m.hips.push([ms, p.hips[0], p.hips[1], p.hips[2]]); while (m.hips.length > 2 && ms - m.hips[1][0] >= 240) m.hips.shift();
      p.feet.forEach((f, i) => this.foot(ms, p, m, f, m.feet[i])); } }
  // How fast the hips went between two moments, level with the floor, from what has been kept.
  static going(h, a, b) { const at = t => { let i = h.length - 2; while (i > 0 && h[i][0] > t) i--; const p = h[i], q = h[i + 1], u = Math.max(0, Math.min(1, (t - p[0]) / (q[0] - p[0]))); return [p[1] + (q[1] - p[1]) * u, p[3] + (q[3] - p[3]) * u]; }; const p = at(a), q = at(b), s = (b - a) / 1000; return [(q[0] - p[0]) / s, (q[1] - p[1]) / s]; }
  // What the body asks of the floor just now, as a share of its weight.
  pressed(h, ms) { if (h.length < 3 || h[h.length - 1][0] - h[0][0] <= 150) return 0; const a = Shoes.going(h, ms - 200, ms - 100), b = Shoes.going(h, ms - 100, ms); return Math.min(Shoes.ASKS_MOST, Math.hypot(b[0] - a[0], b[1] - a[1]) / .1 / 9.81); }
  // An easy running step is set down softly, for the foot rolls and the ankle gives; a hard landing is not. So the speed at which the sole meets the floor grows as the square of the ankle's. SUPPOSED.
  foot(ms, p, m, f, k) {
    const y = f.at[1]; if (k.y === undefined) { Object.assign(k, { y, low: y, ms, turn: f.turn, down: true, fall: 0, spun: 0 }); return; }
    const dt = (ms - k.ms) / 1000, fall = (k.y - y) / dt; let turned = f.turn - k.turn; turned -= Math.round(turned / 6.2831853) * 6.2831853;
    // The lowest the ankle has lately been is where it stands; that creeps up, in case it was once too low.
    k.low = Math.min(y, k.low + dt * .01); const up = y - k.low;
    if (k.down) { if (up > .05) { k.down = false; k.fall = 0; } } else { k.fall = Math.max(fall, k.fall * .8); if (up < .025) { k.down = true; k.landed = ms; k.asks = true; k.most = 0; k.share = this.varies(); const v = Math.max(.4, Math.min(2.6, k.fall)); this.play('step', p.shoe, { speed: Math.min(1.6, .22 * v * v), push: 700 + 650 * v, at: f.at, pitch: Math.sqrt(m.pitch) }); } }
    const h = m.hips, long_ = h.length > 2 && h[h.length - 1][0] - h[0][0] > 150;
    // While the body's weight is on it, from 40 to 180 ms after it lands: the most it asks. It lets go once that has stopped growing.
    if (k.asks && ms - k.landed >= 40 && long_ && ms > m.quiet) {
      const need = this.pressed(h, ms), grows = need > k.most; if (grows) k.most = need;
      if (!grows || need === Shoes.ASKS_MOST || !k.down || ms - k.landed > 180) { const ask = k.most * k.share * m.keen; if (ask > Shoes.LETS_GO) { k.asks = false; m.quiet = ms + 300; this.play('slide', p.shoe, { ask: ask * Shoes.PEAKS, push: (p.kg || 75) * 9.81 * Shoes.LANDS, at: f.at, pitch: m.pitch }); } } }
    if (k.asks && (!k.down || ms - k.landed > 180)) k.asks = false;
    // A foot that stays down and turns: its heel sweeps round the ball of the foot, a fifth of a metre off. Slow turning is silent; what is heard is a foot whipped round, the sooner if the body also swings hard about. How fast is SUPPOSED.
    const by = 1 - Math.exp(-dt / .06); k.spun = k.down && dt > 0 ? k.spun * (1 - by) + by * Math.abs(turned) / dt : 0;
    // It has to last 40 ms; and a foot that whips round quicker than 2.7 m/s at the heel, 13 radians a second, has no weight on it to speak of and is silent too.
    const heel = k.spun * .2; if (!k.down || heel < 1 || heel > 2.7) k.round = heel > 2.7 ? -1e9 : 0; else if (heel > (this.pressed(h, ms) > .5 ? 1.7 : 2)) k.round = (k.round || 0) + dt;
    if (k.round >= .04 && ms - (k.landed || 0) > 60 && ms > m.quiet) { k.round = -1e9; m.quiet = ms + 380; this.play('turn', p.shoe, { speed: heel, push: 1400, at: f.at, pitch: m.pitch }); }
    k.y = y; k.ms = ms; k.turn = f.turn; }
}
Shoes.BASKETBALL = 0; Shoes.NETBALL = 1; Shoes.HIGH_LEATHER = 10; Shoes.GUARD_LOW = 11; Shoes.KNIT_MID = 12; Shoes.BIG_HIGH = 13; Shoes.QUIET = .5; Shoes.CLOSER = 5; Shoes.THUMP = .07; Shoes.AIR = .02; Shoes.ROOM = .9; Shoes.VARIES = .17; Shoes.ASKS_MOST = .95; Shoes.LETS_GO = .84; Shoes.LANDS = 2.4; Shoes.PEAKS = 1.15;
if (typeof module !== 'undefined') module.exports = { Shoes };
