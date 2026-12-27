// Watches in WebAssembly a replay that was played natively, and looks for the same end. node same.js game.wasm said.txt
'use strict';
const fs = require('fs'), [wasm, said] = process.argv.slice(2), lines = fs.readFileSync(said, 'utf8').split('\n');
const text = kind => lines.filter(l => l.startsWith(kind + ' ')).map(l => l.slice(5)).join('\n'), tape = Buffer.from(text('tape')), end = text('save');
let x; const chance = { random_get(p, n) { require('crypto').getRandomValues(new Uint8Array(x.memory.buffer, p, n)); return 0; } };
WebAssembly.instantiate(fs.readFileSync(wasm), { wasi_snapshot_preview1: chance }).then(({ instance }) => {
  x = instance.exports; if (x._initialize) x._initialize(); x.open(1, 1, 1);
  new Uint8Array(x.memory.buffer, x.room(tape.length), tape.length).set(tape); const taken = x.take(1), began = performance.now();
  let room = 0; while (!taken && x.ask(3, 0) === 1) { x.pass(1e6); x.show(); room ||= x.memory.buffer.byteLength; }
  const ms = (performance.now() - began) / x.ask(4, 0), p = x.words(3, 0), got = Buffer.from(x.memory.buffer, p, x.said_()).toString();
  const same = !taken && x.ask(3, 0) === 2 && got === end && end.length > 100 && x.memory.buffer.byteLength - room < 2e6;
  console.log(`${same ? 'PASS' : 'FAIL'}: ${x.ask(4, 0)} ticks played natively are the same in WebAssembly, as the mobile edition, to the last number; ${ms.toFixed(3)} ms a tick, ${(x.memory.buffer.byteLength / 1048576).toFixed(1)} MB`); process.exit(same ? 0 : 1);
}).catch(e => { console.log('FAIL: ' + e); process.exit(1); });
