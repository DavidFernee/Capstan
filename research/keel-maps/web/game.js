// Carries clicks to the war game and its answers back. The rules, the enemy, the board and the words are Capstan's (game.cap, game_view.cap).
{
const $ = i => document.getElementById(i), KEY = 'road-to-beersheba-1', PLACES = 23, OURS = 16;
let E, chosen = 6, mask = 0, told = [], word = '', dead = false;
const say = (a, b = 0) => { const p = E.w_say(a, b), n = E.w_long(); return new TextDecoder().decode(new Uint8Array(E.memory.buffer, p, n)); };
const at = (w, i) => E.w_at(w, i), over = () => at(8, 6);
const el = (t, props = {}, ...kids) => { const e = Object.assign(document.createElement(t), props); e.append(...kids.filter(k => k != null)); return e; };
const state = () => Array.from({ length: E.w_size() }, (_, i) => E.w_keep(i));
const restore = s => { if (!Array.isArray(s) || s.length !== E.w_size() || !s.every(Number.isInteger)) return false; if (s.every((v, i) => E.w_back(i, v))) return true; E.w_new(seed()); return false; };
const seed = () => crypto.getRandomValues(new Uint32Array(1))[0] & 0xffffff;
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(state())); } catch {} window.claude?.hot?.snapshot?.(() => ({ s: state() })); };
const guard = f => (...a) => { if (dead) return; try { return f(...a); } catch (x) { dead = true; $('say').textContent = `The game stopped on a fault (${E ? E.w_where() : 'not loaded'}). Reload the page to go on from your last order.`; console.error(x); } };

function draw() {
  const c = $('board'), p = E.w_draw(chosen, mask);
  c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(E.memory.buffer, p, 1200 * 860 * 4).slice(), 1200, 860), 0, 0);
}
const units = (p, from, to) => { const l = []; for (let u = from; u < to; u++) if (at(3, u) === p) l.push(u); return l; };
const free = p => units(p, 0, OURS).filter(u => at(5, u) < 0).reduce((m, u) => m | 1 << u, 0);
const btn = (text, on, props = {}) => el('button', { type: 'button', textContent: text, onclick: guard(on), ...props });
const act = (what, p, label) => { const no = E.w_why(what, p), n = E.w_cost(what); return btn(`${label} (${n})`, () => { word = say(5, E.w_ask(what, p)); show(); }, { disabled: no !== 0, title: no ? say(5, no) : '' }); };
const HOLD = ['Held by us', 'Held by the Ottomans', 'Nobody holds it'], WORKS = ['No works', 'Shallow trenches', 'Trenches', 'Deep trenches', 'Redoubts'], WATER = ['No water', 'Water for one formation', 'Water for two', 'Water for three'];

