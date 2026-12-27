// Stills of a film, on one sheet: node stills.mjs script.txt out.jpg [across] [wide] TIMES...    seconds, or `each` for the middle of every shot
import fs from 'fs'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [from, out, across = '3', wide = '640', ...times] = process.argv.slice(2), W = +wide, H = Math.round(W * 9 / 16), read = f => fs.readFileSync('research/' + f, 'utf8'), b64 = f => fs.readFileSync(f).toString('base64');
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', e => console.log('' + e));
await p.setContent(`<canvas id=c width=${W} height=${H}></canvas><script>` + ['keel-draw/web/screen.js', 'keel-draw/web/scene.js', 'keel-film/web/stage.js'].map(read).join('\n') + ';window.Maker=Maker;window.Stage=Stage</script>');
const { jpg, said } = await p.evaluate(async ({ film, scene, text, times, across, W, H }) => {
  const un = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), c = document.getElementById('c'), maker = await Maker.open(un(film)), stage = await Stage.open(c, un(scene));
  const shots = maker.make(text, text.startsWith('keel-film-1') ? 0 : 1); if (shots < 0) return { jpg: ',', said: 'no film' };
  let at = times.map(Number); if (times[0] === 'each') at = Array.from({ length: shots }, (_, i) => (maker.ask(11, i) + maker.ask(10, i, 3) * 50) / 1000);
  const sheet = document.createElement('canvas'), g = sheet.getContext('2d'); sheet.width = W * across; sheet.height = H * Math.ceil(at.length / across); let ms = 0;
  at.forEach((t, n) => { for (let i = 3; i >= 0; i--) { const s = performance.now(); stage.draw(maker, Math.max(0, t * 1000 - i * 2)); ms += performance.now() - s; } g.drawImage(c, n % across * W, Math.floor(n / across) * H); });
  return { jpg: sheet.toDataURL('image/jpeg', .9), said: maker.words(0) + at.join(' ') };
}, { film: b64('build/film.wasm'), scene: b64('build/scene.wasm'), text: fs.readFileSync(from, 'utf8'), times: times.length ? times : ['each'], across: +across, W, H });
console.log(said); fs.writeFileSync(out, Buffer.from(jpg.split(',')[1], 'base64')); await b.close();
