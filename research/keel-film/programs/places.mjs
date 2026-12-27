// Photographs what places.cap printed. node places.mjs said.txt out.jpg VIEW...    a VIEW is place*10+light,x,y,z of the eye,x,y,z looked at (metres)
import fs from 'fs'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [said, out, ...asked] = process.argv.slice(2), W = 640, H = 360, one = 2 ** 24, all = {};
for (const l of fs.readFileSync(said, 'utf8').split('\n')) { const [what, name, ...n] = l.split(' '); if (!name) continue; const a = all[name] ??= { shapes: [] }, v = n.map(Number); if (what === 'shape') a.shapes.push([v[0], v[1], v.slice(2)]); else a[what] = v; }
const views = asked.map(t => {
  const [name, ...v] = t.split(',').map(Number), e = v.slice(0, 3), d = v.slice(3).map((a, i) => a - e[i]), dl = Math.hypot(...d), f = d.map(v => v / dl), rl = Math.hypot(f[2], f[0]), r = [-f[2] / rl, 0, f[0] / rl], u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  return { name, list: [1, ...e.map(v => Math.round(v * 16000)), ...[...r, ...u, ...f].map(v => Math.round(v * one)), 3400, ...all[name].list.slice(1)] };
});
const used = Object.fromEntries(views.map(v => [v.name, { shapes: all[v.name].shapes, sky: all[v.name].sky }]));
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage();
p.on('pageerror', e => console.log('' + e));
await p.setContent(`<canvas id=c width=${W} height=${H}></canvas><script>` + ['screen', 'scene'].map(f => fs.readFileSync(`research/keel-draw/web/${f}.js`, 'utf8')).join('\n') + ';window.Scene=Scene</script>');
const jpg = await p.evaluate(async ({ wasm, used, views, W, H }) => {
  const c = document.getElementById('c'), s = await Scene.open({ canvas: c, wasm: Uint8Array.from(atob(wasm), c => c.charCodeAt(0)), light: false, near: .1, far: 900 }), three = (l, i) => l.slice(i, i + 3).map(v => v / 1000);
  const sheet = document.createElement('canvas'), across = Math.min(views.length, 2); sheet.width = W * across; sheet.height = H * Math.ceil(views.length / across); let on = null;
  views.forEach(({ name, list }, n) => {
    if (on !== name) { on = name; const k = used[name].sky.map(v => v / 1000); s.weather({ sun: k.slice(0, 3), sunlight: k.slice(3, 6), cover: k[6], storm: k[7], dust: k[8], under: k[9], gap: k[10], strength: k[11], lift: k.slice(12, 15), ground: k.slice(15, 18), thick: k[18] / 1000, exposure: k[19], glow: k[20], contrast: k[21], wetair: k[22], rain: k[23], mud: k[24], tide: k[25], wind: k.slice(26, 29) }); s.cleared(); for (const [k, reach, l] of used[name].shapes) s.model(k, reach, l); s.settled(); }
    for (let i = 0; i < 4; i++) s.draw(list, list, 1, 1 + n + i / 30);
    sheet.getContext('2d').drawImage(c, n % across * W, Math.floor(n / across) * H);
  });
  return sheet.toDataURL('image/jpeg', .9);
}, { wasm: fs.readFileSync('build/scene.wasm').toString('base64'), used, views, W, H });
fs.writeFileSync(out, Buffer.from(jpg.split(',')[1], 'base64')); await b.close();
