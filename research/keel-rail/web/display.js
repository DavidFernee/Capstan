// What is written over the picture while the train is driven: Shroud's display for this line (examples/shroud/huds/rail.cap, in hud.js). This only tells it how things stand.
// If it cannot be shown, `up` stays null and the page's plain boxes are there instead.
'use strict';
const Display = {
  up: null, buttons: { 1: 'eye', 2: 'hush', 3: 'hold', 4: 'leave', 5: 'hand', 6: 'doors', 7: 'horn', 8: 'stop_now' },
  async open() {
    if (typeof Hud === 'undefined') return; Hud.letters('Rail').catch(e => console.error(e));
    try { this.up = await Hud.open({ over: $('drawn'), touch: phone, pressed: 23, tint: [.02, .05, .08], spots: Object.fromEntries(Object.entries(this.buttons).map(([k, i]) => [k, $(i)])), failed: () => this.gone() }); document.body.classList.add('drawn'); } catch (e) { console.error(e); this.gone(); }
  },
  gone() { this.up = null; document.body.classList.remove('drawn'); for (const i of Object.values(this.buttons)) $(i).removeAttribute('style'); },
  // After a crash every brake is full on and the driver has nothing left to do. Every frame. words: what to do now, with [keys] and *what matters* marked.
  tell(s, words, dt) {
    const h = this.up; if (!h) return; const on = G.mode === 'drive'; h.show(on); if (!on) return; const R = G.rules, i = Math.min(s.next, R.stops.length - 1), q = R.stops[i], kmh = s.speed * 3.6, noon = 17 * 3600 + 32 * 60 + (G.before || 0);
    const k = R.signals.findIndex(p => p > s.at), c = R.limits.find(l => l[0] > s.at && Math.round(l[1]) !== Math.round(s.limit)), near = c && c[0] - s.at < Math.max(400, s.speed * 25), from = i ? s.at + s.left - R.stops[i - 1].to : 1, standing = s.stage === BOARDING || s.stage === CLOSING;
    // Where she comes to rest if the handle stays as it is: her speed, and how hard she is being held back now.
    const slowing = Math.max(0, -s.felt), rest = s.speed < .05 ? -s.left : slowing > .04 ? s.speed * s.speed / 2 / slowing - s.left : 1e4, work = s.work ?? (s.pull > .5 ? Math.min(1, s.pull / 340) : -Math.min(1, s.brake / 420)), far = (i ? R.stops[i].to - R.stops[i - 1].to : 1) || 1;
    // What stands or runs on the line in front: metres to it, and whether it is a train (0) or a car (1).
    const near_ = [[s.ahead, 0], [G.car ? G.car - .9 - s.at : -1, 1]].filter(q => q[0] >= 0 && s.stage !== WRECK).sort((p, q) => p[0] - q[0])[0];
    const l = { 1: G.view === 0 ? 1 : 2, 2: kmh * 256, 3: s.limit, 4: near ? c[1] : 0, 5: near ? c[0] - s.at : 0, 6: k < 0 ? -1 : s.lights[k], 7: k < 0 ? 0 : R.signals[k] - s.at, 8: s.stage === WRECK ? EMERGENCY : G.own ? s.handle : G.hold, 9: s.stage === WRECK ? -1000 : work * 1000, 10: s.left * 100, 11: Math.max(-1e6, Math.min(1e6, rest * 100)), 12: s.stage === RUNNING && s.left < 190 && s.left > -30 ? 1 : 0, 13: s.seconds - (standing ? q.leave : q.due), 14: noon + s.seconds, 15: noon + (standing ? q.leave : q.due), 16: R.stops.length, 17: i, 18: standing ? 0 : 1000 * Math.max(0, Math.min(1, 1 - s.left / far)), 19: standing ? 1 : 0, 20: G.own ? 0 : s.can_open ? 1 : s.can_shut ? 2 : 0, 21: s.doors > .02 ? 1 : 0, 22: G.own || s.stage === WRECK ? 0 : 1, 24: G.paused ? 1 : 0, 25: G.sound.on ? 0 : 1, 26: s.slipping ? 1 : 0, 27: near_ ? near_[0] : -1, 28: near_ ? near_[1] : 0 };
    for (const [n, v] of Object.entries(l)) h.tell(+n, v); h.word(1, proper(q.name)); h.word(0, words); h.draw(dt);
  },
};
