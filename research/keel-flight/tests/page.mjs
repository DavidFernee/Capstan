// Draws First Solo by the shared renderer in a real page, and says what is wrong.   node tests/page.mjs PAGE draw.wasm [OUT]
// PAGE is the game's built page, on the branch that has the game; it is not changed. OUT, if given, is where the pictures go: OUT-0.png and on.
// MOST: how much of the picture, in a hundred, may differ between moving and at rest; .5 unless set (it was .76 while the aeroplane was steadied as if fixed to the screen).
// It needs Playwright with a browser. About a minute.
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , page_, wasm, out] = process.argv, here = path.dirname(fileURLToPath(import.meta.url)), web = path.join(here, '../web'), draw = path.join(here, '../../keel-draw/web');
const ours = { 'draw.wasm': wasm, 'painter.js': path.join(web, 'painter.js'), 'drawn_crash.js': path.join(web, 'drawn_crash.js'), 'screen.js': path.join(draw, 'screen.js') }, kinds = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.jpg': 'image/jpeg', '.png': 'image/png' };
// The three files that drew it before give way to the two that do now, and what they need.
const told = s => { for (const [was, now] of [['light.js', 'screen.js'], ['land.js', 'painter.js'], ['draw.js', null], ['crash.js', 'crash.js"></script>\n<script src="drawn_crash.js']]) { const a = `<script src="${was}"></script>`; if (!s.includes(a)) throw new Error(`the page does not load ${was}`); s = s.replace(a, now ? `<script src="${now}"></script>` : ''); } return s; };
const server = http.createServer((q, r) => {
  const n = path.basename(q.url.split('?')[0]) || 'index.html', f = ours[n] || path.join(page_, n); if (!fs.existsSync(f)) { r.writeHead(404); r.end(); return; }
  const b = fs.readFileSync(f); r.writeHead(200, { 'content-type': kinds[path.extname(n)] || 'application/octet-stream' }); r.end(n === 'index.html' ? told(b.toString()) : b);
}).listen(0);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), wrong = [];
try {
  const p = await browser.newPage({ viewport: { width: 320, height: 180 } }); p.on('pageerror', e => wrong.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/404/.test(m.text())) wrong.push(m.text().slice(0, 500)); });
  await p.addInitScript(() => { const r = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => window.STILL ? 0 : r(f); });
  await p.goto(`http://localhost:${server.address().port}/`); await p.waitForFunction(() => typeof painter !== 'undefined' && painter && Crash.up, null, { timeout: 60000 });
  await p.evaluate(async () => { window.STILL = true; for (let i = 0; i < 100 && !front; i++) await new Promise(r => setTimeout(r, 50)); try { front.close(); } catch (e) {} front = null; document.getElementById('start').hidden = true; painter.scale = 1; });
  // Each view: how far into the flight shown (s), from where, and whether it is drawn moving, as a player sees it, before it is drawn at rest.
  let i = 0; for (const [name, seconds, out_, moving] of [['the cockpit on the runway', 3, false, false], ['the aeroplane going by', 40, true, true], ['a crash', 0, true, false]]) {
    const r = await p.evaluate(async ([seconds, out_, moving]) => {
      begin(SHOWN); look.x = .6; look.y = .05; clock = 60; const C = painter.country, gl = painter.gl, c = painter.canvas; C.hurry = true;
      if (seconds) rules.g_tick(seconds * 60, 0, 0, 0, 0, 0, 0, 1); else { begin(FULL); step(1 / 60); const q = pose(); q.place = [200, C.height(200, 60) + 3, 60]; q.speed = [45, -4, 0]; q.back = [-1, 0, 0]; q.up = [0, 1, 0]; q.left = V.cross(q.back, q.up); wreck = new Crash(q, 6, C); for (let k = 0; k < 60; k++) wreck.run(1 / 60); wreck.look(wreck.t); }
      outside = out_; if (!out_) look.x = look.y = 0;
      const seen = () => { const d = new OffscreenCanvas(c.width, c.height).getContext('2d'); d.drawImage(c, 0, 0); return d.getImageData(0, 0, c.width, c.height).data; };
      let gone = null; if (moving) { for (let k = 0; k < 10; k++) { rules.g_tick(2, 0, 0, 0, 0, 0, 0, 1); look.x += .03; paint(1 / 30); } gone = seen(); }
      for (let k = 0; k < 9; k++) paint(1 / 60); const a = seen(), kinds = new Set(); let far = 0; for (let k = 0; k < a.length; k += 4) { kinds.add(a[k] >> 4 << 8 | a[k + 1] >> 4 << 4 | a[k + 2] >> 4); if (gone && Math.max(Math.abs(a[k] - gone[k]), Math.abs(a[k + 1] - gone[k + 1]), Math.abs(a[k + 2] - gone[k + 2])) > 32) far++; }
      return { kinds: kinds.size, far: far / (a.length / 4) * 100, error: gl.getError(), stopped: painter.door.stopped(), png: c.toDataURL('image/png') };
    }, [seconds, out_, moving]);
    if (out) fs.writeFileSync(`${out}-${i}.png`, Buffer.from(r.png.split(',')[1], 'base64')); i++;
    if (r.kinds < 60) wrong.push(`${name}: only ${r.kinds} colours, so it is not a picture`); if (r.error) wrong.push(`${name}: the card says ${r.error}`); if (r.stopped) wrong.push(`${name}: the program stopped at ${r.stopped}`);
    const most = +(process.env.MOST || .5); if (moving && r.far > most) wrong.push(`${name}: ${r.far.toFixed(2)}% of it is not as it is at rest, more than ${most}%`); console.log(`${name}: ${r.kinds} colours${moving ? `, ${r.far.toFixed(2)}% of the moving picture not as at rest` : ''}`);
  }
} finally { await browser.close(); server.close(); }
for (const w of wrong) console.log('FAIL: ' + w); if (!wrong.length) console.log('PASS: First Solo by the shared renderer'); process.exit(wrong.length ? 1 : 0);
