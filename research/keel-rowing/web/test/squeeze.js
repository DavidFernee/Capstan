// Is every byte put back?   node squeeze.js RAW.bin SQUEEZED.bin
const fs = require('fs'), { unsqueeze } = require('../unsqueeze.js'), [, , raw, small] = process.argv, a = fs.readFileSync(raw), b = fs.readFileSync(small), t = Date.now();
unsqueeze(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)).then(o => { const same = Buffer.compare(a, Buffer.from(o)) === 0; console.log(same ? 'PASS' : 'FAIL', raw, a.length, 'bytes from', b.length, 'in', Date.now() - t, 'ms'); process.exit(same ? 0 : 1); });
