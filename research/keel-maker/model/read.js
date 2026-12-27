// Hands texts to the maker's own module and says what sheet each came to, or nothing. For try.py.
'use strict';
const code = new WebAssembly.Module(require('fs').readFileSync(process.argv[2])), [how, texts] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(texts.map(t => {
  let x; const chance = { random_get(p, n) { require('crypto').getRandomValues(new Uint8Array(x.memory.buffer, p, n)); return 0; } };
  x = new WebAssembly.Instance(code, { wasi_snapshot_preview1: chance }).exports; if (x._initialize) x._initialize(); x.open(1, 1, 0);
  const b = Buffer.from(t); new Uint8Array(x.memory.buffer, x.room(b.length), b.length).set(b); if (x.make(how) < 1) return '';
  const p = x.name(0, 0); return Buffer.from(x.memory.buffer, p, x.said_()).toString();
})));
