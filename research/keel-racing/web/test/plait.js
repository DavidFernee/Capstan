// Shows that a file laid out by web/plait.py comes back exactly as it was.      node web/test/plait.js BEFORE AFTER [BEFORE AFTER ...]
'use strict';
const fs = require('fs'), vm = require('vm');
const page = {};
vm.runInNewContext(fs.readFileSync(__dirname + '/../gl.js', 'utf8') + '\n;this.unplait = unplait;', page);
const cut = f => { const b = new Uint8Array(fs.readFileSync(f)), i = b.indexOf(10); return [JSON.parse(Buffer.from(b.subarray(0, i)).toString()), b.slice(i + 1)]; };
const names = process.argv.slice(2);
if (!names.length || names.length % 2) { console.error('give files in pairs: before and after'); process.exit(2); }
let wrong = 0;
for (let i = 0; i < names.length; i += 2) {
  const [h, b] = cut(names[i]), [g, c] = cut(names[i + 1]);
  const laid = !!g.plait; if (laid) page.unplait(g.plait, c);
  const same = laid && Buffer.compare(Buffer.from(b), Buffer.from(c)) === 0 && JSON.stringify(h) === JSON.stringify(g.all);
  console.log(same ? 'the same' : 'NOT THE SAME', names[i]); if (!same) wrong = 1;
}
process.exit(wrong);
