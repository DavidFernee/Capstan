// Plays seconds of the race to nobody, and says how loud they are.     node web/test/heard.js PAGE OUT SECONDS "t,view" ...      PAGE: a folder with the page's files; makes OUT0.wav, OUT1.wav ...
'use strict';
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [page, out, seconds, ...shots] = process.argv.slice(2), kinds = { html: 'text/html', js: 'text/javascript' };
const files = http.createServer((q, r) => {
  const n = path.basename(q.url.split('?')[0]) || 'index.html', p = [path.join(__dirname, '..', n), path.join(page, n)].find(f => fs.existsSync(f));
  if (!p) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': kinds[n.split('.').pop()] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
});
files.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 96, height: 540 } });
  p.on('pageerror', e => { console.log('ERR', e.message); process.exitCode = 1; });
  await p.addInitScript(() => {
    window.STILL = true;
    // The sound is worked out as fast as it can be, by a clock of our own.
    window.AudioContext = function () { const c = new OfflineAudioContext(2, 48000 * window.LASTS, 48000); window.HEARD = c; window.NOW = 0; Object.defineProperty(c, 'currentTime', { get: () => window.NOW }); c.resume = c.suspend = () => { }; return c; };
  });
  for (const [i, s] of shots.entries()) {
    const [t, view] = s.split(',');
    await p.goto('http://localhost:' + files.address().port + '/'); await p.waitForFunction(() => window.CUP, null, { timeout: 100000 });
    const r = await p.evaluate(async ([t, view, lasts]) => {
      window.LASTS = lasts; CUP.at(t, view); CUP.sound.turn(true);
      for (; window.NOW < lasts; window.NOW += .05) CUP.run(.05);
      const a = await window.HEARD.startRendering(), l = a.getChannelData(0), r = a.getChannelData(1), o = new Int16Array(l.length * 2), loud = [];
      for (let i = 0; i < l.length; i++) { o[i * 2] = Math.max(-1, Math.min(1, l[i])) * 32767; o[i * 2 + 1] = Math.max(-1, Math.min(1, r[i])) * 32767; }
      for (const c of [l, r]) { let q = 0, m = 0; for (const v of c) { q += v * v; m = Math.max(m, Math.abs(v)); } loud.push(Math.sqrt(q / l.length).toFixed(3), m.toFixed(2)); }
      const u = new Uint8Array(o.buffer); let z = ''; for (let i = 0; i < u.length; i += 32768) z += String.fromCharCode(...u.subarray(i, i + 32768));
      return [CUP.sound.landed, loud, btoa(z)];
    }, [+t, view, +seconds]);
    const d = Buffer.from(r[2], 'base64'), h = Buffer.alloc(44); h.write('RIFF', 0); h.writeUInt32LE(36 + d.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(48000, 24); h.writeUInt32LE(192000, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(d.length, 40);
    fs.writeFileSync(out + i + '.wav', Buffer.concat([h, d])); console.log(s, 'hooves', r[0], 'left', r[1][0], 'most', r[1][1], 'right', r[1][2], 'most', r[1][3]);
  }
  await b.close(); files.close();
});
