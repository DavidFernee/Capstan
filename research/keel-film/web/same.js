// Plays in WebAssembly, as the page does, the scripts that programs/checks.cap played natively, and looks for the same numbers in every picture. node same.js film.wasm said.txt checks.cap
'use strict';
const fs = require('fs'), [wasm, said, checks] = process.argv.slice(2), want = fs.readFileSync(said, 'utf8').split('\n').filter(l => l.startsWith('SAME ')).map(l => l.slice(5));
const scripts = [...fs.readFileSync(checks, 'utf8').matchAll(/^const string C_\w+ = (".*");$/gm)].map(m => JSON.parse(m[1])), code = new WebAssembly.Module(fs.readFileSync(wasm)); let bad = want.length && want.length === scripts.length ? 0 : 1, pictures = 0, most = 0;
const open = () => { let x; x = new WebAssembly.Instance(code, { wasi_snapshot_preview1: { random_get(p, n) { require('crypto').getRandomValues(new Uint8Array(x.memory.buffer, p, n)); return 0; }, proc_exit() { throw Error('stopped'); } } }).exports; if (x._initialize) x._initialize(); x.open(); return x; };
const make = (x, how, t) => { const b = Buffer.from(t); new Uint8Array(x.memory.buffer, x.room(b.length), b.length).set(b); return x.make(how); };
const mixed = (a, b) => { const m = BigInt.asIntN(64, (a ^ b) * 0x2545F4914F6CDD1Dn); return m ^ ((m >> 29n) & 0x7FFFFFFFFn); }; // gf_mixed of research/keel-game/lib/save.cap
scripts.forEach((t, k) => {
  const x = open(); let m = 7n; make(x, 1, t);
  for (let ms = 0; ms < x.ask(3, 0, 0); ms += 370) { const p = x.picture(ms), n = new Int32Array(x.memory.buffer, p, 1)[0]; for (const v of new Int32Array(x.memory.buffer, p + 4, n)) m = mixed(m, BigInt(v)); pictures++; }
  const got = `${x.ask(0, 0, 0)} ${x.ask(3, 0, 0)} ${m & 0xFFFFFFFFn}`; if (got !== want[k]) { bad++; console.log(`FAIL: script ${k + 1} came to ${got} and not ${want[k]}`); }
  // Shown for longer, it holds no more.
  const before = x.memory.buffer.byteLength; for (let i = 0; i < 3000; i++) x.picture(i * 16 % x.ask(3, 0, 0)); if (x.memory.buffer.byteLength !== before) { bad++; console.log('FAIL: it grows as it plays'); } most = Math.max(most, before);
});
if (make(open(), 0, 'keel-film-1\nscene moon day clear\nshot 1 wide still 20 0 stands calm quiet\n') !== -1) { bad++; console.log('FAIL: a spoiled film is taken'); }
console.log(`${bad ? 'FAIL' : 'PASS'}: ${scripts.length} scripts give the same ${pictures} pictures in WebAssembly as natively, number for number, in ${(most / 1048576).toFixed(0)} MB that does not grow`); process.exit(bad ? 1 : 0);
