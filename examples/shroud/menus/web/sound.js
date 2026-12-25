// Plays what Capstan worked out. No sound is made or kept here, and there is no menu or game in it.
//
//   const s = Sound.open();                                     silent until the first press on the page, as browsers insist
//   s.add('drum', 32000, false, samples);                       samples a second; goes round for ever or not; whole numbers, -32767 to 32767
//   s.play('drum', { loud: .8, pan: -.3, delay: .5, rate: 1 }); once. pan -1 left to 1 right; delay in seconds, for things far off
//   const h = s.loop('rain');  h.set({ loud: .4, pan: 0, rate: 1, over: .2 });  h.stop();      over: seconds a change takes
//   s.loudness(7);  s.room(32000, samples, .5);  s.pause(true);  s.close();                    loudness 0 to 10; room: how a place answers one clap
//
//   const make = await Sound.maker(wasm);  const m = make(which, seed);  s.add(name, m.rate, m.round, m.samples);        from build/menu-sounds.wasm
const Sound = (() => {
'use strict';
const open = () => {
  const kept = new Map(), loops = new Set(), hears = [], C = window.AudioContext || window.webkitAudioContext;
  let c = null, all = null, dry = null, wet = null, hall = null, loud = .7, share = 0, answer = null, still = false, gone = false;
  const slide = (p, v, over = .08) => p.setTargetAtTime(v, c.currentTime, Math.max(.005, over / 3));
  const buffer = (rate, samples) => { const b = new AudioBuffer({ length: Math.max(1, samples.length), numberOfChannels: 1, sampleRate: rate }), d = b.getChannelData(0); for (let i = 0; i < samples.length; i++) d[i] = samples[i] / 32768; return b; };
  // A room must be told in the player's own rate, so it is drawn out to it: a straight line from sample to sample.
  const place = () => { if (!c || !answer) return; const [rate, s] = answer, n = Math.floor(s.length * c.sampleRate / rate), b = new AudioBuffer({ length: Math.max(1, n), numberOfChannels: 1, sampleRate: c.sampleRate }), d = b.getChannelData(0); for (let i = 0; i < n; i++) { const at = i * rate / c.sampleRate, k = Math.floor(at), u = at - k; d[i] = (s[k] * (1 - u) + (s[k + 1] || 0) * u) / 32768; } hall.buffer = b; };
  // The first press: only now may a page be heard.
  const wake = () => { if (gone || !C) return; if (!c) {
      c = new C(); all = c.createGain(); all.gain.value = loud * loud; const hold = c.createDynamicsCompressor(); hold.threshold.value = -9; hold.ratio.value = 8; hold.attack.value = .003; all.connect(hold); hold.connect(c.destination);
      dry = c.createGain(); wet = c.createGain(); wet.gain.value = share; hall = c.createConvolver(); dry.connect(all); dry.connect(hall); hall.connect(wet); wet.connect(all); place(); for (const l of loops) l.begin(); }
    if (c.state !== 'running' && !still && !document.hidden) c.resume().catch(() => {}); };
  const on = (t, n) => { t.addEventListener(n, wake, true); hears.push([t, n]); }; for (const n of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) on(window, n);
  const hide = () => { if (!c) return; if (document.hidden || still) c.suspend().catch(() => {}); else c.resume().catch(() => {}); }; document.addEventListener('visibilitychange', hide);
  if (navigator.userActivation && navigator.userActivation.hasBeenActive) wake();
  const source = (k, round) => { const n = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner ? c.createStereoPanner() : null; n.buffer = k.b; n.loop = round; n.connect(g); if (p) { g.connect(p); p.connect(dry); } else g.connect(dry); return { n, g, p }; };
  return {
    get heard() { return !!c && c.state === 'running'; }, get context() { return c; },
    add(name, rate, round, samples) { if (window.AudioBuffer) kept.set(name, { b: buffer(rate, samples), round }); }, has: name => kept.has(name),
    // Before the first press nothing is waiting to be said: a late bang would be worse than none.
    play(name, o = {}) { const k = kept.get(name); if (!c || !k || gone || c.state !== 'running') return; const s = source(k, false); s.g.gain.value = o.loud ?? 1; if (s.p) s.p.pan.value = Math.max(-1, Math.min(1, o.pan || 0)); s.n.playbackRate.value = o.rate || 1; s.n.start(c.currentTime + (o.delay || 0)); },
    loop(name) { const now = { loud: 0, pan: 0, rate: 1 }; let s = null, ended = false;
      const l = { begin() { const k = kept.get(name); if (s || ended || !c || !k || !now.loud) return; s = source(k, true); s.g.gain.value = 0; s.n.playbackRate.value = now.rate; if (s.p) s.p.pan.value = now.pan; s.n.start(0, Math.random() * k.b.duration); slide(s.g.gain, now.loud, .3); },
        set(o) { Object.assign(now, o); if (!s) { l.begin(); return; } slide(s.g.gain, now.loud, o.over); if (s.p) slide(s.p.pan, Math.max(-1, Math.min(1, now.pan)), o.over); slide(s.n.playbackRate, Math.max(.01, now.rate), o.over); },
        stop(over = .4) { ended = true; loops.delete(l); if (s) { slide(s.g.gain, 0, over); s.n.stop(c.currentTime + over * 2); } } }; loops.add(l); return l; },
    loudness(v) { loud = Math.max(0, Math.min(10, v)) / 10; if (c) slide(all.gain, loud * loud); },
    room(rate, samples, much) { if (samples && window.AudioBuffer) { answer = [rate, samples]; place(); } share = much; if (c) slide(wet.gain, share, .5); },
    pause(v) { still = v; hide(); },
    close(over = .5) { if (gone) return; gone = true; for (const [t, n] of hears) t.removeEventListener(n, wake, true); document.removeEventListener('visibilitychange', hide); for (const l of [...loops]) l.stop(over); if (c) { slide(all.gain, 0, over); setTimeout(() => c.close().catch(() => {}), over * 2000); } },
  };
};
// What sound/noises.cap makes, by number.
const maker = async wasm => { const none = new Proxy({}, { get: () => new Proxy({}, { get: () => () => 0 }) }), { instance } = await WebAssembly.instantiate(wasm, none), w = instance.exports; if (w._initialize) w._initialize();
  return (which, seed = 1) => { const at = w.noise(which, seed), [rate, round, n] = new Int32Array(w.memory.buffer, at, 3); return { rate, round: !!round, samples: new Int16Array(w.memory.buffer, at + 12, n).slice() }; }; };
return { open, maker };
})();
