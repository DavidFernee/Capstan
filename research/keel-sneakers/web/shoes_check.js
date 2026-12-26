// What must be so of shoes.js: made-up people walk, stop dead and pivot, and the sounds asked for are counted.     node shoes_check.js
'use strict';
const { Shoes } = require('./shoes.js'); let bad = 0; const that = (ok, what) => { console.log((ok ? 'PASS: ' : 'FAIL: ') + what); if (!ok) bad++; };
const node = () => ({ gain: { value: 1 }, connect() { } });
// Speed along x at each moment, a foot down for 250 ms of each 500 and lifted 12 cm between, and how the feet point.
function heard(ms, speed, turn, frame = 16) {
  const s = new Shoes({ createGain: node, createConvolver: node }, {}), got = []; let now = 0, x = 0; s.told = (kind, shoe) => got.push([now, kind, shoe]);
  for (now = 0; now < ms; now += frame) { x += speed(now) * frame / 1000; const foot = off => { const u = ((now + off) % 500) / 500, moving = speed(now) > .3; return { at: [x, .08 + (moving && u > .5 ? .12 * Math.sin((u - .5) * 2 * Math.PI) : 0), 0], turn: turn(now) }; }; s.moment(now, [{ id: 3, shoe: Shoes.NETBALL, hips: [x, .9, 0], feet: [foot(0), foot(250)] }]); }
  return got; }
const count = (got, kind) => got.filter(g => g[1] === kind).length, still = () => 0;
let g = heard(4000, still, still); that(g.length === 0, 'somebody who stands is silent');
g = heard(4000, () => 1.4, still); that(count(g, 'step') >= 14 && count(g, 'step') <= 17 && count(g, 'slide') + count(g, 'turn') === 0, `a steady walk is ${count(g, 'step')} footfalls in 4 s, two a step's time, and no squeak`);
g = heard(60000, t => 4 + .35 * Math.sin(t / 500 * 4 * Math.PI), still); that(count(g, 'step') > 200 && count(g, 'slide') + count(g, 'turn') === 0, `a minute's steady run, speeding and slowing a little each step, is ${count(g, 'step')} footfalls and no squeak`);
g = heard(60000, t => 3 + 1.1 * Math.sin(t / 2000 * 2 * Math.PI) ** 9, still); that(count(g, 'slide') <= count(g, 'step') / 30, `a minute of hard bursts squeaks seldom: ${count(g, 'slide')} in ${count(g, 'step')} steps`);
// From 4 m/s to nothing in 0.3 s, 13 m/s2: more than any shoe holds.
g = heard(2200, t => t < 1200 ? 4 : Math.max(.31, 4 - (t - 1200) * .0133), still); that(count(g, 'slide') >= 1 && count(g, 'slide') <= 2 && g.find(e => e[1] === 'slide')[0] > 1200, `stopping dead from 4 m/s squeaks: ${count(g, 'slide')}`);
g = heard(3000, still, t => t < 1000 || t > 1300 ? 0 : (t - 1000) * .012); that(count(g, 'turn') >= 1 && count(g, 'turn') <= 4, `a pivot at 12 radians a second squeaks: ${count(g, 'turn')}`);
that(heard(4000, () => 1.4, still, 16).length === heard(4000, () => 1.4, still, 33).length, 'the same at 30 pictures a second as at 60'); that(g.every(e => e[2] === Shoes.NETBALL), 'in the shoes they wear');
const all = Array.from({ length: 200 }, (_, i) => Shoes.pair(i)); that(Math.min(...all) >= .85 && Math.max(...all) <= 1.2 && Math.max(...all) - Math.min(...all) > .25, 'pairs differ, and by no more than they should');
process.exit(bad ? 1 : 0);
