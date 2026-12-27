// The page: the clock, where to stand and the controls about the class.
import { classroom, SHOTS } from './class.js';
const $ = i => document.getElementById(i), said = ms => `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, '0')}`;
const canvas = $('c'), music = $('music'), WHOLE = 40e6, got = {}; let room, going = false, at = 0, sound = true, own = null, scale = 1, busy = false, last = 0, frames = [], shown = 0;
// The film's shots in the film's order (keel-studio's programs/film), drawn out to the whole class; the film leaves some of it out.
const FILM = [[0, 'room'], [4300, 'piano'], [7900, 'barre'], [12200, 'feet'], [16900, 'third'], [24800, 'room']], filmed = ms => SHOTS[FILM.findLast(([from]) => ms >= from)[1]];
try {
  room = window.room = await classroom(canvas, { people: [0, 1, 2, 3, 4, 5], tell: (part, n) => { got[part] = n; $('got').value = Math.min(Object.values(got).reduce((a, x) => a + x, 0) / WHOLE, 1); } });
  $('wait').hidden = true; for (const k of ['play', 'at', 'measure']) $(k).disabled = false; $('at').max = room.LONG; window.ready = 'yes'; requestAnimationFrame(turn); setTimeout(() => kept({ chip: room.chip, parts: room.times(), wrong: room.wrong.slice(0, 5) }), 6000);
} catch (e) { kept({ failed: String(e.stack || e) }); window.ready = String(e.stack || e); $('got').hidden = true; $('told').textContent = navigator.gpu ? 'The class could not be drawn here: ' + e.message : 'This browser cannot reach the graphics chip. Open this page in a recent Chrome, Edge or Safari, or in the Claude desktop app.'; }

// Where to stand: one of the film's places, or wherever the viewer has walked to, inside the studio's walls and on this side of the mirror.
const within = p => [Math.min(Math.max(p[0], -5.9), 5.9), Math.min(Math.max(p[1], .12), 3.3), Math.min(Math.max(p[2], -2.55), 3.95)];
function camera() { const k = $('camera').value; if (k !== 'own') { const [from, to, lens] = k === 'film' ? filmed(at) : SHOTS[k]; return { from, to, lens }; } const c = Math.cos(own.up); return { from: within([own.to[0] + Math.sin(own.round) * c * own.far, own.to[1] + Math.sin(own.up) * own.far, own.to[2] + Math.cos(own.round) * c * own.far]), to: own.to, lens: own.lens }; }
const sized = () => { const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(devicePixelRatio, 2) * scale; return [Math.max(w * d & ~7, 64), Math.max(h * d & ~7, 64)]; };

// Fewer dots only when pictures really come late (the chip's own timings grow when it is idling, so they can't say that by themselves), never so few that they blur, and more again when there is room.
function fitted(ms, passed) { frames.push([ms, passed]); if (frames.length < 60) return; const mid = k => frames.map(f => f[k]).sort((a, b) => a - b)[30], s = mid(0), late = mid(1) > 21; frames = []; if (late && s > 12 && scale > .7) scale = Math.max(scale * Math.sqrt(12 / s), .7); else if (!late && scale < 1 && s / scale ** 2 < 13) scale = 1; }
// The music's clock moves in steps, so the dance keeps its own, from picture to picture, and leans gently toward the music; only when far from it does it jump.
const kept_time = passed => { const off = music.currentTime * 1000 - at - passed; return at + passed + (Math.abs(off) > 150 ? off : off * .04); };
function turn(now) { requestAnimationFrame(turn); if (busy) return; const passed = Math.min(now - last, 100); last = now;
  if (going) { at = sound && !music.paused ? kept_time(passed) : at + passed; if (at >= room.LONG) { at = room.LONG; stop(); } told(); }
  const [wide, tall] = sized(); room.pictured(at, camera(), { wide, tall }); const m = room.times(); if (m) { const all = m.reduce((a, [, x]) => a + x, 0); fitted(all, passed); if (shown++ % 30 === 0) $('rate').textContent = `${all.toFixed(1)} ms a picture on the graphics chip, ${canvas.width} × ${canvas.height}`; } }
const told = () => { $('at').value = at; $('clock').textContent = `${said(at)} / ${said(room.LONG)}`; };

