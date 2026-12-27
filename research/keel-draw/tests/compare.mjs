// Draws a picture list with web/screen.js and holds it against Capstan's own drawing of the same list.
//   node compare.mjs list.txt exact.txt wide high out
// Both files are numbers, one to a line; the second is a dot to a line, 0xRRGGBB, after a line that is empty if all went well.
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [list, exact, W, H, out] = process.argv.slice(2), w = +W, h = +H, here = path.dirname(new URL(import.meta.url).pathname);
const lines = fs.readFileSync(exact, 'utf8').split('\n'); if (lines[0]) { console.error('FAIL: ' + lines[0]); process.exit(1); }
const want = Int32Array.from(lines.slice(1, 1 + w * h), Number), told = fs.readFileSync(list, 'utf8').trim().split(/\s+/).map(Number);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), page = await browser.newPage({ viewport: { width: w, height: h } });
page.on('pageerror', e => { console.error('FAIL: ' + e.message.slice(0, 3000)); process.exitCode = 1; });
await page.setContent(`<body style="margin:0"><canvas id=c width=${w} height=${h}></canvas>`); await page.addScriptTag({ content: fs.readFileSync(here + '/../web/screen.js', 'utf8') + ';window.Screen_=Screen' });
const got = await page.evaluate(([l, w, h]) => { const c = document.getElementById('c'), s = Screen_.open(c); s.do_(Int32Array.from(l)); const e = s.gl.getError(), b = new Uint8Array(w * h * 4); s.gl.readPixels(0, 0, w, h, s.gl.RGBA, s.gl.UNSIGNED_BYTE, b); const o = []; for (let y = h - 1; y >= 0; y--) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; o.push(b[i] << 16 | b[i + 1] << 8 | b[i + 2]); } return { e, o }; }, [told, w, h]);
if (got.e) { console.error('FAIL: the card says ' + got.e); process.exitCode = 1; }
let far = [0, 0, 0, 0, 0], sum = 0, worst = 0; for (let i = 0; i < w * h; i++) { let d = 0; for (const s of [16, 8, 0]) { const v = Math.abs((want[i] >> s & 255) - (got.o[i] >> s & 255)); d = Math.max(d, v); sum += v; } worst = Math.max(worst, d); far[d === 0 ? 0 : d === 1 ? 1 : d <= 4 ? 2 : d <= 16 ? 3 : 4]++; }
const pc = n => (100 * n / (w * h)).toFixed(3) + '%'; console.log(`the same ${pc(far[0])}, out by 1 of 255 ${pc(far[1])}, by 2 to 4 ${pc(far[2])}, by 5 to 16 ${pc(far[3])}, by more ${pc(far[4])}; mean ${(sum / (w * h * 3)).toFixed(4)}, worst ${worst}`);
if (out) for (const [name, l] of [['card', got.o], ['exact', want]]) fs.writeFileSync(`${out}-${name}.ppm`, Buffer.concat([Buffer.from(`P6 ${w} ${h} 255\n`), Buffer.from(Uint8Array.from(Array.from(l).flatMap(v => [v >> 16 & 255, v >> 8 & 255, v & 255])))]));
await browser.close(); const most = +(process.env.MOST || 1); if (far[4] / (w * h) * 100 > most) { console.error(`FAIL: more than ${most}% of the dots differ by more than 16`); process.exitCode = 1; }
