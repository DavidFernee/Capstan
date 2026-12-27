// A script or a prompt as a desktop's background: node research/keel-film/programs/backdrop.mjs script.txt out_folder [HOW_MANY]    from the top, after page.sh. Writes list.txt, 0.webp and 1.webp.
import fs from 'fs'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [from, out, only] = process.argv.slice(2), read = f => fs.readFileSync('research/' + f, 'utf8'), b64 = f => fs.readFileSync(f).toString('base64');
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', e => console.log('' + e));
await p.setContent(`<canvas id=c></canvas><script>` + ['keel-draw/web/screen.js', 'keel-draw/web/scene.js', 'keel-film/web/stage.js'].map(read).join('\n') + ';window.Maker=Maker;window.Stage=Stage</script>');
const r = await p.evaluate(async ({ film, scene, text, only }) => {
  const un = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), maker = await Maker.open(un(film));
  if (maker.make(text, text.startsWith('keel-film-1') ? 0 : 1) < 0) return null;
  const r = await Stage.backdrop(document.getElementById('c'), un(scene), maker, undefined, only); return r && { text: r.text, pictures: [r.pictures[0].toDataURL('image/webp', .92), r.pictures[1].toDataURL('image/webp', .9)] };
}, { film: b64('build/film.wasm'), scene: b64('build/scene.wasm'), text: fs.readFileSync(from, 'utf8'), only: +(only || 99) });
await b.close(); if (!r) { console.log('There is nobody in its first place, or it is no film.'); process.exit(1); }
fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(out + '/list.txt', r.text); r.pictures.forEach((s, i) => fs.writeFileSync(`${out}/${i}.webp`, Buffer.from(s.split(',')[1], 'base64'))); console.log(r.text);
