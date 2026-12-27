// Does in WebAssembly, as the page does, what was asked and played natively, and looks for the same sheets and the same ends. node same.js maker.wasm said.txt
'use strict';
const fs = require('fs'), [wasm, said] = process.argv.slice(2), cases = [];
for (const l of fs.readFileSync(said, 'utf8').split('\n')) {
  const [kind, rest] = [l.split(' ', 1)[0], l.slice(l.indexOf(' ') + 1)];
  if (kind === 'ask') cases.push({ ask: rest, sheet: '', ends: [] });
  if (kind === 'is') cases.at(-1).sheet += rest + '\n';
  if (kind === 'end') cases.at(-1).ends.push(rest);
}
const code = new WebAssembly.Module(fs.readFileSync(wasm)); let most = 0;
function copy() {
  let x; const chance = { random_get(p, n) { require('crypto').getRandomValues(new Uint8Array(x.memory.buffer, p, n)); return 0; } };
  x = new WebAssembly.Instance(code, { wasi_snapshot_preview1: chance }).exports; if (x._initialize) x._initialize(); x.open(1, 1, 0);
  const give = (how, t) => { const b = Buffer.from(t); new Uint8Array(x.memory.buffer, x.room(b.length), b.length).set(b); return x.make(how); };
  return { x, give, sheet() { const p = x.name(0, 0); return Buffer.from(x.memory.buffer, p, x.said_()).toString(); } };
}
let bad = cases.length ? 0 : 1, ends = 0;
for (const c of cases) {
  const m = copy(); if (m.give(1, c.ask) < 1 || m.sheet() !== c.sheet) { bad++; console.log('FAIL: another sheet for: ' + c.ask); continue; }
  for (const e of c.ends) {
    const g = copy(), [seed] = e.split(' '); if (g.give(0, c.sheet) !== 1) { bad++; continue; }
    g.x.again(+seed); const s = g.x.try_(), got = `${seed} ${g.x.sheet(9, 0)} ${s} ${g.x.sheet(12, 0)}`; most = Math.max(most, g.x.holds()); ends++;
    if (got !== e) { bad++; console.log(`FAIL: ended ${got} and not ${e}: ${c.ask}`); }
  }
}
const no = copy(); if (no.give(0, 'keel-sheet-1\nplace moon\n') !== -1) { bad++; console.log('FAIL: a spoiled sheet is taken'); }
console.log(`${bad ? 'FAIL' : 'PASS'}: ${cases.length} asks give the same sheets in WebAssembly as natively, and ${ends} games played through end the same; a game being played holds ${(most / 1048576).toFixed(2)} MB`); process.exit(bad ? 1 : 0);