function choose(p) {
  if (p < 0) return;
  word = '';
  const go = []; for (let u = 0; u < OURS; u++) if (mask >> u & 1 && E.w_may(u, p) > 0) go.push(u);
  if (go.length && !over()) { for (const u of go) { const no = E.w_send(u, p); if (no) word = say(5, no); } chosen = p; mask = 0; }
  else { chosen = p; mask = over() ? 0 : free(p); }
  show();
}
function place() {
  const p = chosen, box = $('place'), kids = [];
  kids.push(el('h3', { textContent: say(0, p) }), el('p', { className: 'soft', textContent: `${HOLD[at(0, p)]}. ${WORKS[at(1, p)]}. ${WATER[at(2, p)]}.` }));
  const ours = units(p, 0, OURS), theirs = units(p, OURS, 26);
  if (ours.length) {
    kids.push(el('ul', { className: 'units' }, ...ours.map(u => {
      const to = at(5, u), on = mask >> u & 1, li = el('li');
      li.append(btn(`${say(2, u)}, strength ${at(4, u)} of ${E.w_full(u)}`, () => { mask ^= 1 << u; show(); }, { className: 'pickunit', ariaPressed: !!on, disabled: to >= 0 || !!over() }));
      if (to >= 0) li.append(el('span', { className: 'soft', textContent: `${E.w_may(u, to) === 2 ? 'Attacks' : 'Goes to'} ${say(0, to)} ` }), btn('Cancel', () => { E.w_send(u, -1); mask = 0; show(); }, { className: 'small' }));
      return li;
    })));
    if (!over()) kids.push(el('p', { className: 'soft', textContent: mask ? 'Now tap a ringed place on the map. A red ring is an attack.' : 'Pick a formation to give it an order.' }),
      el('div', { className: 'acts' }, act(1, p, 'Dig in'), act(2, p, 'Sink wells'), act(3, p, 'Rest and refit')));
  }
  if (theirs.length) kids.push(el('p', {}, el('strong', { textContent: 'Ottoman: ' }), theirs.map(u => `${say(2, u)} (${at(4, u)})`).join(', ')));
  box.replaceChildren(...kids);
}
const CORPS = ['Chauvel', 'Chetwode', 'Bulfin'];
function fights() {
  const kids = [];
  for (let p = 0; p < PLACES; p++) {
    const odds = E.w_odds(p); if (odds < 0) continue;
    const who = []; for (let u = 0; u < OURS; u++) if (at(5, u) === p) who.push(u);
    kids.push(el('div', { className: 'fight' }, el('h3', { textContent: `Attack on ${say(0, p)}: ${odds} in 100` }), el('p', { className: 'soft', textContent: `${CORPS[E.w_lead(p)]} commands. Troops from another corps count three-quarters.` }),
      el('ul', { className: 'units' }, ...who.map(u => el('li', {}, el('span', { textContent: say(2, u) + ' ' }), E.w_horse(u) ? btn(at(6, u) ? 'Charging mounted' : 'Fighting on foot', () => { E.w_mount(u); show(); }, { className: 'small', ariaPressed: !!at(6, u) }) : null, E.f_may(u) === 0 ? btn(at(6, u) ? 'Ride with them yourself' : 'Go in with them yourself', () => ride(u), { className: 'small' }) : null, btn('Cancel', () => { E.w_send(u, -1); show(); }, { className: 'small' })))),
      at(7, p) ? el('p', { textContent: 'The heavy guns are laid on it.' }) : el('div', { className: 'acts' }, act(4, p, 'Bring up the heavy guns'))));
  }
  $('fights').replaceChildren(...kids);
}
function tree() {
  const cols = [[], []]; let i = 0;
  for (; E.w_link(i, 0) > -2; i++) {
    const side = E.w_link(i, 0), level = E.w_link(i, 1), u = E.w_link(i, 2), row = el('li', { className: 'l' + level });
    const post = say(9, i), man = say(10, i), name = el('span', {}, el('b', { textContent: man }), el('small', { textContent: post }));
    if (u >= 0) {
      const w = at(3, u), s = at(4, u), full = E.w_full(u), where = w === -1 ? 'Destroyed' : w === -2 ? 'Not yet arrived' : say(0, w);
      if (side === 1) name.replaceChildren(el('b', { textContent: post }), el('small', { textContent: man }));
      row.append(btn('', () => { if (w >= 0) { chosen = w; mask = side === 0 && !over() && at(5, u) < 0 ? 1 << u : 0; show(); $('p').checked = true; $('board').scrollIntoView({ block: 'nearest' }); } }, { disabled: w < 0 }));
      row.lastChild.append(name, el('span', { className: 'bar_', role: 'img', ariaLabel: `Strength ${w < 0 ? 0 : s} of ${full}` }, el('i', { style: `width:${w === -1 ? 0 : 100 * s / full}%` })), el('small', { textContent: where }));
    } else row.append(name);
    cols[side].push(row);
  }
  // Allenby at the head, his three corps abreast beneath him, each with its own beneath it.
  const nest = (rows, id) => { const top = rows[0]; top.className = 'head'; const corps = []; for (const r of rows.slice(1)) { if (r.className === 'l1') corps.push([]); corps.at(-1).push(r); } $(id).replaceChildren(el('ul', { className: 'top' }, top), el('div', { className: 'corps' }, ...corps.map(c => el('ul', {}, ...c)))); };
  nest(cols[0], 'ours'); nest(cols[1], 'theirs');
}
function show() {
  const t = at(8, 0), o = over();
  $('date').textContent = o ? say(4, Math.min(t + 1, 14)) : say(4, t);
  $('tally').textContent = `Turn ${t} of 13. Supply ${at(8, 1)}. We hold ${E.w_held(0)} places, they hold ${E.w_held(1)}.`;
  $('news').replaceChildren(...(told.length ? told : [say(8)]).map(s => el('li', { textContent: s })));
  $('say').textContent = word || (o ? '' : told.length ? say(8) : '');
  $('end').hidden = !o; if (o) { $('endt').textContent = say(6); $('endp').textContent = say(7) + ` You lost ${at(8, 7)} steps and cost them ${at(8, 8)}.`; }
  $('go').disabled = !!o; place(); fights();
  $('ruse').replaceChildren(act(5, 0, 'Plant false papers'), el('span', { className: 'soft', textContent: at(8, 5) ? ` The enemy watches Gaza for ${at(8, 5)} more turns.` : ' Draws their eyes to Gaza for three turns.' }));
  $('goto').value = chosen; tree(); draw(); trooper(); keep();
  const f = $('board').parentNode, m = f.parentNode, x = E.w_across(chosen) * f.offsetWidth / 1200;
  if (x < m.scrollLeft + 60 || x > m.scrollLeft + m.clientWidth - 60) m.scrollLeft = x - m.clientWidth / 2;
}
// The trooper: his horse, his war so far, and the ways into the field.
function trooper() {
  const h = at(9, 0), name = i => E.f_say(6, i) && text(E.f_say(6, i)), laid = at(9, 4);
  $('myhorse').textContent = h >= 0 ? name(h) : 'You have no horse';
  $('mystate').textContent = h >= 0 ? `${name(h)} is ${text(E.f_say(7, h))}. ${['He hardly knows you.', 'He is getting used to you.', 'He trusts you.', 'He would follow you anywhere.'][Math.min(at(9, 2), 3)]}`.replace(/He|him/g, w => h === 4 || h === 9 ? { He: 'She', him: 'her' }[w] : w) + ` ${text(E.f_say(17, 0))}. You: ${text(E.f_say(17, 1)).replace(/^./, c => c.toLowerCase())}.` : at(9, 1) ? 'A light horseman without a horse is no use to anybody. Go down to Moascar and see Major Paterson.' : 'Go down to Moascar, by the Canal, and see Major Paterson about one.';
  $('depot').disabled = false; $('depot').textContent = h >= 0 ? `Take ${name(h)} to the depot` : 'Go to the remount depot';
  $('actions').replaceChildren(...Array.from({ length: 14 }, (_, i) => { const here = i === 5; return el('li', { className: here || i < 5 || i === 6 || i === 7 ? 'now' : '' }, el('p', { className: 'soft', textContent: text(E.f_say(10, i)) }), el('div', {}, el('h3', { textContent: text(E.f_say(9, i)) }), el('p', { textContent: text(E.f_say(11, i)) }), here ? el('p', {}, el('button', { type: 'button', className: 'main', textContent: h >= 0 ? 'Ride' : 'You need a horse first', disabled: h < 0, onclick: guard(() => ride(-1)) }), ' ', el('button', { type: 'button', className: 'small', id: 'evening', textContent: 'The evening after', onclick: guard(evening) })) : i < 5 || i === 6 || i === 7 ? el('p', {}, el('button', { type: 'button', className: 'main', id: ['romani', 'magdhaba', 'rafa', 'gaza', 'atawineh', '', 'jerusalem', 'jericho'][i], textContent: h < 0 ? 'You need a horse first' : ['Go out to the line', 'Ride out of El Arish', 'Ride for the frontier', 'Go round behind Gaza', 'Go in through the barley', '', 'Lead your horse over the hills', 'Go down the goat track'][i], disabled: h < 0, onclick: guard([romani, magdhaba, rafa, gaza, atawineh, null, jerusalem, jericho][i]) })) : el('p', { className: 'soft', textContent: 'Still to be built' }))); }));
}
const text = () => new TextDecoder().decode(new Uint8Array(E.memory.buffer, E.f_ptr(), E.w_long()));
const talk = (w, a) => { E.f_say(w, a); return text(); };
function ride(u) { const p = u < 0 ? -1 : at(5, u); FIELD.go(E, talk, () => E.f_out(u, seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json'], guard(how => { if (how === 'done') E.f_done(p); else E.f_quit(); show(); if (how === 'done' && p < 0) evening(); })); }
function romani() { FIELD.go(E, talk, () => E.f_romani(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'romani.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function magdhaba() { FIELD.go(E, talk, () => E.f_magdhaba(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'camels.json', 'romani.json', 'plane.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function rafa() { FIELD.go(E, talk, () => E.f_rafa(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'camels.json', 'romani.json', 'rafa.json', 'relief.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function gaza() { FIELD.go(E, talk, () => E.f_gaza(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'romani.json', 'rafa.json', 'gaza.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function atawineh() { FIELD.go(E, talk, () => E.f_atawineh(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'romani.json', 'plane.json', 'rafa.json', 'summer.json', 'relief.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function jerusalem() { FIELD.go(E, talk, () => E.f_jerusalem(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'romani.json', 'plane.json', 'gaza.json', 'jerusalem.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function jericho() { FIELD.go(E, talk, () => E.f_jericho(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'arms.json', 'herd.json', 'saddled.json', 'romani.json', 'plane.json', 'gaza.json', 'jericho.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function evening() { FIELD.go(E, talk, () => E.f_evening(seed()), ['heads.json', 'riders.json', 'depot.json', 'town.json', 'school.json', 'arms.json', 'herd.json', 'saddled.json', 'relief.json'], guard(how => { if (how === 'done') E.f_slept(); else E.f_quit(); show(); })); }
function depot() { FIELD.go(E, talk, () => E.f_camp(seed()), ['heads.json', 'riders.json', 'depot.json', 'twelve.json', 'herd.json', 'loose.json', 'rafa.json', 'relief.json'], guard(() => { E.f_left(); show(); })); }
function cairo() { FIELD.go(E, talk, () => E.f_cairo(seed()), ['heads.json', 'cairo.json', 'fall.json'], guard(() => { E.f_quit(); show(); }), 'riders.json'); }
const readNews = () => Array.from({ length: at(8, 3) }, (_, i) => say(3, i)).filter(Boolean);

guard(async () => {
  const w = await WebAssembly.instantiate(Uint8Array.from(atob(RULES), c => c.charCodeAt(0)));
  E = w.instance.exports; E._initialize?.();
  if (!E.w_open()) throw Error('fonts');
  let old = window.claude?.hot?.data?.s; if (!old) try { old = JSON.parse(localStorage.getItem(KEY)); } catch {}
  if (Array.isArray(old)) for (const n of [19, 8]) if (old.length === E.w_size() - n) { old = old.concat(state().slice(-n)); break; } // Kept before the trooper, or before how he is, was
  if (old && restore(old)) told = readNews(); else E.w_new(seed());
  $('look').append(el('label', { htmlFor: 'goto', textContent: 'Look at ' }), el('select', { id: 'goto' }));
  $('goto').append(...Array.from({ length: PLACES }, (_, p) => el('option', { value: p, textContent: say(0, p) })));
  $('goto').onchange = guard(() => choose(+$('goto').value));
  $('board').onclick = guard(e => { const r = e.target.getBoundingClientRect(); choose(E.w_pick(Math.round((e.clientX - r.left) * 1200 / r.width), Math.round((e.clientY - r.top) * 860 / r.height))); });
  $('go').onclick = guard(() => { E.w_go(); told = readNews(); word = ''; mask = over() ? 0 : free(chosen); show(); $('date').scrollIntoView({ block: 'nearest' }); });
  let sure = 0; const again = () => { E.w_new(seed()); told = []; word = ''; chosen = 6; mask = free(6); show(); };
  $('again').onclick = guard(() => { if (Date.now() - sure < 4000) { sure = 0; $('again').textContent = 'Start a new war'; again(); } else { sure = Date.now(); $('again').textContent = 'Press again to abandon this one'; setTimeout(() => { $('again').textContent = 'Start a new war'; }, 4000); } });
  $('endb').onclick = guard(again); $('depot').onclick = guard(depot); $('cairo').disabled = false; $('cairo').onclick = guard(cairo);
  mask = over() ? 0 : free(chosen); $('wait').hidden = true; $('table').hidden = false; show();
})().catch(x => { $('wait').textContent = 'The game could not start in this browser. The campaign and battle maps still work.'; console.error(x); });
}
