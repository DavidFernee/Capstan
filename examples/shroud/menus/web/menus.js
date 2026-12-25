// Shows a menu written in Capstan and carries hands to it. What everything is made of, where it lies and what a press means come from
// Capstan; here are only the light, the clock and the hands.
//
//   const menu = await Menu.open({ canvas, wasm, line, things, on: (id, value) => ... });   menu.tell(what, value);   menu.close();
//
// sounds: build/menu-sounds.wasm, to be heard as well; sound: a player from sound.js the page already has, or one is opened and closed here.
// line: an element for the words under the picture. things: an empty element, filled with real buttons for screen readers and Tab.
const Menu = (() => {
'use strict';
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
float r2(vec2 a){ a=fract(a*vec2(.1031,.1030)); a+=dot(a,a.yx+33.33); return fract((a.x+a.y)*a.x); }
float n2(vec2 a){ vec2 i=floor(a),u=fract(a); u=u*u*(3.-2.*u); return mix(mix(r2(i),r2(i+vec2(1,0)),u.x),mix(r2(i+vec2(0,1)),r2(i+vec2(1,1)),u.x),u.y); }
`;
// ---- first: lay every surface down, keeping what it is made of ----
const LAY_V = HEAD + `uniform vec2 page,mid,half_,turn; uniform vec2 scale; out vec2 uv; flat out mat2 back;
void main(){ vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1); uv=c; vec2 q=(c*2.-1.)*half_*scale; q=vec2(q.x*turn.x-q.y*turn.y,q.x*turn.y+q.y*turn.x)+mid; back=mat2(turn.x,turn.y,-turn.y,turn.x); gl_Position=vec4(q.x/page.x*2.-1.,1.-q.y/page.y*2.,0.,1.); }`;
const LAY_F = HEAD + `uniform sampler2D a_,b_,c_; uniform vec4 how; uniform vec2 run,scale; in vec2 uv; flat in mat2 back;
layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; layout(location=2) out vec4 o2; layout(location=3) out vec4 o3;
// how: height it lies at, solid, lit
void main(){ vec4 a=texture(a_,uv),b=texture(b_,uv),c=texture(c_,uv); float k=a.a*how.y; if(k<.004) discard; vec2 n=(b.rg*255.-128.)/127.; n/=max(abs(scale),vec2(.2))*(step(0.,scale)*2.-1.); n=back*n; float l=length(n); if(l>.985) n*=.985/l;
 vec3 rgb=a.rgb/max(a.a,.004); rgb=pow(a.rgb,vec3(2.2)); o0=vec4(rgb,k); o1=vec4(n,mix(run.x,run.y,b.b)+how.x,k); o2=vec4(b.a,c.a,0.,k); o3=vec4(pow(c.rgb,vec3(2.2))*how.z,k); }`;
// ---- then light it ----
const FULL = HEAD + `out vec2 uv; void main(){ vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1); uv=c*2.; gl_Position=vec4(c*4.-1.,0.,1.); }`;
const LIGHT = HEAD + `uniform sampler2D g0,g1,g2,g3; uniform vec2 page; uniform float clock,rain; uniform vec3 sky; uniform int lamps,flames; uniform vec4 lp[6],lc[6]; uniform vec3 fl[4]; uniform int marches; in vec2 uv; out vec4 o;
float high(vec2 p){ return textureLod(g1,vec2(p.x,page.y-p.y)/page,0.).z; }
float shadow(vec3 p,vec3 l,float j){ float far=length(l.xy),reach=min(far,260.),s=1.; float slope=l.z/max(far,1.); vec2 d=l.xy/max(far,1.); float n=float(marches); for(int i=1;i<=marches;i++){ float t=(float(i)-j)/n; t=t*t*reach+.7; float over=high(p.xy+d*t)-(p.z+slope*t+.25); s=min(s,1.-clamp(over/(t*.045+.45),0.,1.)); } return s; }
// A drop lands in each square of a grid at its own time and leaves a ring.
vec2 drops(vec2 p,float t){ vec2 o=vec2(0.); for(int k=0;k<2;k++){ vec2 q=p/(54.-15.*float(k))+float(k)*7.3,i=floor(q); float r=r2(i+float(k)*31.),when=t*1.15+r*9.,age=fract(when); vec2 at=vec2(r2(i+floor(when)),r2(i+floor(when)+17.))*.6+.2; vec2 d=fract(q)-at; float l=length(d),ring=(l-age*.36); o+=d/max(l,.02)*exp(-ring*ring*900.)*(1.-age)*(1.-age)*sin(ring*60.); } return o; }
vec3 flame(vec2 p,vec3 f,float t){ float k=f.z,tall=(30.+22.*min(k,1.2))*smoothstep(0.,.5,k),wide=8.2*smoothstep(0.,.4,k); if(tall<1.) return vec3(0.); vec2 q=p-f.xy; q.y=-q.y+4.; float u=q.y/tall; q.x+=(n2(vec2(u*2.2-t*4.2,t*1.3))-.5)*13.*max(u,0.)*max(u,0.)+sin(t*7.+u*3.)*.9*u; float w=wide*pow(clamp(u*2.6+.35,0.,1.),.55)*pow(clamp(1.-u,0.,1.),.82); float d=abs(q.x)/max(w,.01); float body=smoothstep(1.,.35,d)*step(-.12,u)*step(u,1.); float core=smoothstep(.85,.1,d)*smoothstep(-.1,.25,u)*smoothstep(1.,.45,u);
 vec3 c=mix(vec3(1.4,.34,.03),vec3(3.6,1.9,.55),core)*body*2.6; c+=vec3(.05,.16,.8)*smoothstep(1.,.2,d)*smoothstep(.22,-.06,u)*step(-.12,u)*1.5; float g=length((p-f.xy-vec2(0.,-tall*.45))*vec2(1.,.72)); return c*min(k,1.3)+vec3(1.,.42,.1)*k*(exp(-g*g/1500.)*.36+exp(-g/90.)*.055); }
