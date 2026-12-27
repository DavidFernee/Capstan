// What is written over the picture while she flies: Shroud's display for First Solo (examples/shroud/huds/solo.cap, in hud.js). This only tells it how things stand.
// If it cannot be shown, `up` stays null and the page's plain boxes are there instead.
'use strict';
const Display = {
  up: null,
  async open() {
    if (typeof Hud === 'undefined') return; Hud.letters('Solo').catch(e => console.error(e));
    try { this.up = await Hud.open({ over: $('drawn'), touch: finger, pressed: 28, tint: [.02, .05, .08], spots: { 1: $('eye'), 2: $('hush'), 3: $('stop'), 4: $('power'), 5: $('legs'), 6: $('flap'), 7: $('hold'), 8: $('stick') }, failed: () => this.gone() }); document.body.classList.add('drawn'); } catch (e) { console.error(e); this.gone(); }
  },
  gone() { this.up = null; document.body.classList.remove('drawn'); for (const i of ['eye', 'hush', 'stop', 'power', 'legs', 'flap', 'hold', 'stick']) $(i).removeAttribute('style'); },
  // eye, way and over: where the picture is seen from, which way, and what is up; field: how tall the view is, as an angle.
  tell(s, p, seen, outer, words, dt) {
    const h = this.up; if (!h) return; const on = playing && !front && !wreck; h.show(on); if (!on) return; const v = V, turns = 65536 / (2 * Math.PI), right = v.unit(v.cross(seen.way, seen.over)), up = v.cross(right, seen.way), half = innerHeight * Math.min(devicePixelRatio || 1, 3) / 2 * 16 / Math.tan(seen.field / 2);
    const at = place => { const d = v.add(place, seen.eye, -1), ahead = v.dot(d, seen.way), k = half / (Math.abs(ahead) < .01 ? .01 : ahead), lim = q => clamp(q, -2e6, 2e6); return { x: lim(v.dot(d, right) * k), y: lim(-v.dot(d, up) * k), behind: ahead <= 0 }; };
    const g = s.stage === OUTWARD || s.stage === READY ? gates[s.gate] : null, ring = g ? at(g) : null, fast = p.air > 15 && outer, path = fast ? at(v.add(p.place, p.speed, 12)) : null;
    const tell = (l) => { for (const [k, q] of Object.entries(l)) h.tell(+k, q); };
    tell({ 1: outer ? 2 : 1, 2: p.air / .514444 * 256, 3: p.place[1] / .3048 * 256, 4: p.speed[1] / .3048 * 60, 5: Math.asin(clamp(-p.back[1], -1, 1)) * turns, 6: Math.atan2(p.left[1], p.up[1]) * turns, 8: s.throttle, 9: p.power * 1000, 10: p.flaps * 1000, 11: p.gear * 1000, 12: hands.brake > 0 ? 1 : 0, 13: s.stalled ? 1 : 0 });
    tell({ 16: s.clean, 17: s.close, 14: s.of, 15: Math.min(s.gate, s.of), 18: s.points, 22: g ? Math.hypot(...v.add(g, p.place, -1)) : -1, 25: path && !path.behind ? 1 : 0, 26: thumb.x * 1000, 27: thumb.y * 1000, 29: paused ? 1 : 0, 30: sound.on ? 0 : 1, 31: mode === SHOWN ? 0 : 1, 32: p.high / .3048 });
    if (ring) tell({ 19: ring.x, 20: ring.y, 21: ring.behind ? 1 : 0 }); if (path) tell({ 23: path.x, 24: path.y }); h.word(0, words); h.draw(dt);
  },
};
