// Works out a whole crash beside the page, as fast as it can, and sends it a picture at a time: 120 to the second. What happens is in buildings.wasm, made from lib/.
'use strict';
let R, run = 0; const ready = (async () => { const none = () => 0, wasi = new Proxy({}, { get: () => none }); const b = await (await fetch('buildings.wasm')).arrayBuffer(); const m = await WebAssembly.instantiate(b, { wasi_snapshot_preview1: wasi }); R = m.instance.exports; if (R._initialize) R._initialize(); })();
const floats = (at, n) => new Float32Array(R.memory.buffer, at, n);
const MARKS = 48 * 11, rows = (at, w) => { const n = floats(at, 1)[0]; return floats(at + 4, n * w).slice(); };
// The outlines of splinters that have come to be since the last picture.
let born = new Map(); const shapes = b => { const l = []; for (let i = 0; i < b.length; i += 12) if (b[i + 2] && born.get(b[i]) !== b[i + 1]) { born.set(b[i], b[i + 1]); const at = R.b_shape(b[i]), n = floats(at, 3)[2]; l.push([b[i], b[i + 1], floats(at, 3 + n * 2).slice()]); } return l; };
// The concrete pillar, and its skin whenever that has changed.
let looks = -1; const post = () => { const head = rows(R.b_pillar(), 1); if (!head.length) return {}; const o = { head }; if (head[8] !== looks) { looks = head[8]; const at = R.b_skin(), f = floats(at, 620000), n = f[0]; let k = 3 + (f[2] - f[1] + 3) * n * 4, c = f[k++]; while (c-- > 0) k += 2 + f[k] * 3; o.skin = f.slice(0, k); } return o; };
const pose = () => { const at = R.b_pose(), n = floats(at, 1)[0]; return floats(at, 16 + n * 16).slice(); };
onmessage = async ({ data: d }) => {
  const mine = ++run; try {
    await ready; if (mine !== run) return; R.b_start(d.house, d.thing, d.speed, d.high, d.way); let heard = 0, still = 0; born = new Map(); looks = -1; const units = rows(R.b_units(), 6); R.b_moved(); const first = pose(); postMessage({ run: d.run, frame: 0, post: post(), parts: rows(R.b_parts(), 1), wreck: rows(R.b_wreck(), 1), pools: rows(R.b_pools(), 4), units, moved: null, bits: new Float32Array(), shapes: [], pose: first, state: floats(R.b_state(), 17).slice(), heard: [], marks: null }, [first.buffer]); if (d.look) return;
    for (let f = 1; f <= d.frames; f++) {
      R.b_run(4); const state = floats(R.b_state(), 17).slice(), p = pose(), all = state[4], l = []; if (all > heard) { const h = floats(R.b_heard(), 64 * 7); for (let i = Math.max(heard, all - 64); i < all; i++) l.push(Array.from(h.slice(i % 64 * 7, i % 64 * 7 + 7))); heard = all; }
      const bits = rows(R.b_bits(), 12), moved = rows(R.b_moved(), 2); postMessage({ run: d.run, frame: f, post: post(), parts: rows(R.b_parts(), 1), wreck: rows(R.b_wreck(), 1), pools: rows(R.b_pools(), 4), pose: p, state, heard: l, bits, moved, shapes: shapes(bits), marks: l.length ? floats(R.b_marks(), MARKS).slice() : null }, [p.buffer, bits.buffer]);
      const v = Math.hypot(p[11], p[12], p[13]); still = state[2] === 0 && v < .05 ? still + 1 : 0; if (still > 60) break;
      if (f % 6 === 0) { await new Promise(r => setTimeout(r)); if (mine !== run) return; }
    }
    postMessage({ run: d.run, done: true });
  } catch (e) { postMessage({ run: d.run, failed: String(e.message || e), at: R ? R.b_where() : 0 }); }
};
