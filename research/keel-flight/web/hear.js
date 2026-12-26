// Plays what lib/heard.cap works out as she flies: heard.wasm runs beside the page, a fiftieth of a second at a time, and this lays the pieces end to end. No sound is made here.
//
//   const h = await Hear.open(wasm, rate);             rate: the player's own, samples a second. It takes a second or two to get ready, off the page's own thread
//   h.tell({ power: .7, air: 60, outside: false });    how she flies, by the names in TOLD; what is not named stays as it was
//   h.hit(1, Hear.THUMP);  h.fresh();                  she strikes something; she is whole again and idling
//   h.play(context, out);                              as often as the picture is drawn: keeps a little ahead of the ear, into `out`
//   h.quiet();                                         no more, until play() is called again
const Hear = (() => {
'use strict';
const TOLD = ['power', 'air', 'along', 'legs', 'flaps', 'torn', 'ground', 'scrape', 'outside', 'off', 'stopped'], PIECE = 50;
// The worker, whole: it is sent as text, so it can use nothing from outside itself.
// A cockpit is a thousand times stronger in a crash than when idling, more than a small speaker can do. As an ear does, this turns itself down in a din, at once, and up again slowly: 10 dB more of it is heard as 5 or so. What is still
// too much is rounded off.
const work = port => {
  let w = null, rate = 48000, level = 1;
  const make = n => { const l = w.memory.buffer, s = new Float32Array(l, w.h_run(n), n * 2); let sum = 0; for (let i = 0; i < n * 2; i++) sum += s[i] * s[i]; const loud = Math.sqrt(sum / n / 2), was = level; level += (loud - level) * (1 - Math.exp(-n / rate / (loud > level ? .02 : 1.2))); const g0 = Math.pow(Math.max(was, .02) / 3, -.45) / 14, g1 = Math.pow(Math.max(level, .02) / 3, -.45) / 14, a = new Float32Array(n), b = new Float32Array(n);
    for (let i = 0; i < n; i++) { const g = g0 + (g1 - g0) * i / n; a[i] = Math.tanh(s[i * 2] * g); b[i] = Math.tanh(s[i * 2 + 1] * g); } return [a, b, loud]; };
  port.onmessage = async ({ data: d }) => {
    if (d.wasm) { try { const none = () => 0, m = await WebAssembly.compile(d.wasm), needs = {}; for (const i of WebAssembly.Module.imports(m)) (needs[i.module] ||= {})[i.name] = none; w = (await WebAssembly.instantiate(m, needs)).exports; if (w._initialize) w._initialize(); rate = d.rate; w.h_new(rate, 7); port.postMessage({ ready: true }); } catch (e) { port.postMessage({ wrong: String(e) }); } return; }
    if (!w) return; if (d.fresh) w.h_fresh(); if (d.told) { new Float32Array(w.memory.buffer, w.h_in(), d.told.length).set(d.told); w.h_set(); } if (d.hit) w.h_hit(d.hit[0], d.hit[1]);
    if (d.make) { try { const [a, b, loud] = make(d.make); port.postMessage({ a, b, loud, at: d.at, turns: w.h_turns(0) }, [a.buffer, b.buffer]); } catch (e) { port.postMessage({ wrong: `${e} at ${w.h_where()}` }); w = null; } }
  };
};
// Where a page may not start a worker, the same work is done on the page's own thread.
const beside = () => new Worker(URL.createObjectURL(new Blob([`(${work})(self)`], { type: 'text/javascript' })));
const here = () => { const hand = { onmessage: null, onerror: null }, port = { onmessage: null, postMessage: d => setTimeout(() => hand.onmessage({ data: d })) }; hand.postMessage = d => setTimeout(() => port.onmessage({ data: d })); work(port); return hand; };
const open = (wasm, rate) => { let w; try { w = beside(); } catch { return begin(wasm, rate, here()); } return begin(wasm, rate, w).catch(e => { console.error(e); return begin(wasm, rate, here()); }); };
const begin = (wasm, rate, hand) => new Promise((good, bad) => {
  const now = { power: 0, air: 0, along: 0, legs: 1, flaps: 0, torn: 0, ground: 1, scrape: 0, outside: false, off: 15, stopped: false }, n = Math.round(rate / PIECE);
  let next = 0, asked = 0, ahead = .10, run = 0, going = false, context = null, out = null, ended = false;
  const h = {
    loud: 0, turns: 0, pieces: 0, gaps: 0, get ahead() { return ahead; },
    tell(o) { Object.assign(now, o); hand.postMessage({ told: Float32Array.from(TOLD, k => +now[k]) }); }, hit(hard, kind) { hand.postMessage({ hit: [hard, kind] }); }, fresh() { hand.postMessage({ fresh: true }); },
    play(c, to) { if (ended || !c || c.state !== 'running') return; context = c; out = to; if (!going) { going = true; run++; next = 0; asked = 0; } ask(); },
    quiet() { going = false; }, piece: k => new Promise(r => { h.once = r; hand.postMessage({ make: k, at: -1 }); }),
  };
  const ask = () => { while (going && Math.max(next, context.currentTime) + asked / PIECE < context.currentTime + ahead) { asked++; hand.postMessage({ make: n, at: run }); } };
  hand.onmessage = ({ data: d }) => {
    if (d.ready) { good(h); return; } if (d.wrong) { ended = true; going = false; console.error('the sound stopped itself', d.wrong); bad(new Error(d.wrong)); return; }
    h.loud = d.loud; h.turns = d.turns; if (d.at === -1) { h.once(d); return; } if (d.at !== run || !going) return; asked--; h.pieces++;
    // Late: a gap has been heard already, so keep further ahead from now on. The first piece is never late.
    const t = context.currentTime; if (next < t + .002) { if (next) { h.gaps++; ahead = Math.min(ahead + .04, .4); } next = t + .02; }
    const b = context.createBuffer(2, d.a.length, rate), s = context.createBufferSource(); b.copyToChannel(d.a, 0); b.copyToChannel(d.b, 1); s.buffer = b; s.connect(out); s.start(next); next += d.a.length / rate; ask();
  };
  hand.onerror = e => { ended = true; bad(new Error(e.message)); }; const copy = wasm.slice().buffer; hand.postMessage({ wasm: copy, rate }, [copy]);
});
return { open, begin, here, CRUMPLE: 0, SPLASH: 1, THUMP: 2, CLUNK: 3 };
})();
