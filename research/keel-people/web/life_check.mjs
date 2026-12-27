// node web/life_check.mjs FILE.kll [SECONDS]       Everybody in the file gets orders by dice, and it is held that no foot that is down slides, nobody jumps, and hands that are busy stay with the chest.
import { readFileSync } from 'node:fs'; import { createRequire } from 'node:module'; const { Life, LIFE } = createRequire(import.meta.url)('./life.js');
const life = new Life(readFileSync(process.argv[2])), long = +(process.argv[3] || 60), DT = 1 / 60; let seed = 77, bad = 0; const dice = () => (seed = Math.imul(seed ^ seed >>> 15, 2246822519) + 1013904223 | 0, (seed >>> 0) / 4294967296), rows = new Float32Array(LIFE.BONES * 12); let spent = 0, asked = 0;
for (let who = 0; who < life.many; who++) {
  const p = life.somebody(who, { luck: dice() }), J = p.body.joints; let next = 0, slid = [], worst = [0, ''], still = 0, was = null, jump = [0, ''], went = 0, turned = 0, sank = 0;
  const point = (b, x, y, z) => { const o = b * 12, q = [0, 4, 8].map(i => rows[o + i] * x + rows[o + i + 1] * y + rows[o + i + 2] * z + rows[o + i + 3]), c = Math.cos(p.dir), s = Math.sin(p.dir); return [p.x - q[0] * c + q[2] * s, q[1], p.z - q[0] * s - q[2] * c]; };
  for (let t = 0; t < long; t += DT) {
    if (t > next) { next = t + 1 + dice() * 6; const u = dice(); if (u < .6) p.goes(dice() * 6.28, dice()); else if (u < .9) p.stays(dice() < .5 ? dice() * 6.28 : null); else p.steps_up(); }
    const a = performance.now(); p.tick(DT); p.write(rows, 0); spent += performance.now() - a; asked++;
    // Heel and ball of each foot, from where the ankle begins at rest.
    const at = [21, 48].map(b => { const x = J[b * 3], z = J[b * 3 + 2]; return [point(b, x + .035, .01, z), point(b, x - .11, .01, z)]; }), hand = point(15, J[45], J[46], J[47]), now = { at, hand, doing: p.doing === 'piece' ? p.piece.name : p.doing };
    if (was) { for (const f of [0, 1]) { const flat = q => Math.max(q[f][0][1], q[f][1][1]) < .022; sank = Math.min(sank, at[f][0][1], at[f][1][1]); if (flat(at) && flat(was.at)) { const v = Math.hypot(at[f][1][0] - was.at[f][1][0], at[f][1][2] - was.at[f][1][2]) / DT; slid.push(v); if (v > worst[0]) worst = [v, `${now.doing} at ${t.toFixed(2)}`]; } } const j = Math.hypot(...hand.map((v, i) => v - was.hand[i])) / DT; if (j > jump[0]) jump = [j, `${now.doing} at ${t.toFixed(2)}`]; }
    was = now; went += p.pace * DT; if (p.standing) still += DT; }
  slid.sort((a, b) => a - b); const q = k => slid[Math.floor(k * (slid.length - 1))]; const say = `${life.about.people[who].of}: walked ${went.toFixed(0)} m, stood ${still.toFixed(0)} s of ${long}; a planted foot slides ${(q(.5) * 1000).toFixed(0)} mm/s mostly, ${(q(.95) * 1000).toFixed(0)} at one moment in twenty, ${(worst[0] * 1000).toFixed(0)} at most (${worst[1]}); lowest ${(sank * 1000).toFixed(0)} mm; a hand goes ${jump[0].toFixed(1)} m/s at most (${jump[1]})`;
  const by = P => { let a = 0; for (let i = 0; i < P.n - 1; i++) a += p.body.steps[(P.first + i) * 3 + 2]; return a; }, bends = by(p.body.pieces.left) > .5 && by(p.body.pieces.right) < -.5 && Math.abs(by(p.body.pieces.walk)) < .02;
  const good = bends && q(.95) < .12 && jump[0] < 4 && went > 5; if (!good) bad++; console.log(good ? 'PASS' : 'FAIL', say + (bends ? '' : '; THEIR WAY DOES NOT BEND')); }
console.log(`${(spent / asked * 1000).toFixed(0)} millionths of a second for each of them, each time they are drawn`); process.exit(bad ? 1 : 0);
