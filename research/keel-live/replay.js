// Presses in WebAssembly what a native run pressed, and looks for the same game: every number of a frame, once a second. node replay.js game.wasm tape.txt
// The tape is what the native run printed: "tape <ticks> <digest> [<seed> <players>]", then "press <tick> <player> <what> <how much>" lines, then "end".
const fs = require('fs'), [wasm, tape] = process.argv.slice(2), M = (1n << 64n) - 1n, K = 0x2545F4914F6CDD1Dn, mix = (h, v) => { const a = ((h ^ v) * K) & M; return a ^ (a >> 29n); };
WebAssembly.instantiate(fs.readFileSync(wasm), {}).then(({ instance: { exports: E } }) => {
  if (E._initialize) E._initialize(); const lines = fs.readFileSync(tape, 'utf8').split('\n'), head = lines.find(l => l.startsWith('tape ')).split(' '), presses = lines.filter(l => l.startsWith('press ')).map(l => l.split(' ').slice(1).map(Number));
  E.open(+(head[3] || 7), +(head[4] || 1)); let h = 17n, j = 0, kept = 0; const ticks = +head[1], began = performance.now();
  for (let i = 0; i < ticks; i++) { while (j < presses.length && presses[j][0] === i) { E.press(...presses[j].slice(1)); j++; } E.step(); if (i === 60) kept = E.memory.buffer.byteLength; if (i % 60 === 0) { const p = E.frame(), n = new Int32Array(E.memory.buffer, p, 1)[0]; for (const v of new Uint32Array(E.memory.buffer, p + 4, n)) h = mix(h, BigInt(v)); } }
  const got = (h & 0xFFFFFFFFFFFFn).toString(), same = got === head[2] && j === presses.length && kept === E.memory.buffer.byteLength;
  console.log(`${same ? 'ok  ' : 'FAIL'} ${ticks} ticks in WebAssembly: ${got}, natively ${head[2]}; ${((performance.now() - began) / ticks).toFixed(2)} ms a tick; memory ${kept === E.memory.buffer.byteLength ? 'did not grow' : 'GREW'}`); process.exit(same ? 0 : 1);
}).catch(e => { console.log('FAIL ' + e); process.exit(1); });
