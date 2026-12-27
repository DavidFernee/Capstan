// Puts a menu over a page that already has a game in it: the layer, the words under the picture, and a sheet for longer words. Needs menus.js.
//
//   const f = await Front.show({ wasm, sounds, sound, tell, on: (id, value) => ..., back, note: 'small print', more: [['Back on the road', () => ...]] });
//   f.sheet(element, 'Close');      shows that element over the menu until it is closed; it goes back where it was
//   f.close();                      the menu goes and its graphics are let go; the page's own canvas and sound are not touched
//
// It throws if the menu cannot be shown, and leaves nothing behind, so that a page can fall back on plain buttons.
const Front = (() => {
'use strict';
const CSS = `.front-menu{position:fixed;inset:0;z-index:20;display:grid;grid-template-rows:1fr auto;background:#0b0c0c;color:#ece6d8;font:500 17px/1.4 "Avenir Next","Segoe UI",system-ui,sans-serif;transition:opacity .35s}
.front-menu.off{opacity:0;pointer-events:none}.front-menu .see{position:relative;min-height:0;background:#000}.front-menu canvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;opacity:1}
.front-menu .things{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.front-menu footer{display:grid;gap:3px;padding:9px max(18px,env(safe-area-inset-right)) max(9px,env(safe-area-inset-bottom)) max(18px,env(safe-area-inset-left))}
.front-menu .say{display:flex;gap:6px 14px;align-items:center;min-height:40px;flex-wrap:wrap}.front-menu .line{flex:1 1 16rem;margin:0;max-width:none}.front-menu footer small{display:block;margin:0;font-size:12.5px;line-height:1.35;color:#a9a497;max-width:none;opacity:1}
.front-menu button{font:inherit;font-size:15px;color:inherit;background:none;border:1px solid #ece6d866;border-radius:3px;padding:8px 14px;min-height:40px;cursor:pointer}.front-menu button:hover{border-color:#ece6d8}.front-menu button:focus-visible{outline:2px solid #e2a24a;outline-offset:2px}
.front-menu .sheet{position:absolute;inset:0;overflow:auto;display:grid;align-content:safe center;justify-items:start;gap:18px;padding:24px max(24px,8vw);background:#0b0c0cf0}`;
let styled = false;
const make = (tag, name, words) => { const e = document.createElement(tag); if (name) e.className = name; if (words) e.textContent = words; return e; };
const show = async o => {
  if (!styled) { document.head.append(make('style', '', CSS)); styled = true; }
  const all = make('div', 'front-menu off'), see = make('div', 'see'), canvas = make('canvas'), things = make('div', 'things'), foot = make('footer'), say = make('div', 'say'), line = make('p', 'line');
  canvas.setAttribute('aria-hidden', 'true'); things.setAttribute('role', 'group'); things.setAttribute('aria-label', o.name || 'The menu'); line.setAttribute('role', 'status');
  say.append(line); for (const [words, act] of o.more || []) { const b = make('button', '', words); b.type = 'button'; b.onclick = act; say.append(b); }
  foot.append(say); if (o.note) foot.append(make('small', '', o.note)); see.append(canvas, things); all.append(see, foot); document.body.append(all);
  let menu = null, up = null, gone = false;
  const close = () => { if (gone) return; gone = true; if (up) up(); if (menu) menu.close(); all.classList.add('off'); setTimeout(() => all.remove(), menu ? 400 : 0); };
  try { menu = await Menu.open({ canvas, wasm: o.wasm, sounds: o.sounds, sound: o.sound, line, things, last: true, tell: o.tell, on: (id, v) => { if (!gone) o.on(id, v); }, back: () => { if (!gone && !up && o.back) o.back(); }, failed: e => { close(); if (o.failed) o.failed(e); } }); } catch (e) { close(); throw e; }
  if (gone) menu.close(); all.classList.remove('off');
  const sheet = (what, words = 'Close') => { if (up || gone) return; const s = make('div', 'sheet'), b = make('button', '', words), was = what.hidden, at = document.createComment(''); s.setAttribute('role', 'dialog'); s.setAttribute('aria-modal', 'true'); b.type = 'button'; what.replaceWith(at); what.hidden = false; s.append(what, b); all.append(s); menu.pause(true); b.focus({ preventScroll: true });
    const key = e => { if (e.code === 'Escape') { e.stopImmediatePropagation(); up(); } }; window.addEventListener('keydown', key, true); up = () => { window.removeEventListener('keydown', key, true); at.replaceWith(what); what.hidden = was; s.remove(); up = null; if (!gone) menu.pause(false); }; b.onclick = () => up(); };
  return { menu, close, sheet, tell: (k, v) => menu.tell(k, v), get open() { return !gone; } };
};
return { show };
})();