void main(){ vec2 p=vec2(uv.x,1.-uv.y)*page; vec4 a=texture(g0,uv),b=texture(g1,uv),m=texture(g2,uv),e=texture(g3,uv); vec2 n2_=b.xy; float rough=m.x,metal=m.y;
 // Grain finer than the picture, and water where it is wet.
 float grit=r2(floor(p*1.7))-.5; n2_+=vec2(grit,r2(floor(p*1.7)+9.)-.5)*.16*rough*rough;
 float wet=smoothstep(.46,.28,rough)*(1.-metal); if(wet>0.) n2_+=wet*.10*(vec2(n2(vec2(p.x*.16,p.y*.035-clock*1.1)),n2(vec2(p.x*.16+40.,p.y*.05-clock*1.3)))-.5);
 if(rain>0.) n2_+=drops(p,clock)*.42*rain*smoothstep(.75,.35,rough);
 vec3 n=normalize(vec3(n2_,sqrt(max(.03,1.-dot(n2_,n2_))))); vec3 at=vec3(p,b.z),v=normalize(vec3(page*.5,1500.)-at);
 vec3 f0=mix(vec3(.04),a.rgb,metal),dull=a.rgb*(1.-metal); float al=max(rough*rough,.012),a2=al*al; float nv=max(dot(n,v),.05); float hole=clamp(1.+(b.z-textureLod(g1,uv,4.5).z)*.09,.35,1.12);
 vec3 r=reflect(-v,n); float up=.5-.5*r.y; vec3 c=sky*(dull*(.75-.35*n.y)*1.+f0*mix(1.5*smoothstep(.1,.9,up)+.25,.8,rough)*2.)*hole;
 float j=r2(gl_FragCoord.xy+fract(clock)*61.);
 for(int i=0;i<lamps;i++){ vec3 l=lp[i].xyz-at; float d2=dot(l,l),reach=lp[i].w; vec3 u=l/sqrt(d2); float nl=dot(n,u); if(nl<=0.) continue; float fall=1./(1.+d2*5./(reach*reach)); fall*=fall; if(lc[i].w>0.){ float q=length(l.xy)/lc[i].w; fall*=smoothstep(1.,.25,q)*.85+.15*smoothstep(1.9,.6,q); } if(fall<.002) continue;
  vec3 h=normalize(u+v); float nh=max(dot(n,h),0.),hv=max(dot(h,v),0.); float D=a2/(3.1416*pow(nh*nh*(a2-1.)+1.,2.)); float g=al*.5+.0001; float V=.25/((nl*(1.-g)+g)*(nv*(1.-g)+g)); vec3 F=f0+(1.-f0)*pow(1.-hv,5.); float s=i<3?shadow(at,l,j):1.;
  c+=lc[i].rgb*fall*nl*s*(dull*(1.-F)+min(F*D*V,vec3(14.)))*mix(1.,hole,.6); }
 c+=e.rgb; for(int i=0;i<flames;i++) c+=flame(p,fl[i],clock+float(i)*3.7); o=vec4(c,1.); }`;
const LAST = HEAD + `uniform sampler2D pic; uniform vec2 page; uniform float black,white,clock; in vec2 uv; out vec4 o;
vec3 soft(float l){ vec2 s=exp2(l)/vec2(textureSize(pic,0)); vec3 c=vec3(0.); for(int i=0;i<4;i++) c+=textureLod(pic,uv+(vec2(i&1,i>>1)-.5)*s*1.1,l).rgb; return c*.25; }
void main(){ vec3 c=texture(pic,uv).rgb; vec3 b=soft(2.)*.25+soft(3.)*.25+soft(4.)*.25+soft(5.)*.25; c=mix(c,b,.13); vec2 q=uv-.5; c*=1.-dot(q,q)*.75; c+=white*white*vec3(3.2,3.7,4.2); c*=1.-black;
 c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(.4545)); o=vec4(c+(r2(gl_FragCoord.xy+fract(clock)*97.)-.5)*.022,1.); }`;

const open = async o => {
  const canvas = o.canvas, gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' });
  if (!gl || !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))) throw new Error('This menu needs WebGL 2.');
  gl.getExtension('OES_texture_float_linear');
  const make = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); gl.attachShader(p, x); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i--;) { const n = gl.getActiveUniform(p, i).name; u[n.replace('[0]', '')] = gl.getUniformLocation(p, n); } return { p, u }; };
  const lay = make(LAY_V, LAY_F), light = make(FULL, LIGHT), last = make(FULL, LAST);
  gl.bindVertexArray(gl.createVertexArray());
  const { instance } = await WebAssembly.instantiate(o.wasm, new Proxy({}, { get: () => new Proxy({}, { get: () => () => 0 }) })), w = instance.exports;
  if (w._initialize) w._initialize();
  const text = (i, what) => { const at = w.words(i, what); return new TextDecoder().decode(new Uint8Array(w.memory.buffer, at, w.words_())); };
  const ints = at => { const n = new Int32Array(w.memory.buffer, at, 1)[0]; return new Int32Array(w.memory.buffer, at + 4, n); };
  const touchy = matchMedia('(pointer:coarse)').matches, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let page = [0, 0], shape = '', maps = [], bufs = null, told = new Map([[1, calm ? 1 : 0], ...(o.tell || [])]), gone = false, now = 0, spent = 0, before = 0, held = false, still = false;

  // What the menu gives to be heard. The page may bring its own player, which is then left open.
  const ear = o.sounds && typeof Sound !== 'undefined' ? o.sound || Sound.open() : null, craft = ear && await Sound.maker(o.sounds), hums = [];
  // One sound at a time with a breath between, since the longest take a third of a second to work out and the picture must not wait for all of them.
  const wanted = [], asked = new Set(), next = () => { if (gone || !wanted.length) return; const k = wanted.shift(), m = craft(k); if (k === 32) { hall = m; ear.room(m.rate, m.samples, 0); } else ear.add('menu' + k, m.rate, m.round, m.samples); setTimeout(next, 30); };
  const ready = () => { if (!ear) return; const idle = !wanted.length; for (const k of ints(w.noises()).slice()) if (!asked.has(k) && !ear.has('menu' + k)) { asked.add(k); wanted.push(k); } if (idle) setTimeout(next, 30); }; let hall = null, vol = -1, echo = -1;
  const hear = () => { if (!ear) return; const l = ints(w.heard()); let i = 0; const v = l[i++], e = l[i++]; if (v !== vol) ear.loudness(vol = v); if (hall && Math.abs(e - echo) > 5) ear.room(0, null, (echo = e) / 256);
    for (let n = l[i++], k = 0; k < n; k++) { const which = l[i++], loud = l[i++], fast = l[i++], h = hums[k] ||= { l: null, loud: 0, fast: 0 }; if (!which || !loud && !h.l || !ear.has('menu' + which)) continue; h.l ||= ear.loop('menu' + which); if (Math.abs(loud - h.loud) > 2 || loud !== h.loud && !loud || Math.abs(fast - h.fast) > 1) h.l.set({ loud: (h.loud = loud) / 256, rate: (h.fast = fast) / 256, over: .1 }); }
    for (let n = l[i++]; n--;) { const which = l[i++], loud = l[i++], side = l[i++], wait = l[i++]; ear.play('menu' + which, { loud: loud / 256, pan: side / 256, delay: wait / 1000 }); } };

  // The menu is laid out for the shape of the window, 900 high or 700 wide, and made again when that changes much.
  const build = () => {
    const W = canvas.clientWidth || innerWidth, H = canvas.clientHeight || innerHeight, wide = W >= H;
    const pw = wide ? Math.round(Math.min(2100, Math.max(1200, 900 * W / H))) : 700, ph = wide ? 900 : Math.round(Math.min(1560, Math.max(1240, 700 * H / W)));
    const name = pw + 'x' + ph; if (name === shape) return; const first = !shape; shape = name; page = [pw, ph];
    const want = touchy ? 1 : Math.min(1.35, Math.max(1, W * Math.min(devicePixelRatio, 2) / pw)), dens = o.dens || Math.round(256 * Math.min(want, Math.sqrt(3.2e6 / (pw * ph))));
    w.open(pw, ph, dens, 20260 + (o.seed || 0)); for (const [k, v] of told) w.tell(k, v);
    for (const m of maps) for (const t of m.t) gl.deleteTexture(t);
    maps = []; const n = w.surfaces();
    for (let k = 0; k < n; k++) { const l = ints(w.surface(k)), tw = l[0], th = l[1], size = tw * th, t = []; for (let i = 0; i < 3; i++) { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, tw, th, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(l.buffer, l.byteOffset + 20 + i * size * 4, size * 4)); gl.generateMipmap(gl.TEXTURE_2D); for (const [q, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, q, v); t.push(x); }
      maps.push({ t, tw, th, dens: l[4], lo: l[2] / 256, hi: l[3] / 256 }); }
    name_things();
  };
  // Real buttons, out of sight, so that Tab, a screen reader and voice control all work.
  const name_things = () => { const box = o.things; if (!box) return; box.replaceChildren(); for (let i = 0, n = w.number(0, 0); i < n; i++) { const id = w.number(i, 2), b = document.createElement('button'); b.type = 'button'; b.dataset.i = i; b.setAttribute('aria-description', text(i, 1)); b.addEventListener('focus', () => { if (b.matches(':focus-visible')) w.input(8, id, 0); }); b.addEventListener('click', e => { if (e.detail === 0) { w.input(8, id, 0); w.input(5, 0, 0); } }); box.append(b); } read_things(); };
  const read_things = () => { if (!o.things) return; for (const b of o.things.children) { const i = +b.dataset.i, kind = w.number(i, 3), v = w.number(i, 4); let s = text(i, 0); if (kind === 3) s += `: ${v - w.number(i, 5)} of ${w.number(i, 6) - w.number(i, 5)}`; if (kind === 2) b.setAttribute('aria-pressed', String(v !== w.number(i, 5))); if (b.textContent !== s) b.textContent = s; b.disabled = !!w.number(i, 7); } };
  const target = () => {
    const most = o.sharp || (touchy ? 1.5 : 2), W = Math.max(2, Math.round(canvas.clientWidth * Math.min(devicePixelRatio, most) * slow)), H = Math.max(2, Math.round(canvas.clientHeight * Math.min(devicePixelRatio, most) * slow));
    if (bufs && bufs.W === W && bufs.H === H) return bufs; if (bufs) { for (const t of bufs.t) gl.deleteTexture(t); gl.deleteFramebuffer(bufs.g); gl.deleteFramebuffer(bufs.l); }
    canvas.width = W; canvas.height = H; const t = [gl.RGBA8, gl.RGBA16F, gl.RGBA8, gl.RGBA8, gl.RGBA16F].map((f, i) => { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, i === 1 || i === 4 ? 7 : 1, f, W, H); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, i === 1 || i === 4 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return x; });
    const g = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, g); for (let i = 0; i < 4; i++) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t[i], 0); gl.drawBuffers([0, 1, 2, 3].map(i => gl.COLOR_ATTACHMENT0 + i));
    const l = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, l); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t[4], 0);
    return bufs = { W, H, t, g, l };
  };
  // A slow graphics card gets a smaller picture rather than a jerky one.
  let slow = 1, late = 0;
  const draw = () => {
    const B = target(), f = ints(w.frame()).slice(); let i = 0; const next = () => f[i++], sky = [next(), next(), next()], black = next(), white = next(), rain = next(), shake = next() / 256;
    const lp = new Float32Array(24), lc = new Float32Array(24); let lamps = next(); for (let k = 0; k < lamps; k++) { const v = [0, 1, 2, 3, 4, 5, 6, 7].map(next); if (k < 6) { lp.set([v[0] / 256, v[1] / 256, v[2] / 256, v[3]], k * 4); lc.set([v[4] / 256, v[5] / 256, v[6] / 256, v[7]], k * 4); } } lamps = Math.min(lamps, 6);
    gl.bindFramebuffer(gl.FRAMEBUFFER, B.g); gl.viewport(0, 0, B.W, B.H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(lay.p); const u = lay.u; gl.uniform2f(u.page, page[0], page[1]); gl.uniform1i(u.a_, 0); gl.uniform1i(u.b_, 1); gl.uniform1i(u.c_, 2);
    for (let n = next(); n--;) { const [k, x, y, turn, sx, sy, z, solid, lit] = [0, 1, 2, 3, 4, 5, 6, 7, 8].map(next), m = maps[k]; if (!m || !solid || !sx || !sy) continue; for (let q = 0; q < 3; q++) { gl.activeTexture(gl.TEXTURE0 + q); gl.bindTexture(gl.TEXTURE_2D, m.t[q]); }
      const a = turn / 65536 * Math.PI * 2; gl.uniform2f(u.mid, x / 256 + shake * Math.sin(now * 91), y / 256 + shake * Math.sin(now * 113)); gl.uniform2f(u.half_, m.tw * 128 / m.dens, m.th * 128 / m.dens); gl.uniform2f(u.scale, sx / 256, sy / 256); gl.uniform2f(u.turn, Math.cos(a), Math.sin(a)); gl.uniform4f(u.how, z / 256, solid / 256, lit / 256, 0); gl.uniform2f(u.run, m.lo, m.hi); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    const nf = Math.min(4, next()), fl = new Float32Array(12); for (let k = 0; k < nf; k++) fl.set([next() / 256, next() / 256, next() / 256], k * 3);
    gl.disable(gl.BLEND); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, B.t[1]); gl.generateMipmap(gl.TEXTURE_2D);
    gl.bindFramebuffer(gl.FRAMEBUFFER, B.l); gl.useProgram(light.p); const q = light.u; for (let k = 0; k < 4; k++) { gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, B.t[k]); gl.uniform1i(q['g' + k], k); }
    gl.uniform2f(q.page, page[0], page[1]); gl.uniform1f(q.clock, now % 600); gl.uniform1f(q.rain, calm ? 0 : rain / 256); gl.uniform3f(q.sky, sky[0] / 256, sky[1] / 256, sky[2] / 256); gl.uniform1i(q.lamps, lamps); gl.uniform4fv(q.lp, lp); gl.uniform4fv(q.lc, lc); gl.uniform1i(q.flames, nf); gl.uniform3fv(q.fl, fl); gl.uniform1i(q.marches, touchy ? 12 : 22); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.useProgram(last.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, B.t[4]); gl.generateMipmap(gl.TEXTURE_2D); gl.uniform1i(last.u.pic, 0); gl.uniform1f(last.u.black, black / 256); gl.uniform1f(last.u.white, white / 256); gl.uniform1f(last.u.clock, now % 600); gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  const acts = () => { for (let n; (n = w.took());) { const id = n & 0xFFFF, v = n >> 16; read_things(); if (o.on) o.on(id, v); } };
  const step = n => { for (let k = 0; k < n; k++) { pads(); w.step(); acts(); if (gone) return; } hear(); now += n / 60; if (o.line) { const s = text(0, 9); if (o.line.textContent !== s) o.line.textContent = s; } };

  // ---- hands ----
  const at = e => { const b = canvas.getBoundingClientRect(); return [Math.round((e.clientX - b.left) * page[0] / b.width), Math.round((e.clientY - b.top) * page[1] / b.height)]; };
  const on = (t, n, g, c) => { const f = e => { if (!still || n === 'resize') g(e); }; t.addEventListener(n, f, c); hears.push([t, n, f, c]); }, hears = [];
  on(canvas, 'pointermove', e => { if (e.pointerType === 'mouse' || held) w.input(1, ...at(e)); });
  on(canvas, 'pointerdown', e => { if (e.button) return; held = true; canvas.setPointerCapture(e.pointerId); w.input(2, ...at(e)); });
  on(canvas, 'pointerup', e => { if (!held) return; held = false; w.input(3, ...at(e)); if (e.pointerType !== 'mouse') w.input(9, 0, 0); });
  on(canvas, 'pointercancel', () => { held = false; w.input(4, 0, 0); });
  const WAYS = { ArrowLeft: 1, KeyA: 1, ArrowRight: 2, KeyD: 2, ArrowUp: 3, KeyW: 3, ArrowDown: 4, KeyS: 4 };
  on(window, 'keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; const own = e.target instanceof HTMLElement && e.target.closest('button,a,input,select,textarea'); if (own && !(o.things && o.things.contains(own))) return; const way = WAYS[e.code]; if (way) { w.input(6, way, 0); e.preventDefault(); } else if (e.code === 'Enter' || e.code === 'Space') { if (!e.repeat) w.input(5, 0, 0); e.preventDefault(); } else if (e.code === 'Escape' && o.back) o.back(); });
  let was = [], since = 0;
  const pads = () => { const p = navigator.getGamepads && [...navigator.getGamepads()].find(g => g && g.connected && g.mapping === 'standard'); if (!p) return; const b = i => !!(p.buttons[i] && p.buttons[i].pressed), x = p.axes[0] || 0, y = p.axes[1] || 0, now_ = [x < -.55 || b(14), x > .55 || b(15), y < -.55 || b(12), y > .55 || b(13), b(0), b(1)]; since++; now_.forEach((d, i) => { if (d && (!was[i] || i < 4 && since > 22)) { since = i < 4 && was[i] ? 14 : 0; if (i < 4) w.input(6, i + 1, 0); else if (i === 4) w.input(5, 0, 0); else if (o.back) o.back(); } }); was = now_; };
  on(window, 'resize', () => { clearTimeout(open.t); open.t = setTimeout(() => { if (!gone) build(); }, 250); });

  const loop = t => { if (gone) return; const d = Math.min(100, t - before); before = t; if (still) { requestAnimationFrame(loop); return; } spent += d; const n = Math.floor(spent / (1000 / 60)); spent -= n * 1000 / 60; try { if (n) step(n); if (gone) return; if (n) draw(); } catch (e) { api.close(); if (o.failed) o.failed(e); else throw e; return; } late = late * .95 + d * .05; if (late > 30 && slow > .6) { slow *= .85; late = 16; } requestAnimationFrame(loop); };
  const api = { step, draw, pause: v => { still = v; if (ear && !o.sound) ear.pause(v); held = false; was = [1, 1, 1, 1, 1, 1]; w.input(4, 0, 0); }, wasm: w, tell: (k, v) => { told.set(k, v); w.tell(k, v); read_things(); }, input: (a, b, c) => w.input(a, b, c), get page() { return page; }, sound: ear, close: () => { gone = true; for (const h of hums) if (h.l) h.l.stop(.5); if (ear) { if (o.sound) ear.room(0, null, 0); else ear.close(.6); } for (const h of hears) h[0].removeEventListener(h[1], h[2], h[3]); if (o.things) o.things.replaceChildren(); const x = gl.getExtension('WEBGL_lose_context'); if (x && o.last) x.loseContext(); for (const m of maps) for (const t of m.t) gl.deleteTexture(t); if (bufs) for (const t of bufs.t) gl.deleteTexture(t); } };
  build(); ready(); if (!o.still) requestAnimationFrame(t => { before = t; loop(t); });
  return api;
};
return { open };
})();
