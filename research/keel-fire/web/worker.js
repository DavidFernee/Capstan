// Runs the fire beside the page. What happens is in fire.wasm, made from lib/ in Capstan.
'use strict';
let R; const none = () => 0, wasi = new Proxy({}, { get: () => none });
const ready = (async () => { const b = await (await fetch('fire.wasm')).arrayBuffer(); R = (await WebAssembly.instantiate(b, { wasi_snapshot_preview1: wasi })).instance.exports; if (R._initialize) R._initialize(); R.f_start(); })();
const floats = (at, n) => new Float32Array(R.memory.buffer, at, n).slice();
const show = extra => { const edge = floats(R.f_edge(), 80000), more = floats(R.f_more(), 80000), state = floats(R.f_state(), 29), herd = floats(R.f_animals(), R.f_many() * 8); postMessage({ edge, more, state, herd, ...extra }, [edge.buffer, more.buffer]); };
onmessage = async ({ data: d }) => {
  try {
    await ready;
    if (d.start) { R.f_start(); postMessage({ kinds: new Uint8Array(R.memory.buffer, R.f_kinds(), 40000).slice(), ground: floats(R.f_ground(), 40000) }); }
    if (d.sky) { R.f_sky(...d.sky.slice(0, 5)); R.f_dry(d.sky[5]); }
    if (d.light) for (const [x, z] of d.light) R.f_light(x, z);
    if (d.lay) for (const [x, z, t] of d.lay) R.f_lay(x, z, t);
    if (d.hose) { postMessage({ hose: d.hose.map(([k, ml]) => floats(R.f_hose(k, ml), 6)), ask: d.ask }); return; }
    if (d.run) R.f_run(d.run);
    show({ ran: d.run || 0 });
  } catch (e) { postMessage({ failed: String(e.message || e), at: R ? R.f_where() : 0 }); }
};
