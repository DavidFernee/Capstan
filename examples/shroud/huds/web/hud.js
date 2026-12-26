// Puts a Shroud heads-up display over a game's picture. The display is a WebAssembly module made from Capstan; this draws its marks with WebGL 2.
//
//   const h = await Hud.open({ over, wasm, fonts: [bytes, bytes], touch, spots: { 1: button, ... }, pressed: slot, scale, tint: [r, g, b], failed });
//   h.tell(slot, number);   h.word(slot, 'words');   any time; what each slot means is at the top of the display's .cap file
//   h.draw(seconds);        once a frame, with the time since the last; it steps sixty times a second whatever the screen does
//   h.show(false);          hides it and stops it drawing      h.close();   it follows the size of `over` by itself
//
// build.sh packs this file with one display and its fonts into build/hud-NAME.js; there wasm and fonts may be left out, and Hud.letters('Name') gives the
// page the same two fonts, light and heavy, for its own words.
// over: an element that fills the picture; the display goes in it as a canvas that takes no presses. spots: the page's own buttons, which are laid over
// the places the display drew for them, so that fingers, Tab and screen readers still find buttons;
// pressed: the slot told which of them are held down, a bit each. Hud.rich(words, element) puts the same words, with their keys and accents, into a page. It throws if there is no WebGL 2.
const Hud = (() => {
'use strict';
const VS = `#version 300 es
precision highp float; layout(location=0) in vec4 a; layout(location=1) in vec4 b; layout(location=2) in vec4 ink; layout(location=3) in vec4 clip_; layout(location=4) in vec4 more;
uniform vec2 size; uniform float soft; flat out vec4 A,B,C,I,M; out vec2 at; out vec2 uv;
void main(){ int kind=int(a.x+.5); vec2 u=vec2(gl_VertexID&1,gl_VertexID>>1),p; float pad=soft+1.5; A=a; B=b; C=clip_; I=ink; M=more; uv=vec2(0.);
 if(kind==0){ p=a.yz+u*vec2(a.w,b.x); uv=b.yz+u*vec2(a.w,b.x); }
 else if(kind==2){ vec2 d=vec2(a.w,b.x)-a.yz; float l=max(length(d),1e-3); d/=l; vec2 n=vec2(-d.y,d.x); float w=b.y*.5+pad; p=a.yz+d*mix(-w,l+w,u.x)+n*mix(-w,w,u.y); }
 else if(kind==4){ vec2 lo=min(a.yz,min(vec2(a.w,b.x),b.yz))-pad,hi=max(a.yz,max(vec2(a.w,b.x),b.yz))+pad; p=mix(lo,hi,u); }
 else if(kind==3){ p=a.yz+(u*2.-1.)*(a.w+b.x*.5+pad); }
 else { vec2 q=(u*2.-1.)*(vec2(a.w,b.x)+pad+b.z*.5+(kind==5?b.y:0.)); float t=b.w; p=a.yz+vec2(q.x*cos(t)-q.y*sin(t),q.x*sin(t)+q.y*cos(t)); }
 at=p; gl_Position=vec4(p/size*vec2(2.,-2.)+vec2(-1.,1.),0.,1.); }`;
const FS = `#version 300 es
precision highp float; flat in vec4 A,B,C,I,M; in vec2 at; in vec2 uv; uniform sampler2D atlas; uniform float soft,edge; uniform vec3 tint; out vec4 o;
float seg(vec2 p,vec2 a,vec2 b){ vec2 d=b-a,q=p-a; return length(q-d*clamp(dot(q,d)/max(dot(d,d),1e-4),0.,1.)); }
void main(){ int kind=int(A.x+.5); vec2 p=at-A.yz; float d=0.,on,dark;
 float in_=1.; if(C.z>C.x){ vec2 lo=at-C.xy,hi=C.zw-at,m=min(lo,hi); in_=clamp(M.y>0.?m.x/M.y:m.x+.5,0.,1.)*clamp(M.z>0.?m.y/M.z:m.y+.5,0.,1.); if(in_<=0.) discard; }
 if(kind==0){ vec2 t=texture(atlas,uv/vec2(textureSize(atlas,0))).rg; on=t.r; dark=t.g; }
 else { if(kind==1||kind==5){ float c=cos(B.w),s=sin(B.w); vec2 q=abs(vec2(p.x*c+p.y*s,p.y*c-p.x*s))-vec2(A.w,B.x)+(kind==5?0.:B.y); d=length(max(q,0.))+min(max(q.x,q.y),0.)-(kind==5?0.:B.y); if(kind==1&&B.z>0.) d=abs(d+B.z*.5)-B.z*.5; }
  else if(kind==2) d=seg(at,A.yz,vec2(A.w,B.x))-B.y*.5;
  else if(kind==3){ float t=atan(p.x,-p.y),h=B.z*.5; d=abs(length(p)-A.w)-B.x*.5; if(B.z<6.283){ t=abs(mod(t-B.y-h+3.14159265,6.2831853)-3.14159265)-h; if(t>0.){ float g=sin(min(t,1.5708))*length(p); d=t>1.5708?1e3:max(d,g); } else d=max(d,t*length(p)); } }
  else { vec2 a=A.yz,b=vec2(A.w,B.x),c=B.yz,e0=b-a,e1=c-b,e2=a-c; float s=sign(e0.x*e2.y-e0.y*e2.x); d=min(seg(at,a,b),min(seg(at,b,c),seg(at,c,a))); vec2 v0=at-a,v1=at-b,v2=at-c; float n=min(min(s*(v0.x*e0.y-v0.y*e0.x),s*(v1.x*e1.y-v1.y*e1.x)),s*(v2.x*e2.y-v2.y*e2.x)); if(n>0.) d=-d; }
  if(kind==5){ if(edge<.5) discard; float k=1.-smoothstep(-.35,1.,d/max(B.y,1.)); k*=k*(2.-k); o=vec4(tint,1.)*(I.a*k*in_); return; }
  on=clamp(.5-d,0.,1.); dark=1.-smoothstep(-.5,soft,d); dark*=dark; }
 if(edge>.5) o=vec4(tint,1.)*(dark*M.x*in_); else o=vec4(I.rgb,1.)*(I.a*on*in_); }`;
const program = (g, v, f) => { const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, v], [g.FRAGMENT_SHADER, f]]) { const q = g.createShader(t); g.shaderSource(q, s); g.compileShader(q); g.attachShader(p, q); } g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(p) || 'the display would not link'); return p; };
const FLOATS = 20, coder = new TextEncoder();
const made = new Map(), compiled = b => { if (!made.has(b)) made.set(b, WebAssembly.compile(b)); return made.get(b); };
let carried = null; const plain = b => Uint8Array.from(atob(b), c => c.charCodeAt(0));
const letters = async name => { if (!carried) return; await Promise.all(carried.fonts.map((b, i) => new FontFace(name, b, { weight: i ? '100 650' : '651 900' }).load().then(f => document.fonts.add(f)))); };
const open = async o => {
  o = { ...carried, ...o }; const module = await compiled(o.wasm), none = () => { throw Error('the display asked for something a page has not got'); }, needs = {}; for (const i of WebAssembly.Module.imports(module)) (needs[i.module] ||= {})[i.name] = none;
  // Some versions of Zig's C library ask for a few random bytes as they start, to guard the stack.
  let mem; const wasi = needs.wasi_snapshot_preview1; if (wasi && wasi.random_get) wasi.random_get = (at, n) => { crypto.getRandomValues(new Uint8Array(mem.buffer, at, n)); return 0; };
  const x = (await WebAssembly.instantiate(module, needs)).exports, canvas = document.createElement('canvas'), over = o.over; mem = x.memory; if (x._initialize) x._initialize(); x.begin(); o.fonts.forEach((b, i) => { const at = x.room(i, b.length); new Uint8Array(x.memory.buffer, at, b.length).set(b); });
  Object.assign(canvas.style, { position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none', display: 'block' }); canvas.setAttribute('aria-hidden', 'true');
  const g = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false }); if (!g) throw Error('there is no WebGL 2'); over.prepend(canvas);
  let prog, where, buffer, sheet, dens = 1, debt = 0, was = 0, shown = true, gone = false, many = 0, data = new Float32Array(0), told = new Map(), said = new Map(), wanted = '', dead = false;
  const trouble = e => { if (dead) return; dead = true; shown = false; canvas.style.display = 'none'; console.error('The display stopped', x.stopped ? x.stopped() : '', e); if (o.failed) o.failed(e); };
  const start = () => { prog = program(g, VS, FS); where = Object.fromEntries(['size', 'soft', 'atlas', 'edge', 'tint'].map(n => [n, g.getUniformLocation(prog, n)])); g.useProgram(prog); g.bindVertexArray(g.createVertexArray()); buffer = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, buffer);
    for (let i = 0; i < 5; i++) { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, 4, g.FLOAT, false, FLOATS * 4, i * 16); g.vertexAttribDivisor(i, 1); } sheet = g.createTexture(); g.bindTexture(g.TEXTURE_2D, sheet); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v);
    g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.clearColor(0, 0, 0, 0); g.uniform1i(where.atlas, 0); g.uniform3fv(where.tint, o.tint || [.02, .03, .04]); many = 0; };
  const letters = () => { const h = x.rows(), at = x.atlas(); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage2D(g.TEXTURE_2D, 0, g.RG8, 1024, Math.max(h, 1), 0, g.RG, g.UNSIGNED_BYTE, new Uint8Array(x.memory.buffer, at, 2048 * Math.max(h, 1))); };
  const edges = () => { const e = document.createElement('div'); e.style.cssText = 'position:fixed;visibility:hidden;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)'; document.body.append(e); const s = getComputedStyle(e), v = ['Left', 'Top', 'Right', 'Bottom'].map(k => parseFloat(s['padding' + k]) || 0); e.remove(); return v; };
  const place = () => { if (!o.spots) return; const l = new Int32Array(x.memory.buffer, x.spots(), 81), have = new Set(); for (let i = 0; i < l[0]; i++) { const [id, a, b, w, h] = l.subarray(1 + i * 5, 6 + i * 5), e = o.spots[id]; if (!e) continue; have.add('' + id); Object.assign(e.style, { position: 'absolute', left: a / 16 / dens + 'px', top: b / 16 / dens + 'px', width: w / 16 / dens + 'px', height: h / 16 / dens + 'px', right: 'auto', bottom: 'auto', margin: 0, webkitTapHighlightColor: 'transparent' }); } for (const [id, e] of Object.entries(o.spots)) e.style.visibility = have.has(id) ? '' : 'hidden'; };
  const size = () => { if (gone || dead) return; const w = over.clientWidth, h = over.clientHeight; if (!w || !h) return; const r = Math.min(devicePixelRatio || 1, 3), key = [w, h, r, o.scale].join(); if (key === wanted) return; wanted = key; dens = r; canvas.width = Math.round(w * r); canvas.height = Math.round(h * r);
    // Bigger on a big screen, a little smaller on a small one; never so small that words are hard to read.
    const least = Math.min(w, h * 1.4), big = (o.scale || 1) * Math.max(.94, Math.min(1.5, .55 + least / 1700)); try { if (!x.open(canvas.width, canvas.height, Math.round(r * big * 256), ...edges().map(v => Math.round(v * r)), o.touch ? 1 : 0)) throw Error('the display could not read its fonts'); letters(); for (const [k, v] of told) x.tell(k, v); for (const [k, v] of said) word_(k, v); place(); many = 0; for (let i = 0; i < 40; i++) x.step(); } catch (e) { trouble(e); } };
  const word_ = (k, s) => { let b = coder.encode(s); if (b.length > 1000) b = b.subarray(0, 1000); new Uint8Array(x.memory.buffer, x.text(), b.length).set(b); x.word(k, b.length); };
  const paint = () => {
    const at = x.frame() >> 2, m = new Int32Array(x.memory.buffer), n = m[at], c = m[at + 1], i0 = at + 2, c0 = i0 + n * 12;
    // Nothing moved: what is on the screen will do.
    let sum = n; for (let i = i0; i < c0 + c * 6; i++) sum = Math.imul(sum ^ m[i], 16777619) + 13 | 0; if (sum === was && many) return; was = sum; many = 1;
    if (data.length < n * FLOATS) data = new Float32Array(n * FLOATS + 2000);
    const T = 6.283185307179586 / 65536; for (let i = 0; i < n; i++) { const q = i0 + i * 12, f = i * FLOATS, k = m[q], v = c0 + m[q + 11] * 6, rgb = m[q + 8]; data[f] = k; for (let j = 1; j < 8; j++) data[f + j] = m[q + j] / 16;
      if (k === 0) for (let j = 3; j < 7; j++) data[f + j] = m[q + j]; else if (k === 3) { data[f + 5] = m[q + 5] * T; data[f + 6] = m[q + 6] >= 65536 ? 7 : m[q + 6] * T; } else if (k !== 2 && k !== 4) data[f + 7] = m[q + 7] * T;
      data[f + 8] = (rgb >> 16 & 255) / 255; data[f + 9] = (rgb >> 8 & 255) / 255; data[f + 10] = (rgb & 255) / 255; data[f + 11] = m[q + 9] / 255; for (let j = 0; j < 4; j++) data[f + 12 + j] = m[v + j] / 16; data[f + 16] = m[q + 10] / 255; data[f + 17] = m[v + 4] / 16; data[f + 18] = m[v + 5] / 16; }
    // The dark edges and grounds first, then the marks.
    g.viewport(0, 0, canvas.width, canvas.height); g.clear(g.COLOR_BUFFER_BIT); if (!n) return; g.uniform2f(where.size, canvas.width, canvas.height); g.uniform1f(where.soft, dens * 3.2); g.bufferData(g.ARRAY_BUFFER, data.subarray(0, n * FLOATS), g.DYNAMIC_DRAW);
    g.uniform1f(where.edge, 1); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, n); g.uniform1f(where.edge, 0); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, n);
  };
  const lost = e => { e.preventDefault(); prog = null; }, back = () => { try { start(); letters(); } catch (e) { trouble(e); } }; canvas.addEventListener('webglcontextlost', lost); canvas.addEventListener('webglcontextrestored', back);
  const down = new Map(), held = () => { let b = 0; for (const id of down.values()) b |= 1 << id; api.tell(o.pressed, b); }; if (o.pressed !== undefined) for (const [id, e] of Object.entries(o.spots || {})) { e.addEventListener('pointerdown', q => { down.set(q.pointerId, +id); held(); }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture', 'pointerleave']) e.addEventListener(n, q => { if (n === 'pointerleave' && e.hasPointerCapture(q.pointerId)) return; if (down.delete(q.pointerId)) held(); }); }
  let soon = 0; const watch = new ResizeObserver(() => { clearTimeout(soon); soon = setTimeout(() => { if (shown) size(); }, 90); });
  const calm = matchMedia('(prefers-reduced-motion: reduce)'); start(); told.set(0, calm.matches ? 1 : 0); size(); if (dead) { canvas.remove(); throw Error('the display could not open'); }
  const api = {
    exports: x, canvas,
    tell(k, v) { v = Math.max(-2147483648, Math.min(2147483647, Math.round(v))) || 0; if (told.get(k) === v) return; told.set(k, v); if (!dead) try { x.tell(k, v); } catch (e) { trouble(e); } },
    word(k, s) { s = s || ''; if (said.get(k) === s) return; said.set(k, s); if (!dead) try { word_(k, s); } catch (e) { trouble(e); } },
    draw(dt) { if (!shown || dead || gone || !prog) return; try { debt = Math.min(debt + dt * 60, 6); while (debt >= 1) { debt--; x.step(); } paint(); } catch (e) { trouble(e); } },
    show(on) { shown = on; canvas.style.display = on && !dead ? 'block' : 'none'; if (on) size(); }, size, place, get dead() { return dead; },
    close() { if (gone) return; gone = true; watch.disconnect(); clearTimeout(soon); const l = g.getExtension('WEBGL_lose_context'); canvas.removeEventListener('webglcontextlost', lost); canvas.remove(); if (l) l.loseContext(); },
  };
  watch.observe(over); return api;
};
// '[G] wheels, *now*' as text, <kbd> and <b>.
const rich = (words, el) => el.replaceChildren(...words.split(/(\[[^\]]+\]|\*[^*]+\*)/).filter(Boolean).map(w => { const k = w[0] === '[' && w.endsWith(']'), b = w[0] === '*' && w.length > 2; if (!k && !b) return document.createTextNode(w); const e = document.createElement(k ? 'kbd' : 'b'); e.textContent = w.slice(1, -1); return e; }));
return { open, letters, rich, carry(d) { carried = { wasm: plain(d.wasm), fonts: d.fonts.map(plain) }; } };
})();
if (typeof window !== 'undefined') window.Hud = Hud;
