// How long a rows file takes to sound, beside how long it lasts, by the WebAssembly a page would run.     node time.mjs ROWS.txt [MS] [OUT.f32]
import fs from 'node:fs'; import { fileURLToPath } from 'node:url';
const [file, ms = '10000', to] = process.argv.slice(2), m = new WebAssembly.Module(fs.readFileSync(fileURLToPath(new URL('../build/web/orchestra.wasm', import.meta.url)))), im = {};
for (const i of WebAssembly.Module.imports(m)) (im[i.module] ??= {})[i.name] = () => 0;
const e = new WebAssembly.Instance(m, im).exports; e._initialize?.(); e.o_new();
const rows = fs.readFileSync(file, 'utf8').trim().split('\n').slice(1, 1 + +ms).map(l => l.trim().split(/\s+/).map(Number)), sound = new Float32Array(rows.length * 96), t = performance.now(); let worst = 0;
rows.forEach((r, i) => { const t = performance.now(); new Float64Array(e.memory.buffer, e.o_row(), 14).set(r); sound.set(new Float32Array(e.memory.buffer, e.o_run(r.length), 96), i * 96); worst = Math.max(worst, performance.now() - t); });
const took = performance.now() - t; console.log(`${rows.length} ms of sound in ${took.toFixed(0)} ms: ${(100 * took / rows.length).toFixed(0)}% of real time; the slowest thousandth took ${worst.toFixed(1)} ms; loudest ${sound.reduce((a, x) => Math.max(a, Math.abs(x)), 0).toFixed(2)} Pa`);
if (to) fs.writeFileSync(to, Buffer.from(sound.buffer));
