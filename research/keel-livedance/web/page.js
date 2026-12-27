// The page: the clock, the cameras and the controls about her.
import { live, planned } from './live.js';
const $ = i => document.getElementById(i), said = ms => `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, '0')}`;
const canvas = $('c'), music = $('music'); let her, going = false, at = 20000, sound = true, typed = false, own = null, scale = 1, busy = false, last = 0, frames = [], lost = 0;
const WHOLE = 24.2e6; const got = {};
try { her = window.live = await live(canvas, { tell: (part, n) => { got[part] = n; $('got').value = Math.min(Object.values(got).reduce((a, x) => a + x, 0) / WHOLE, 1); } }); $('wait').hidden = true; $('play').disabled = $('measure').disabled = $('score').disabled = false; $('at').max = her.lasts; her.begin(at); window.ready = 'yes'; requestAnimationFrame(turn); setTimeout(() => kept({ chip: her.chip, parts: her.marks?.ms, wrong: her.wrong.slice(0, 5) }), 6000); }
catch (e) { kept({ failed: String(e.stack || e) }); window.ready = String(e.stack || e); $('got').hidden = true; $('told').textContent = navigator.gpu ? 'She could not be drawn here: ' + e.message : 'This browser cannot reach the graphics chip. Open this page in a recent Chrome, Edge or Safari, or in the Claude desktop app.'; }

// Where to stand: one of the film's cameras, or wherever the viewer has walked to.
function camera() { const k = $('camera').value; if (k !== 'own') return her.shot(k === 'film' ? planned(at, her.lasts) : +k); const c = Math.cos(own.up), m = [her.her.slow[0], 1.0 + own.lift, her.her.slow[2]];
  return { from: [m[0] + Math.sin(own.round) * c * own.far, Math.max(m[1] + Math.sin(own.up) * own.far, .12), m[2] + Math.cos(own.round) * c * own.far], to: m, lens: 60 }; }
function sized() { const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(devicePixelRatio, 2) * scale; her.size([Math.max(w * d & ~7, 64), Math.max(h * d & ~7, 64)]); }

// Fewer dots only when pictures really come late (the chip's own timings grow when it is idling, so they can't say that by themselves), never so few that they blur, and more again when there is room.
function fitted(ms, passed) { frames.push([ms, passed]); if (frames.length < 60) return; const mid = k => frames.map(f => f[k]).sort((a, b) => a - b)[30], s = mid(0), late = mid(1) > 21; frames = []; if (late && s > 12 && scale > .7) scale = Math.max(scale * Math.sqrt(12 / s), .7); else if (!late && scale < 1 && s / scale ** 2 < 13) scale = 1; }
// The music's clock moves in steps, so the dance keeps its own, from picture to picture, and leans gently toward the music; only when far from it does it jump.
const kept_time = passed => { const off = music.currentTime * 1000 - at - passed; return at + passed + (Math.abs(off) > 150 ? off : off * .04); };
function turn(now) { requestAnimationFrame(turn); if (busy) return; const passed = Math.min(now - last, 100); last = now;
  if (going) { at = sound && !typed && !music.paused ? kept_time(passed) : at + passed; if (at >= her.lasts) { at = her.lasts; stop(); } her.go(at); $('at').value = at; $('clock').textContent = `${said(at)} / ${said(her.lasts)}`; }
  sized(); her.draw(camera(), { seed: now % 1000 }); const m = her.marks?.ms; if (m) { fitted(m.all, passed); lost++; if (lost % 30 === 1) $('rate').textContent = `${m.all.toFixed(1)} ms a picture on the graphics chip, ${canvas.width} × ${canvas.height}`; } }

function stop() { going = false; music.pause(); $('play').textContent = 'Play'; }
function play() { if (at >= her.lasts) moved(0); going = true; $('play').textContent = 'Pause'; last = performance.now(); if (sound && !typed) { music.currentTime = at / 1000; music.play().catch(() => { sound = false; named(); }); } }
function moved(ms) { at = ms; her.begin(at); if (going && sound && !typed) music.currentTime = at / 1000; $('at').value = at; $('clock').textContent = `${said(at)} / ${said(her.lasts)}`; }
const named = () => { $('sound').disabled = typed; $('sound').textContent = typed ? 'No music' : sound ? 'Music on' : 'Music off'; $('sound').setAttribute('aria-pressed', sound); };
$('play').onclick = () => going ? stop() : play(); $('at').oninput = e => moved(+e.target.value);
$('sound').onclick = () => { sound = !sound; named(); if (going) { if (sound) { music.currentTime = at / 1000; music.play().catch(() => { }); } else music.pause(); } };
addEventListener('keydown', e => { if (e.code === 'Space' && !/BUTTON|SELECT|TEXTAREA/.test(e.target.tagName)) { e.preventDefault(); $('play').click(); } });

