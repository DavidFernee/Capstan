// Hands a game's lists to the renderer (lib/scene.cap, as scene.wasm) and the renderer's orders to the card (screen.js). It decides nothing about
// the picture, and gives the game nothing back.
//
//   const scene = await Scene.open({canvas, wasm, light, near, far});     near, far: metres
const Scene = (() => {
'use strict';
const SKY = ['sun', 'sunlight', 'cover', 'storm', 'dust', 'under', 'gap', 'strength', 'lift', 'ground', 'thick', 'exposure', 'glow', 'contrast', 'wetair', 'rain', 'mud', 'tide', 'wind'], whole = v => Math.round(v * 1000);
const FAIR = { sun: [-.52, .62, .42], sunlight: [2.9, 2.62, 2.22], cover: .42, storm: .1, dust: .35, under: 0, gap: 0, strength: 1, lift: [0, 0, 0], ground: [.20, .10, .06], exposure: 1, glow: .05, contrast: 1.12, wetair: 0, thick: .00017, tide: -1e4, mud: 1, rain: 0, wind: [2, 0, 1], flash: 0 };
async function open(set) {
  const screen = Screen.open(set.canvas), D = (await WebAssembly.instantiate(set.wasm, {})).instance.exports; if (D._initialize) D._initialize();
  const give = (i, l) => { if (l.length > D.most()) throw Error('A list is too long to draw.'); new Int32Array(D.memory.buffer, D.in_(i), l.length).set(l); return l.length; };
  const send = () => { const p = D.told(), b = D.memory.buffer; screen.do_(new Int32Array(b, p + 4, new Int32Array(b, p, 1)[0])); };
  let blocks = 0, wide = 0, high = 0, sky = null, land = null;
  D.open(set.small ? 2 : set.light ? 1 : 0, whole(set.near), whole(set.far)); const p = D.wrong(), b = new Uint8Array(D.memory.buffer), why = new TextDecoder().decode(b.subarray(p, b.indexOf(0, p))); if (why) throw Error(why); send();
  return { screen, get triangles() { return D.triangles(); }, get memory() { return D.memory.buffer.byteLength; }, stopped: () => D.stopped(), FAIR,
    weather(s) { sky = Object.assign({}, FAIR, s); D.weather(give(0, SKY.flatMap(n => n === 'thick' ? Math.round(sky[n] * 1e6) : [].concat(sky[n]).map(whole)))); send(); },
    // Oblongs where no grass grows, x0, z0, x1, z1 in metres.
    grass(shape, oblongs = []) { D.grass(shape, give(0, oblongs.map(v => Math.round(v * 10)))); send(); },
    // Photographs from above: dots to a side, half their widths in metres, how much of them shows by the middle and further out.
    country(sides, half, shows) { land = sides; D.country(sides[0], sides[1], half[0], half[1], whole(shows[0]), whole(shows[1])); send(); },
    photo(which, image) { if (land) { screen.photo(D.photograph(which), image); D.now(3, which); } },
    cleared() { D.cleared(); send(); }, model(k, reach, l) { D.model(k, reach, give(0, l)); send(); }, standing(l) { D.standing(give(0, l)); send(); }, settled() { D.settled(); send(); },
    // Shapes packed by research/keel-live/page.py: [name, corners, triangles, scale, bytes, kind].
    packed([name, corners, triangles, fine, z, kind = 0]) { z = z.byteOffset % 4 ? z.slice() : z; D.bounds(give(0, new Int32Array(z.buffer, z.byteOffset, corners * 3))); const lo = Array.from(new Int32Array(D.memory.buffer, D.in_(1), 6)); screen.block(++blocks, kind, z); D.packed(give(0, [+name, blocks, corners, triangles * 3, fine, kind & 1, ...lo])); send(); },
    // One of the shared light people (research/keel-people): their number in the game's lists, their file's bytes, and its two pictures as ImageBitmaps made with
    // premultiplyAlpha 'none', the first `side` dots across and the second half that. Without pictures they are drawn by their smaller sizes.
    person(key, file, colour, slope, side = colour ? colour.width : 64) {
      const v = new DataView(file.buffer, file.byteOffset, file.byteLength), long = v.getUint32(4, true), about = JSON.parse(new TextDecoder().decode(file.subarray(8, 8 + long))); if (v.getUint32(0, true) !== 0x31504c4b || about.version !== 1 || about.stride !== 24) throw Error('This is not one of the shared people.');
      const body = new Uint8Array((file.length - 8 - long + 3) & ~3); body.set(file.subarray(8 + long)); const took = D.person(give(0, [key, side, about.corners.length, ...about.corners, ...about.triangles]), give(1, new Int32Array(body.buffer))); send(); if (!took) throw Error('This person\'s file is not as it should be.');
      if (colour && slope) { screen.photo(D.person_picture(key, 0), colour); screen.photo(D.person_picture(key, 1), slope); D.now(4, key); }
    },
    flash(v) { D.now(0, whole(v)); }, inside(v) { D.now(1, whole(v)); }, ease(v) { D.now(2, whole(v)); },
    // One picture. was, now: two of the game's lists; k: how far from one to the other; time: seconds.
    draw(was, now, k, time) { const w = set.canvas.width, h = set.canvas.height; if (w !== wide || h !== high) { D.size(wide = w, high = h); send(); } D.picture(w, h, give(0, was), give(1, now), Math.round(k * 65536), Math.round(time * 1000)); send(); } };
}
return { open };
})();
