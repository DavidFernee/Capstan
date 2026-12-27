// Photographs what looks.cap printed, several views in one sheet.
//   node look.mjs said.txt out.jpg VIEW...     a VIEW is things|others,yaw,height,away,aim across,aim up,day|night (millimetres)
import fs from 'fs'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [said, out, ...asked] = process.argv.slice(2), W = 640, H = 480;
const shapes = [], sets = { things: [], others: [] }, lamps = [], one = 2 ** 24;
for (const l of fs.readFileSync(said, 'utf8').split('\n')) {
  const w = l.split(' '), n = w.map(Number);
  if (w[0] === 'shape') shapes.push([n[2], n[3], n.slice(4)]);
  if (sets[w[0]]) sets[w[0]].push(...n.slice(1));
  if (w[0] === 'lamp') lamps.push(...n.slice(1), 3500, 0xffb45e);
}
const views = (asked.length ? asked : ['things,0,620,4200,0,560,day']).map(v => {
  const [which, yaw, up, away, aim, aimy, light] = v.split(','), things = sets[which], a = yaw * Math.PI / 180, A = +away * 16;
  const ex = Math.sin(a) * A + aim * 16, ez = Math.cos(a) * A, ey = up * 16, d = [aim * 16 - ex, aimy * 16 - ey, -ez], dl = Math.hypot(...d), f = d.map(v => v / dl);
  const r0 = [-f[2], 0, f[0]], rl = Math.hypot(...r0), r = r0.map(v => v / rl), u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  return { light, list: [1, ...[ex, ey, ez].map(Math.round), ...[...r, ...u, ...f].map(v => Math.round(v * one)), 3400, things.length / 14, ...things, 0, 0, 0, ...(light === 'night' ? [lamps.length / 5, ...lamps] : [0])] };
});
const floor = [0, 0, 0, 0, 16, 0, 4, 2]; for (const [x, z] of [[-1, 1], [1, 1], [1, -1], [-1, -1]]) floor.push(x * 9000, 0, z * 9000, 0, 16383, 0, 0x8fa06a, 0); floor.push(0, 1, 2, 0, 2, 3);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage();
p.on('pageerror', e => console.log('' + e));
await p.setContent(`<canvas id=c width=${W} height=${H}></canvas><script>` + ['screen', 'scene'].map(f => fs.readFileSync(`research/keel-draw/web/${f}.js`, 'utf8')).join('\n') + ';window.Scene=Scene</script>');
const jpg = await p.evaluate(async ({ wasm, shapes, views, floor, W, H }) => {
  const c = document.getElementById('c'), s = await Scene.open({ canvas: c, wasm: Uint8Array.from(atob(wasm), c => c.charCodeAt(0)), light: false, near: .1, far: 200 });
  const sheet = document.createElement('canvas'), across = Math.min(views.length, 3); sheet.width = W * across; sheet.height = H * Math.ceil(views.length / across);
  s.cleared(); for (const [k, reach, l] of shapes) s.model(k, reach, l); s.model(5, 500, floor); s.settled();
  views.forEach(({ light, list }, n) => {
    s.weather(light === 'night' ? { sun: [-.42, .6, .68], sunlight: [.42, .55, .85], cover: .3, strength: .13, ground: [.02, .03, .05], exposure: 1.5, glow: .07 } : { sun: [-.5, .62, .6], cover: .3 });
    for (let i = 0; i < 6; i++) s.draw(list, list, 1, 1 + n + i / 30);
    sheet.getContext('2d').drawImage(c, n % across * W, Math.floor(n / across) * H);
  });
  return sheet.toDataURL('image/jpeg', .9);
}, { wasm: fs.readFileSync('build/scene.wasm').toString('base64'), shapes, views, floor, W, H });
fs.writeFileSync(out, Buffer.from(jpg.split(',')[1], 'base64')); await b.close();