const mine = () => { if ($('camera').value === 'own' && own) return; const c = camera(), m = [her.her.slow[0], 1, her.her.slow[2]], d = c.from.map((x, i) => x - m[i]), far = Math.min(Math.max(Math.hypot(...d), 1.2), 9); own = { round: Math.atan2(d[0], d[2]), up: Math.min(Math.max(Math.asin(d[1] / Math.hypot(...d)), -.1), 1.2), far, lift: 0 }; $('camera').value = 'own'; };
$('camera').onchange = e => { if (e.target.value === 'own') { e.target.value = '2'; mine(); } }; const held = new Map(); let apart = 0;
canvas.onpointerdown = e => { if (!her) return; canvas.setPointerCapture(e.pointerId); held.set(e.pointerId, [e.clientX, e.clientY]); apart = 0; };
canvas.onpointermove = e => { const p = held.get(e.pointerId); if (!p) return; mine(); held.set(e.pointerId, [e.clientX, e.clientY]);
  if (held.size === 1) { own.round -= (e.clientX - p[0]) * .006; own.up = Math.min(Math.max(own.up + (e.clientY - p[1]) * .005, -.15), 1.2); } else { const [a, b] = [...held.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (apart) own.far = Math.min(Math.max(own.far * apart / d, .8), 12); apart = d; } };
canvas.onpointerup = canvas.onpointercancel = e => { held.delete(e.pointerId); apart = 0; }; canvas.addEventListener('wheel', e => { e.preventDefault(); if (!her) return; mine(); own.far = Math.min(Math.max(own.far * Math.exp(e.deltaY * .001), .8), 12); }, { passive: false });

// A score typed here. Capstan reads it (score.wasm, keel-stave's own reader), and says every fault by its line; the movement it gives is danced as the film's is.
const SCORES = { 'to-an-arabesque': 'From fifth to an arabesque', 'getting-about': 'Getting about', 'first-position': 'First position', 'class-plies': 'Class: pliés', 'class-battements': 'Class: battements', 'class-slow-legs': 'Class: slow legs', 'class-arabesques': 'Class: arabesques', 'class-turns': 'Class: turns', 'class-small-jumps': 'Class: small jumps', 'class-big-jump': 'Class: a big jump', 'class-travelling': 'Class: travelling', 'dying-swan': 'The Dying Swan' };
$('scores').append(...Object.entries(SCORES).map(([k, v]) => new Option(v, k))); let reader;
async function reads(text) { if (!reader) { const got = await WebAssembly.instantiate(await (await fetch('score.wasm')).arrayBuffer(), new Proxy({}, { get: () => new Proxy({}, { get: () => () => 0 }) })); reader = got.instance.exports; reader._initialize?.(); }
  const b = new TextEncoder().encode(text); if (b.length > reader.most()) return { faults: ['This score is too long to be read here.'] }; new Uint8Array(reader.memory.buffer, reader.text(), b.length).set(b); let r; try { r = reader.dance(b.length); } catch { reader = null; return { faults: ['This score could not be read.'] }; }
  const o = new TextDecoder().decode(new Uint8Array(reader.memory.buffer, reader.said(), reader.length())); return r === 0 ? { movement: o } : { faults: r === 1 ? o.split('\n').filter(x => x.trim()) : ['This score is too long to be read here.'] }; }
async function shown(name) { try { const r = await fetch(`scores/${name}.txt`); if (!r.ok) throw new Error(); $('words').value = await r.text(); $('words').scrollTop = 0; $('heard').textContent = ''; $('faults').replaceChildren(); } catch { $('heard').textContent = 'That score could not be fetched. Try again.'; } }
const paper = open_ => { $('paper').hidden = !open_; $('score').setAttribute('aria-expanded', open_); if (open_ && !$('words').value) shown($('scores').value); if (!open_) $('score').focus(); };
$('score').onclick = () => paper($('paper').hidden); $('shut').onclick = () => paper(false); $('scores').onchange = e => shown(e.target.value); $('paper').addEventListener('keydown', e => { if (e.key === 'Escape') paper(false); });
function ready(from) { at = from; $('at').max = her.lasts; named(); moved(from); }
export async function danced(text) { stop(); busy = true; $('dance').disabled = true; $('faults').replaceChildren(); $('heard').textContent = 'Reading the score'; const t0 = performance.now(); await new Promise(r => setTimeout(r, 30));
  try { const { movement, faults } = await reads(text); if (faults) { $('heard').textContent = faults.length === 1 ? 'One thing to put right:' : `${faults.length} things to put right:`; $('faults').append(...faults.map(f => { const li = document.createElement('li'), b = document.createElement('button'); b.textContent = f; b.onclick = () => { const n = +(/^line (\d+)/.exec(f)?.[1] || 0); if (!n) return; const l = $('words').value.split('\n'), z = l.slice(0, n - 1).reduce((a, x) => a + x.length + 1, 0); $('words').focus(); $('words').setSelectionRange(z, z + l[n - 1].length); }; li.append(b); return li; })); return { faults }; }
    $('heard').textContent = 'Working out the dance'; await new Promise(r => setTimeout(r, 30)); her.given(movement); typed = true; ready(0); $('heard').textContent = `${(her.lasts / 1000).toFixed(1)} seconds of dance, ready in ${((performance.now() - t0) / 1000).toFixed(1)}.${her.mended() ? ` ${her.mended().toFixed(1)} seconds of it had an arm, a leg or a joint where no body could have it, or led up to that, and were changed.` : ''}`; busy = false; if (innerWidth < 1000) paper(false); play(); return { lasts: her.lasts }; }
  catch (e) { typed = false; ready(20000); $('heard').textContent = 'She could not dance that: ' + e.message; return { faults: [e.message] }; } finally { busy = false; $('dance').disabled = false; } }
$('dance').onclick = () => danced($('words').value); $('back').onclick = () => { stop(); her.stock(); typed = false; ready(0); $('heard').textContent = 'The Dying Swan again, with its music.'; };
window.danced = danced;

// As the film would be made: so many pictures, 50 for each second of the dance, one straight after another and none left out.
export async function measured({ from = 20000, pictures = 250, size = [1920, 1080], cut = 1, which } = {}) { busy = true; await her.done(); her.size(size); const to = her.gpu.createTexture({ size, format: navigator.gpu.getPreferredCanvasFormat(), usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC }); her.begin(from); let moving = 0; const all = []; let wait = null;
  const t0 = performance.now(); for (let i = 1; i <= pictures; i++) { const t1 = performance.now(), ms = from + i * 20; her.go(ms); moving += performance.now() - t1; her.draw(her.shot(which || planned(ms, her.lasts)), { seed: i, into: to, cut }); if (her.marks?.ms) all.push(her.marks.ms); if (i % 2 === 0) { await wait; wait = her.done(); } } await her.done(); const took = performance.now() - t0;
  to.destroy(); busy = false; moved(at); return { pictures, took, each: took / pictures, moving: moving / pictures, times: pictures * 20 / took, chip: her.chip, parts: all.at(-1), wrong: her.wrong.slice(0, 5) }; }
window.measured = measured;
// What was measured is kept with the page, for its owner only: which chip, how long, and whatever the chip complained of.
async function kept(what) { try { const db = await window.claude?.use?.('db'); if (db) await db.doc('speeds/' + Date.now()).set(JSON.parse(JSON.stringify({ ...what, seen: `${canvas.width} x ${canvas.height}`, scale }))); } catch { } }
$('measure').onclick = async e => { const b = e.target; stop(); b.disabled = true; b.textContent = 'Measuring'; await new Promise(r => setTimeout(r, 50)); const m = await measured(); kept(m); busy = true; $('rate').textContent = `${m.pictures} pictures at 1920 × 1080 in ${(m.took / 1000).toFixed(1)} s: ${m.times.toFixed(1)} times ${m.times < 1 ? 'the speed of the dance' : 'faster than the dance'}`; b.textContent = 'Measure speed'; b.disabled = false; setTimeout(() => busy = false, 8000); };
