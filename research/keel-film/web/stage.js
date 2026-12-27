// The film maker's module and the shared renderer, joined: a film in, pictures out. It decides nothing about either.
//
//   const maker = await Maker.open(film_wasm);  maker.make(text, script);  maker.at(12)              shots, or -1
//   const stage = await Stage.open(canvas, scene_wasm);  stage.draw(maker, ms);
const Maker = (() => {
'use strict';
const list = (x, p) => { const n = new Int32Array(x.memory.buffer, p, 1)[0]; return new Int32Array(x.memory.buffer, p + 4, n); };
async function open(wasm) {
  const code = wasm instanceof WebAssembly.Module ? wasm : await WebAssembly.compile(wasm);
  // The only thing that it may ask of the page is something to begin its random numbers with, as every Capstan program does.
  const x = (await WebAssembly.instantiate(code, { wasi_snapshot_preview1: { random_get(p, n) { crypto.getRandomValues(new Uint8Array(x_.memory.buffer, p, n)); return 0; }, proc_exit() { throw Error('stopped'); } } })).exports; let x_ = x; if (x._initialize) x._initialize(); x.open();
  let text = new Uint8Array(0);
  return { x, code,
    // how: 0 a film, 1 a script or a prompt. The text's own bytes are kept here, because the module only says where in them things are.
    make(from, how) { const b = new TextEncoder().encode(from); const p = x.room(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b); const n = x.make(how); if (n >= 0) text = b; return n; },
    ask: (what, i = 0, j = 0) => x.ask(what, i, j), change: (what, i, j, which) => x.change(what, i, j, which) !== 0,
    words(what, i = 0) { const p = x.words(what, i); return new TextDecoder().decode(new Uint8Array(x.memory.buffer, p, x.said_())); },
    back: () => x.back() !== 0,
    part: (a, b) => new TextDecoder().decode(text.subarray(a, b)),
    shapes(scene) { const n = x.shapes(scene), l = []; for (let i = 0; i < n; i++) l.push(list(x, x.shape(i)).slice()); return l; },
    sky: scene => [...list(x, x.sky(scene))], picture: ms => list(x, x.picture(Math.round(ms))).slice() };
}
return { open };
})();
const Stage = (() => {
'use strict';
const SKY = [['sun', 3], ['sunlight', 3], ['cover', 1], ['storm', 1], ['dust', 1], ['under', 1], ['gap', 1], ['strength', 1], ['lift', 3], ['ground', 3], ['thick', 1], ['exposure', 1], ['glow', 1], ['contrast', 1], ['wetair', 1], ['rain', 1], ['mud', 1], ['tide', 1], ['wind', 3]];
async function open(canvas, wasm, light = false) {
  const scene = await Scene.open({ canvas, wasm, light, near: .1, far: 900 }); let on = '';
  return { scene,
    // What stands is made again only when the scene or somebody in it has changed.
    set(maker, s) {
      const about = [s, maker.ask(30, s, 0), maker.ask(30, s, 1)]; for (let m = 0; m < maker.ask(1); m++) for (let j = 0; j < 3; j++) about.push(maker.ask(20, m, j));
      const now = about.join(), sky = maker.sky(s).join(); if (now + sky === on) return;
      const o = {}; let at = 0; const l = maker.sky(s); for (const [name, k] of SKY) { const v = l.slice(at, at + k).map(v => v / (name === 'thick' ? 1e6 : 1000)); o[name] = k === 1 ? v[0] : v; at += k; }
      scene.weather(o); if (!on.startsWith(now)) { scene.cleared(); for (const l of maker.shapes(s)) scene.model(l[0], l[1], l.subarray(2)); scene.settled(); } on = now + sky;
    },
    draw(maker, ms) { this.set(maker, maker.ask(10, maker.ask(4, Math.round(ms)), 0)); const l = maker.picture(ms); scene.draw(l, l, 1, ms / 1000); } };
}
// A film's first place as a desktop's background, for Schooner: the list, and its two pictures as canvases. `none` if nobody is there.
// `canvas` is drawn on meanwhile, and is best one of its own. each(done, all) is called as it goes, and what it gives is waited for. only: no more of them than this, for a quick look.
async function backdrop(canvas, wasm, maker, each = () => 0, only = 1e9) {
  if (!maker.back()) return null;
  const [W, H, HIGH, fw, ft, across, down, middle, foot, wide, tall] = Array.from({ length: 11 }, (_, i) => maker.ask(60 + i)), all = across * down, stage = await open(canvas, wasm);
  const page = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; }, still = page(W, H), moves = page(fw * across, ft * down), one = page(fw, ft);
  const about = maker.sky(-1), o = {}; let at = 0; for (const [name, k] of SKY) { const v = about.slice(at, at + k).map(v => v / (name === 'thick' ? 1e6 : 1000)); o[name] = k === 1 ? v[0] : v; at += k; }
  const s = stage.scene; s.weather(o); s.cleared(); for (const l of maker.shapes(-1)) s.model(l[0], l[1], l.subarray(2)); s.settled();
  // The time is held, so that grass, cloud and sea are the same in every one. The first few settle the light.
  const draw = (which, times) => { const l = maker.picture(which); for (let i = 0; i < times; i++) s.draw(l, l, 1, 5.2); };
  canvas.width = W; canvas.height = H; draw(-1, 4); still[1].drawImage(canvas, 0, 0);
  // Seen from the same place and as large as they will be shown, but no wider than it has to be.
  const fine = ft / tall; canvas.height = Math.round(HIGH * fine); canvas.width = Math.ceil(Math.max(canvas.height * 1.4, 2 * (Math.abs(middle) + wide / 2) * fine) / 2) * 2;
  const x = canvas.width / 2 + (middle - wide / 2) * fine, y = canvas.height - (foot + tall) * fine, g = one[1];
  for (let i = 0; i < Math.min(all, only); i++) {
    draw(-2 - i, i ? 1 : 4); g.globalCompositeOperation = 'copy'; g.drawImage(canvas, x, y, fw, ft, 0, 0, fw, ft);
    // Clear at the edges, where it is the same as the still.
    g.globalCompositeOperation = 'destination-in'; const soft = 22 * fine;
    for (const [x1, y1, l] of [[fw, 0, fw], [0, ft, ft]]) { const r = g.createLinearGradient(0, 0, x1, y1); r.addColorStop(0, '#0000'); r.addColorStop(soft / l, '#000'); r.addColorStop(1 - soft / l, '#000'); r.addColorStop(1, '#0000'); g.fillStyle = r; g.fillRect(0, 0, fw, ft); }
    moves[1].drawImage(one[0], i % across * fw, Math.floor(i / across) * ft); await each(i + 1, all);
  }
  return { text: maker.words(2), pictures: [still[0], moves[0]] };
}
return { open, backdrop };
})();
