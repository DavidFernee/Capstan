// Keel racing, the page: what is heard. Every sound was worked out beforehand by programs/sound_down.cap, a metre from where it is made. Here each hoof is heard as it lands, from where it lands: later by a second
// in 343 metres, and weaker the further it has come. The crowd is heard the same way, a block of people at a time. Nothing is recorded; only the caller is the device's own voice.
'use strict';
const VOICES = 180, LISTENING = .3;                   // how many voices are in a loop of the crowd; how full a sound of one pascal is played
function hearing(H, bytes, people) {
  let x = null, bus, crowd, on = false, said = '', next = '', voice = null;
  // the crowd, a block of 25 metres at a time
  const blocks = new Map();
  for (let i = 0; i < people.length; i += 4) { const k = Math.floor(people[i] / 25) + ',' + Math.floor(people[i + 2] / 25), b = blocks.get(k) || blocks.set(k, [0, 0, 0, 0]).get(k); b[0] += people[i]; b[1] += people[i + 1]; b[2] += people[i + 2]; b[3]++; }
  const block = [...blocks.values()].map(b => [b[0] / b[3], b[1] / b[3], b[2] / b[3], b[3]]);
  const sound = ([at, n, rate, full]) => { const b = x.createBuffer(1, n, rate), o = b.getChannelData(0), v = new DataView(bytes.buffer, bytes.byteOffset + at, n * 2); for (let i = 0; i < n; i++) o[i] = v.getInt16(i * 2, true) / 32767 * full; return b; };
  const open = () => {
    x = new (window.AudioContext || window.webkitAudioContext)();
    const last = x.createDynamicsCompressor(); last.threshold.value = -18; last.ratio.value = 8; last.attack.value = .001; last.release.value = .2; last.connect(x.destination);
    bus = x.createGain(); bus.gain.value = LISTENING; bus.connect(last);
    for (const k of ['fore', 'hind', 'breath', 'shout', 'talk']) bus[k] = H[k].map(sound);
    // Two ears hear the same people at different moments of what they say, so that they sound all round.
    const ears = x.createChannelMerger(2); ears.connect(bus);
    crowd = ['shout', 'talk'].map(k => [0, 1].map(e => { const s = x.createBufferSource(), g = x.createGain(); s.buffer = bus[k][0]; s.loop = true; g.gain.value = 0; s.connect(g); g.connect(ears, 0, e); s.start(0, e * 2.6); return { s, g: g.gain }; }));
  };
  const plays = (b, at, loud, side, rate) => {
    const s = x.createBufferSource(), g = x.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = loud; s.connect(g);
    if (x.createStereoPanner) { const p = x.createStereoPanner(); p.pan.value = side; g.connect(p); p.connect(bus); } else g.connect(bus);
    s.start(at);
  };
  // ---- the caller ----
  const says = () => {
    if (!on || !next || next === said || !window.speechSynthesis || speechSynthesis.speaking) return;
    said = next; const u = new SpeechSynthesisUtterance(next.replace(/(\d+)½/g, '$1 and a half').replace(/½ a|½/g, 'half a').replace(/(\d+):(\d+)/, '$1 minutes $2')); u.lang = 'en-AU'; u.rate = 1.12;
    voice = voice || speechSynthesis.getVoices().find(v => /en.AU/.test(v.lang)); if (voice) u.voice = voice; u.onend = says; speechSynthesis.speak(u);
  };
  return {
    get on() { return on; }, get context() { return x; }, get bus() { return bus; }, landed: 0,
    turn(to) { on = to; if (on && !x) open(); if (on) x.resume(); else if (x) { x.suspend(); if (window.speechSynthesis) speechSynthesis.cancel(); said = ''; } },
    call(words, can) { next = can ? words : ''; says(); },
    // ear: where it is heard from; right: which way is to its right; dt: how long since the last time, seconds of the race; speed: how fast the race is being shown
    hears(horses, ear, right, dt, speed, stirred) {
      if (!on || !x) return;
      const now = x.currentTime;
      for (const h of horses) {
        const all = h.g === 'stand' ? NaN : h.s / (h.gait.stride / 1000) + h.off * (h.g === 'off' ? 0 : 1), was = h.g === h.trod ? h.steps : NaN, gone = all - was; h.steps = all; h.trod = h.g;
        if (!(gone > 0 && gone < .5) || dt <= 0) continue;
        const d = [h.at[0] - ear[0], h.at[1] - ear[1], h.at[2] - ear[2]], far = Math.max(1.4, Math.hypot(...d)); if (far > 160) continue;
        const side = .8 * clamp((d[0] * right[0] + d[2] * right[2]) / far, -1, 1), lands = H.feet[h.i % 3 + (h.g === 'off' ? '1' : '2')];
        for (let f = 0; f < 4; f++) {
          const to = all - lands[f] / 1000, since = to - Math.floor(to); if (since >= gone) continue;
          const at = now + .06 + Math.max(0, far / 343 - since / gone * dt / speed), one = f < 2 ? bus.fore : bus.hind;
          this.landed++; plays(one[Math.floor(Math.random() * one.length)], at, (.85 + .3 * Math.random()) / far, side, speed * (.95 + .1 * Math.random()));
          if (f === (h.i % 3 === 1 ? 1 : 0) && far < 30) plays(bus.breath[h.i % 3], at, clamp(h.v / 16, 0, 1) / far, side, speed);
        }
      }
      // The people: who is near the leader shouts, and the rest talk. Loudness adds as the square, and falls as the square of how far.
      const sum = [[0, 0], [0, 0]];
      for (const [px, py, pz, n] of block) {
        const d = [px - ear[0], py + 1.4 - ear[1], pz - ear[2]], r2 = Math.max(d[0] * d[0] + d[1] * d[1] + d[2] * d[2], 60), to = clamp((d[0] * right[0] + d[2] * right[2]) / Math.sqrt(r2), -1, 1), up = .7 * stirred[2] * Math.exp(-((px - stirred[0]) ** 2 + (pz - stirred[1]) ** 2) / 9025), q = n / VOICES / r2;
        [up, .3 * (1 - up)].forEach((share, k) => { sum[k][0] += q * share * (1 - .6 * to); sum[k][1] += q * share * (1 + .6 * to); });
      }
      crowd.forEach((ears, k) => ears.forEach((e, i) => { e.g.setTargetAtTime(Math.sqrt(sum[k][i]), now, .25); e.s.playbackRate.value = speed; }));
    }
  };
}