function stop() { going = false; music.pause(); $('play').textContent = 'Play'; }
const heard = () => { music.currentTime = at / 1000; music.play().catch(() => { sound = false; named(); }); };
function play() { if (at >= room.LONG) moved(0); going = true; $('play').textContent = 'Pause'; last = performance.now(); if (sound) heard(); }
function moved(ms) { at = ms; if (going && sound) music.currentTime = at / 1000; told(); }
const named = () => { $('sound').textContent = sound ? 'Piano on' : 'Piano off'; $('sound').setAttribute('aria-pressed', sound); };
$('play').onclick = () => going ? stop() : play(); $('at').oninput = e => moved(+e.target.value);
$('sound').onclick = () => { sound = !sound; named(); if (going) sound ? heard() : music.pause(); };
addEventListener('keydown', e => { if (e.code === 'Space' && room && !/BUTTON|SELECT/.test(e.target.tagName)) { e.preventDefault(); $('play').click(); } });

const mine = () => { if ($('camera').value === 'own' && own) return; const c = camera(), d = c.from.map((x, i) => x - c.to[i]), far = Math.hypot(...d); own = { round: Math.atan2(d[0], d[2]), up: Math.asin(d[1] / far), far, to: c.to, lens: c.lens }; $('camera').value = 'own'; };
$('camera').onchange = e => { if (e.target.value === 'own') { e.target.value = 'room'; mine(); } }; const fingers = new Map(); let apart = 0;
canvas.onpointerdown = e => { if (!room) return; canvas.setPointerCapture(e.pointerId); fingers.set(e.pointerId, [e.clientX, e.clientY]); apart = 0; };
canvas.onpointermove = e => { const p = fingers.get(e.pointerId); if (!p) return; mine(); fingers.set(e.pointerId, [e.clientX, e.clientY]);
  if (fingers.size === 1) { own.round -= (e.clientX - p[0]) * .004; own.up = Math.min(Math.max(own.up + (e.clientY - p[1]) * .004, -.3), 1.1); } else { const [a, b] = [...fingers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (apart) own.far = Math.min(Math.max(own.far * apart / d, .7), 9); apart = d; } };
canvas.onpointerup = canvas.onpointercancel = e => { fingers.delete(e.pointerId); apart = 0; }; canvas.addEventListener('wheel', e => { e.preventDefault(); if (!room) return; mine(); own.far = Math.min(Math.max(own.far * Math.exp(e.deltaY * .001), .7), 9); }, { passive: false });

// As the film would be made: so many pictures, 50 for each second of the class, one straight after another and none left out.
export async function measured({ from = 0, pictures = 250, size = [1920, 1080], every = 100 } = {}) { busy = true; await room.done(); const into = room.gpu.createTexture({ size, format: navigator.gpu.getPreferredCanvasFormat(), usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC }); const all = []; let wait = null, moving = 0;
  const t0 = performance.now(); for (let i = 0; i < pictures; i++) { const ms = (from + i * every) % room.LONG, [a, b, lens] = filmed(ms), t1 = performance.now(); room.pictured(ms, { from: a, to: b, lens }, { wide: size[0], tall: size[1], into, seed: i }); moving += performance.now() - t1; if (room.times()) all.push(room.times()); if (i % 2) { await wait; wait = room.done(); } } await room.done(); const took = performance.now() - t0;
  into.destroy(); busy = false; return { room: 'class', pictures, took, each: took / pictures, moving: moving / pictures, times: pictures * 20 / took, chip: room.chip, parts: all.at(-1), wrong: room.wrong.slice(0, 5) }; }
window.measured = measured;
// What was measured is kept with the page, for its owner only: which chip, how long, and whatever the chip complained of.
async function kept(what) { try { const db = await window.claude?.use?.('db'); if (db) await db.doc('speeds/' + Date.now()).set(JSON.parse(JSON.stringify({ ...what, seen: `${canvas.width} x ${canvas.height}`, scale }))); } catch { } }
$('measure').onclick = async e => { const b = e.target; stop(); b.disabled = true; b.textContent = 'Measuring'; await new Promise(r => setTimeout(r, 50)); const m = await measured(); kept(m); busy = true; $('rate').textContent = `${m.pictures} pictures at 1920 × 1080 in ${(m.took / 1000).toFixed(1)} s: ${m.times.toFixed(1)} times ${m.times < 1 ? 'the speed of the class' : 'faster than the class'}`; b.textContent = 'Measure speed'; b.disabled = false; setTimeout(() => busy = false, 8000); };
