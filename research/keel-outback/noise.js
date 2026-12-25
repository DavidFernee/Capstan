// The Big Wet: plays what there is to hear. The sounds come from sounds.cap, worked out from what makes them; the notes of what happened where come from
// heard.cap; the player is examples/shroud/menus/web/sound.js. Here is only how loud, from which side and how late each one arrives.
const Noise = (() => {
'use strict';
// By the number heard.cap gives it: which sounds do for it, how loud from two metres, and how far off it is still worth playing.
const KINDS = { 1: [['ak'], 1, 700], 2: [['rifle'], .95, 700], 3: [['pistol'], .8, 500], 4: [['dirt'], .34, 60], 5: [['fall'], .4, 40], 6: [['mud0', 'mud1', 'mud2', 'mud3'], .2, 26], 7: [['floor0', 'floor1', 'floor2'], .22, 26],
  8: [['stair0', 'stair1', 'stair2'], .26, 34], 9: [['fall'], .5, 40], 10: [['door'], .6, 60], 11: [['load'], .3, 16], 12: [['cloth'], .5, 14], 13: [['crack'], .9, 60] };
const AIR = 343, NOTES = 96, EACH = 5, SIREN = [-310, 6, 342];
// Mu-law back to whole numbers.
const wide = text => { const b = atob(text), o = new Int16Array(b.length); for (let i = 0; i < o.length; i++) { const v = b.charCodeAt(i), a = (Math.pow(256, (v & 127) / 127) - 1) / 255 * 32767; o[i] = v & 128 ? a : -a; } return o; };
// s: the page's one player. LIFT: the game against the menus.
const LIFT = 1.5, open = (sounds, s) => {
  for (const [name, [rate, round, , text]] of Object.entries(sounds)) if (name === 'room') s.room(rate, wide(text), 0); else s.add(name, rate, !!round, wide(text));
  const loop = {}; for (const n of ['rain', 'tin', 'wind', 'siren', 'idle', 'pull', 'track']) loop[n] = s.loop(n);
  let read = 0, game = null, count = 0, roof = -1;
  // Nearest pair of ears, of one or two on the same speakers.
  const from = (g, at) => { let best = null; for (let p = 0; p < g.players; p++) { const v = g.view(p); if (!v) continue; const d = at.map((a, i) => a - v.eye[i]), r = Math.hypot(...d); if (!best || r < best.r) best = { r, pan: r < .8 ? 0 : (d[0] * v.right[0] + d[1] * v.right[1] + d[2] * v.right[2]) / r * (g.players > 1 ? .35 : .75) }; } return best; };
  // An ear hears ten times the push as about twice as loud, and a speaker has far less room than the air: so less than one over the distance.
  const less = r => Math.pow(2 / Math.max(r, 2), .72);
  return { get played() { return count; },
    // Once a tick, after the game's own step.
    tick(g, camp) { const made = g.get(0, 40); if (made < read || g !== game) { read = made; game = g; }
      if (read < made - NOTES) read = made - NOTES; const due = [];
      for (; read < made; read++) { const k = 64 + read % NOTES * EACH, kind = KINDS[g.get(0, k)]; if (!kind) continue; const e = from(g, [1, 2, 3].map(i => g.get(0, k + i) / 1000)); if (!e || e.r > kind[2]) continue; due.push([kind[1] * less(e.r) * g.get(0, k + 4) / 1000, kind[0], e]); }
      due.sort((a, b) => b[0] - a[0]); for (const [loud, names, e] of due.slice(0, 8)) { if (loud < .004) break; count++; s.play(names[Math.floor(Math.random() * names.length)], { loud: loud * LIFT, pan: e.pan, delay: e.r / AIR, rate: .94 + Math.random() * .12 }); }
      if (g.ticks % 6) return;
      let under = 0; if (camp) for (let p = 0; p < g.players; p++) under += g.get(p, 31) / g.players;
      if (under !== roof) s.room(0, null, (roof = under) * .16);       // bare walls answer; the open does not
      const wet = camp ? 1 : 0; loop.rain.set({ loud: LIFT * wet * (.30 - .22 * under), over: .3 }); loop.tin.set({ loud: LIFT * wet * under * .42, over: .3 }); loop.wind.set({ loud: LIFT * (camp ? .30 - .18 * under : .10), over: .6 });
      const w = camp && g.get(0, 26) ? from(g, SIREN) : null; loop.siren.set(w && w.r < 700 ? { loud: LIFT * .32 * Math.pow(12 / Math.max(w.r, 12), .72) * (1 - .5 * under), pan: w.pan, over: .4 } : { loud: 0, over: 1 });
      const runs = !camp || g.get(0, 8) >= 5, e = runs && from(g, [41, 42, 43].map(k => g.get(0, k) / 1000));
      if (e) { const near = Math.pow(5 / Math.max(e.r, 5), .8), turns = g.get(0, 44), pull = g.get(0, 45) / 1000, fast = Math.min(g.get(0, 0) / 60, 1), high = Math.min(1, Math.max(pull, (turns - 800) / 900));
        loop.idle.set({ loud: LIFT * near * .55 * (1 - .8 * high), rate: turns / 750, pan: e.pan * .4, over: .12 }); loop.pull.set({ loud: LIFT * near * high * (.42 + .34 * pull), rate: turns / 1700, pan: e.pan * .4, over: .12 }); loop.track.set({ loud: LIFT * near * fast * .5, rate: .7 + fast * .5, over: .2 }); }
      else for (const n of ['idle', 'pull', 'track']) loop[n].set({ loud: 0 }); },
    // Lightning so many metres off: seen now, heard when it gets here.
    bolt(away, under) { const i = away < 900 ? 0 : away < 1700 ? 1 : 2; s.play('thunder' + i, { loud: LIFT * (.75 - away / 6000) * (under ? .7 : 1), delay: away / AIR, rate: .92 + Math.random() * .16 }); },
    // Paused: what goes on and on stops. The next tick brings it back.
    still() { roof = -1; for (const l of Object.values(loop)) l.set({ loud: 0, over: .3 }); } };
};
return { open };
})();
