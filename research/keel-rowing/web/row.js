// Keel rowing, the page: drawing it all, and what you can do.
'use strict';
{
const $ = i => document.getElementById(i), canvas = $('river'), gl = canvas.getContext('webgl2', { antialias: true, powerPreference: 'high-performance' }), words = $('wait');
const fail = e => { words.hidden = false; words.textContent = 'This page could not start: ' + (e.message || e); throw e; };
if (!gl) fail(Error('this browser has no WebGL 2.'));
const SUN = V.one([-.52, .56, -.64]);
async function get(name, kind, done) { const r = await fetch(name); if (!r.ok) throw Error(name + ' did not load'); if (kind === 'json') return r.json(); const all = [], q = r.body.getReader(); for (; ;) { const { done: end, value } = await q.read(); if (end) break; all.push(value); done(value.length); } const o = new Uint8Array(all.reduce((s, a) => s + a.length, 0)); let i = 0; for (const a of all) { o.set(a, i); i += a.length; } return o.buffer; }
const split = b => { const u = new Uint8Array(b); let i = 0; while (u[i] !== 10) i++; return [JSON.parse(new TextDecoder().decode(u.subarray(0, i))), b, i + 1]; };
async function start() {
  let got = 0; const more = n => { got += n; words.textContent = `Bringing the boats down: ${(got / 1e6).toFixed(1)} MB`; };
  const [w, c, strokes] = await Promise.all([get('world.bin', '', more), get('crews.bin', '', more), get('strokes.json', 'json')]); words.textContent = 'Rowing out'; await new Promise(r => setTimeout(r, 30));
  const [world, wb, w0] = split(w), [people, cb, c0] = split(c);
  // ---- what is drawn
  const P = { solid: program(gl, STATIC_VS, STATIC_FS), solidDark: program(gl, STATIC_VS, DEPTH_FS), crew: program(gl, CREW_VS, CREW_FS), crewDark: program(gl, CREW_VS, DEPTH_FS), water: program(gl, WATER_VS, WATER_FS), sky: program(gl, SKY_VS, SKY_FS), tree: program(gl, TREE_VS, TREE_FS), treeDark: program(gl, TREE_VS, TREE_DEPTH) };
  const mesh = {}; for (const [k, [v, nv, f, nf]] of Object.entries(world.meshes)) { const a = gl.createVertexArray(); gl.bindVertexArray(a); buffer(gl, new Uint8Array(wb, w0 + v, nv * 20)); [[0, 3, gl.FLOAT, false, 0], [1, 4, gl.BYTE, true, 12], [2, 4, gl.UNSIGNED_BYTE, true, 16]].forEach(([i, n, t, q, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, t, q, 20, o); }); buffer(gl, new Uint8Array(wb, w0 + f, nf * 4), gl.ELEMENT_ARRAY_BUFFER); mesh[k] = { a, n: nf }; }
  gl.bindVertexArray(null);
  const folk = people.map(p => ({ ...p, a: gl.createVertexArray(), b: buffer(gl, new Uint8Array(cb, c0)), byKind: [0, 1, 2].map(k => { const o = [[], []]; for (const [kind, i, wet, x, y, z, at] of p.poses) if (kind === k) o[wet][i] = { at, hip: [x / 32000, y / 32000, z / 32000] }; return o; }) }));
  for (const p of folk) p.b = folk[0].b; for (const p of folk) { gl.bindVertexArray(p.a); buffer(gl, new Uint8Array(cb, c0 + p.t, p.f * 4), gl.ELEMENT_ARRAY_BUFFER); gl.bindBuffer(gl.ARRAY_BUFFER, p.b); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 0, p.c); for (const i of [0, 1, 3, 4, 5, 6, 7, 8]) gl.enableVertexAttribArray(i); }
  const plane = gl.createVertexArray(); gl.bindVertexArray(plane); buffer(gl, new Float32Array([-660, 0, -340, -660, 0, 400, 520, 0, 400, -660, 0, -340, 520, 0, 400, 520, 0, -340])); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  const full = gl.createVertexArray(); gl.bindVertexArray(full); buffer(gl, new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0])); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  // Trees: a trunk, a few limbs and cards of leaves gathered in clumps. 12 m tall; each is stood at its own height.
  const grow = cards => { const v = []; let s = 7; const R = () => (s = s * 16807 % 2147483647) / 2147483647; const put = (p, n, leaf, uv) => v.push(...p, ...n, leaf, ...uv); const bar = (a, b, ra, rb) => { for (let i = 0; i < 7; i++) { const t = [i, i + 1].map(k => k / 7 * 6.2832), c = t.map(x => [Math.cos(x), 0, Math.sin(x)]); const q = [[a, c[0], ra], [a, c[1], ra], [b, c[1], rb], [a, c[0], ra], [b, c[1], rb], [b, c[0], rb]]; for (const [o, d, r] of q) put(V.plus(o, d, r), d, 0, [0, 0]); } };
    bar([0, -.3, 0], [0, 4.2, 0], .3, .2); const clumps = []; for (let i = 0; i < 13; i++) { const t = i * 2.4, r = i ? 1.4 + 2.1 * R() : 0, y = i ? 4.6 + 5.4 * R() : 9.6; clumps.push([Math.cos(t) * r, y, Math.sin(t) * r, 1.5 + .9 * R()]); if (i < 7) bar([0, 3.2 + R(), 0], [Math.cos(t) * r * .8, y - .3, Math.sin(t) * r * .8], .13, .04); }
    const size = Math.sqrt(420 / cards) * .62; for (let i = 0; i < cards; i++) { const c = clumps[i % 13], d = V.one([R() - .5, R() - .42, R() - .5]), r = c[3] * (.55 + .5 * R()), p = V.plus(c, d, r).slice(0, 3), n = V.one(V.plus(d, [p[0] * .12, .35, p[2] * .12])), a = V.one([R() - .5, R() - .5, R() - .5]), x = V.one(V.cross(a, d)), y = V.cross(x, V.one([R() - .5, 1, R() - .5])); const q = [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]; for (const [e, f] of q) put(V.plus(V.plus(p, x, e * size), y, f * size), n, 1, [e * .5 + .5, f * .5 + .5]); } return new Float32Array(v); };
  const stand = (cards, list) => { const v = grow(cards), a = gl.createVertexArray(); gl.bindVertexArray(a); buffer(gl, v); [[0, 3, 0], [1, 4, 12], [10, 2, 28]].forEach(([i, n, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 36, o); }); buffer(gl, new Float32Array(list.flat())); gl.enableVertexAttribArray(9); gl.vertexAttribPointer(9, 4, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(9, 1); return { a, n: v.length / 9, m: list.length }; };
  const trees = world.trees.map(([x, z, y]) => [x, y, z, 9 + 8 * (Math.abs(Math.sin(x * 12.9 + z * 78.2) * 43758.5) % 1)]), close = trees.filter(t => t[0] > -290 && t[0] < 20 && t[2] > -45 && t[2] < 70), away = trees.filter(t => !close.includes(t)); const groves = [stand(520, close), stand(110, away)];
  // ---- the crews
  const crews = CREWS.map(d => new Crew(d, strokes, world.boats.map(b => [...b]))), rings = []; let chosen = 0, slow = 1, going = true, clock = 0, view = 'beside'; const cam = { turn: .7, up: .16, far: 1 };
  const own = (k, t) => { const u = Math.max(0, 1 - Math.abs(t) / 7300); return k ? 0 : u * u * (3 - 2 * u); };
  const frame = c => M.axes([-c.dz, 0, c.dx], [0, 1, 0], [-c.dx, 0, -c.dz], [c.x, 0, c.z]);
  // Everything in a boat, as things to draw: her hull, oars, slides, plates and people.
  function aboard(c) {
    const [, n, out, pin, inb, reach, high, , ...pins] = c.info, f = frame(c), l = [{ m: mesh['hull' + c.boat], at: f }], sweep = c.boat > 0, blades = [];
    const poseOf = a => c.pose.one && sweep && a !== c.dir ? { turn: 600, wet: 1, roll: 0 } : c.pose;
    for (let i = 0; i < n; i++) {
      const z = pins[i] / 1000, side = i % 2 ? -1 : 1, q = poseOf(side);                                          // a sweep crew's sides take turns down the boat, the stroke's oar on their left
      for (const a of sweep ? [side] : [1, -1]) {
        const over = own(sweep, q.turn), t = (q.turn - (sweep ? 0 : a * over * 420)) / TURN * 2 * Math.PI, deep = -110 + (110 + high * .6) * q.wet + (sweep ? 0 : a * over * 36), up = (pin + (sweep ? 0 : 8 * a) + deep) / reach, cu = Math.sqrt(1 - up * up), X = [a * Math.cos(t) * cu, -up, Math.sin(t) * cu], Z = V.one([-Math.sin(t) * a, 0, Math.cos(t)]), Y = [a * Math.cos(t) * up, cu, Math.sin(t) * up], r = q.roll * 1.5, y = V.one(V.plus(Y.map(v => v * Math.cos(r)), Z, -Math.sin(r))), zz = V.one(V.plus(Z.map(v => v * Math.cos(r)), Y, Math.sin(r))), o = [a * out / 1000, (pin + (sweep ? 0 : 8 * a)) / 1000, z];
        l.push({ m: mesh['oar' + c.boat], at: M.mul(f, M.axes(X, y, zz, o)) }); blades.push(M.put(f, V.plus(o, X, reach / 1000)));
      }
      const who = folk[c.who[i]]; if (!who) continue; const kind = sweep ? 1 : 0, seat = who.seats[kind], u = Math.max(0, Math.min(9.999, (q.turn - seat[0]) / (seat[1] - seat[0]) * 10)), k = Math.floor(u), g = u - k, p = who.byKind[kind], w = q.wet, near = [p[0][k], p[0][k + 1], p[1][k], p[1][k + 1]], part = [(1 - g) * (1 - w), g * (1 - w), (1 - g) * w, g * w], hip = near.reduce((s, x, j) => s + x.hip[2] * part[j], 0);
      l.push({ m: mesh.slide, at: M.mul(f, M.at(0, .065, z + hip)) }, { m: mesh.plate, at: M.mul(f, M.at(0, .057, z + seat[2] / 32000)) }, { who, near, part, mirror: sweep ? side : 1, at: M.mul(f, M.at(0, 0, z)) });
    }
    if (c.cox && folk[4]) { const p = folk[4].byKind[2][0][0], h = p.hip; l.push({ who: folk[4], near: [p, p, p, p], part: [1, 0, 0, 0], mirror: 1, at: M.mul(f, M.axes([-1, 0, 0], [0, 1, 0], [0, 0, -1], [h[0], .16 - h[1], pins[0] / 1000 + 1.5 + .36 + h[2]])) }); }
    c.blades = blades; return l;
  }
  const things = (l, dark, at, solid, crew) => { let now = null; const use = p => { if (now !== p) { gl.useProgram(p.p); now = p; at(p.u); } }; for (const t of l) if (t.m) { use(solid); gl.uniformMatrix4fv(solid.u.model, false, t.at); gl.bindVertexArray(t.m.a); gl.drawElements(gl.TRIANGLES, t.m.n, gl.UNSIGNED_INT, 0); }
    for (const t of l) if (t.who) { use(crew); gl.uniformMatrix4fv(crew.u.model, false, t.at); gl.uniform4fv(crew.u.part, t.part); gl.uniform1f(crew.u.mirror, t.mirror); gl.bindVertexArray(t.who.a); gl.bindBuffer(gl.ARRAY_BUFFER, t.who.b); [[0, 1], [3, 4], [5, 6], [7, 8]].forEach(([p, n], i) => { gl.vertexAttribPointer(p, 3, gl.SHORT, false, 8, t.near[i].at); gl.vertexAttribPointer(n, 2, gl.BYTE, true, 8, t.near[i].at + 6); }); gl.drawElements(gl.TRIANGLES, t.who.f, gl.UNSIGNED_INT, 0); } };
  const still = [{ m: mesh.ground, at: M.at(0, 0, 0) }, { m: mesh.site, at: M.at(0, 0, 0) }, { m: mesh.far, at: M.at(0, 0, 0) }];
  const wood = (dark, at) => { const p = dark ? P.treeDark : P.tree; gl.useProgram(p.p); at(p.u); gl.uniform1f(p.u.time, clock); for (const g of groves) { gl.bindVertexArray(g.a); gl.drawArraysInstanced(gl.TRIANGLES, 0, g.n, g.m); } };
  // ---- shadows: one wide and still, one close about whoever is watched
  const wide = canvas_(gl, 4096, 4096, true), near = canvas_(gl, 2048, 2048, true), sunOver = (o, r) => M.mul(M.flat(r, 1, 900), M.look(V.plus(o, SUN, 450), o)), wideAt = sunOver([-130, 0, -20], 250); let nearAt = wideAt;
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2); gl.bindFramebuffer(gl.FRAMEBUFFER, wide.f); gl.viewport(0, 0, 4096, 4096); gl.clear(gl.DEPTH_BUFFER_BIT); const wideSet = u => gl.uniformMatrix4fv(u.view, false, wideAt); things(still.slice(1), true, wideSet, P.solidDark, P.crewDark); wood(true, wideSet); gl.disable(gl.POLYGON_OFFSET_FILL);
  let mirror = null, W = 0, H = 0; const fit = () => { const k = Math.min(devicePixelRatio || 1, 2), w = Math.round(canvas.clientWidth * k), h = Math.round(canvas.clientHeight * k); if (w === W && h === H) return; W = canvas.width = w; H = canvas.height = h; if (mirror) { gl.deleteFramebuffer(mirror.f); gl.deleteTexture(mirror.t); } mirror = canvas_(gl, Math.max(2, W >> 1), Math.max(2, H >> 1), false); };
  // ---- where we watch from
  const eyes = { from: [0, 2, 0], to: [0, 1, 0], first: true };
  function look(c, dt) {
    const L = c.long, o = [c.x, .75, c.z], d = [c.dx, 0, c.dz], s = [-c.dz, 0, c.dx]; let a, b, high = .72, stiff = 1; const around = (r, t, u) => V.plus(V.plus(V.plus(o, d, Math.cos(t) * Math.cos(u) * r), s, Math.sin(t) * Math.cos(u) * r), [0, 1, 0], Math.sin(u) * r);
    if (view === 'beside') { const r = (L * .55 + 3) * cam.far; a = around(r, cam.turn + 1.0, cam.up); b = o; }
    else if (view === 'cox') { const back = c.cox ? c.info[8] / 1000 + 1.9 : 2.4; a = V.plus(o, d, -back); a[1] = c.cox ? 1.0 : 1.35; b = V.plus(a, d, 6); b = V.plus(b, s, Math.sin(cam.turn - .7) * 6); b[1] = a[1] - 1.1 + (cam.up - .16) * 5; high = 1.05; stiff = 8; }
    else if (view === 'bank') { a = [Math.max(-236, Math.min(-74, c.x * .55 - 60)), 4.4, -9.5]; b = [c.x, .6, c.z]; const r = V.less(b, a), l = Math.hypot(...r); high = Math.min(.85, Math.max(.2, (L * .5 + 6) / l * cam.far)); }
    else if (view === 'bridge') { a = [-353, 9.7, -48 + 8 * Math.sin(cam.turn)]; b = V.mix([-250, 0, -56], [c.x, 0, c.z], .6); high = .62 * cam.far; }
    else { a = around(L * 2.1 * cam.far, cam.turn + 1.0, 1.05); b = o; }
    if (a[1] < .35) a[1] = .35; const t = eyes.first ? 1 : 1 - Math.exp(-dt * (view === 'cox' ? 60 : 9)); eyes.from = V.mix(eyes.from, a, t); eyes.to = V.mix(eyes.to, b, t); eyes.first = false; if (stiff) eyes.high = high; const m = M.look(eyes.from, eyes.to), p = M.lens(high * (W < H ? 1.35 : 1), W / H, .08, 1600); return { m, p };
  }
  const invert = m => { const o = new Float64Array(16), a = Array.from(m), b = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; for (let c = 0; c < 4; c++) { let p = c; for (let r = c; r < 4; r++) if (Math.abs(a[c * 4 + r]) > Math.abs(a[c * 4 + p])) p = r; for (let k = 0; k < 4; k++) { [a[k * 4 + c], a[k * 4 + p]] = [a[k * 4 + p], a[k * 4 + c]];[b[k * 4 + c], b[k * 4 + p]] = [b[k * 4 + p], b[k * 4 + c]]; } const q = a[c * 4 + c]; for (let k = 0; k < 4; k++) { a[k * 4 + c] /= q; b[k * 4 + c] /= q; } for (let r = 0; r < 4; r++) if (r !== c) { const e = a[c * 4 + r]; for (let k = 0; k < 4; k++) { a[k * 4 + r] -= e * a[k * 4 + c]; b[k * 4 + r] -= e * b[k * 4 + c]; } } } o.set(b); return new Float32Array(o); };
  function paint() {
    fit(); const c = crews[chosen], { m, p } = look(c, 1 / 60 * slow || 1 / 60), eye = eyes.from, full_ = M.mul(p, m), all = crews.map(aboard), list = all.flat();
    // close shadows
    nearAt = sunOver([c.x, 0, c.z], c.long * .5 + 5); gl.enable(gl.POLYGON_OFFSET_FILL); gl.bindFramebuffer(gl.FRAMEBUFFER, near.f); gl.viewport(0, 0, 2048, 2048); gl.clear(gl.DEPTH_BUFFER_BIT); things(all[chosen], true, u => gl.uniformMatrix4fv(u.view, false, nearAt), P.solidDark, P.crewDark); gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, wide.t); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, near.t); gl.activeTexture(gl.TEXTURE2);
    const set = (view_, from, clip) => u => { gl.uniformMatrix4fv(u.view, false, view_); gl.uniform3fv(u.eye, from); gl.uniform3fv(u.sun, SUN); gl.uniform1i(u.wideShade, 0); gl.uniform1i(u.nearShade, 1); gl.uniformMatrix4fv(u.wideAt, false, wideAt); gl.uniformMatrix4fv(u.nearAt, false, nearAt); if (u.clip) gl.uniform1f(u.clip, clip); };
    const scene = (view_, from, clip) => { gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const at = set(view_, from, clip); things(still.concat(list), false, at, P.solid, P.crew); wood(false, at); gl.useProgram(P.sky.p); at(P.sky.u); gl.uniformMatrix4fv(P.sky.u.back, false, invert(view_)); gl.depthFunc(gl.LEQUAL); gl.bindVertexArray(full); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthFunc(gl.LESS); };
    // the river's looking glass: the same scene from as far under the water
    const under = new Float32Array([1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); gl.bindTexture(gl.TEXTURE_2D, null); gl.bindFramebuffer(gl.FRAMEBUFFER, mirror.f); gl.viewport(0, 0, mirror.w, mirror.h); scene(M.mul(full_, under), [eye[0], -eye[1], eye[2]], 1);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); scene(full_, eye, 0);
    gl.useProgram(P.water.p); const u = P.water.u; set(full_, eye, 0)(u); gl.bindTexture(gl.TEXTURE_2D, mirror.t); gl.uniform1i(u.mirror, 2); gl.uniform1f(u.time, clock); const hull = [], way = []; for (let i = 0; i < 8; i++) { const k = crews[i]; hull.push(...(k ? [k.x, k.z, k.long / 2, k.boat ? .27 : .14] : [0, 0, 0, 0])); way.push(...(k ? [k.dx, k.dz, k.v, 1] : [0, 0, 0, 0])); } gl.uniform4fv(u.hull, hull); gl.uniform4fv(u.way, way);
    const l = rings.map(r => [...r, Math.hypot(r[0] - eye[0], r[1] - eye[2])]).sort((a, b) => a[4] - b[4]).slice(0, 48), e = new Float32Array(192); l.forEach((r, i) => e.set([r[0], r[1], clock - r[2], r[3]], i * 4)); gl.uniform4fv(u.ring, e); gl.uniform1i(u.rings, l.length); gl.bindVertexArray(plane); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.bindVertexArray(null);
  }
  function step(dt) { clock += dt; for (const c of crews) { for (let t = dt; t > 1e-6; t -= .02) { c.live(Math.min(t, .02)); if (c.left) { aboard(c); for (const b of c.blades) rings.push([b[0], b[2], clock, c.pose.one ? .5 : 1]); c.left = false; } } } while (rings.length && clock - rings[0][2] > 9) rings.shift(); }
  // ---- what you can press
  const pick = $('crew'), looks = $('view'), rate = $('rate'); pick.innerHTML = crews.map((c, i) => `<option value="${i}">${c.name}</option>`).join('');
  const say = () => { const c = crews[chosen], k = c.now; $('says').textContent = c.state === 'row' ? `${k.rate.toFixed(0)} strokes a minute, ${(k.speed / 1000).toFixed(1)} m/s, ${k.watts} W from each rower` : c.state === 'hold' ? 'Holding water to stop' : 'Turning about'; $('want').textContent = c.want.toFixed(0); };
  pick.onchange = () => { chosen = +pick.value; rate.value = crews[chosen].want; eyes.first = true; say(); }; looks.onchange = () => { view = looks.value; eyes.first = true; cam.far = 1; }; rate.oninput = () => { crews[chosen].want = +rate.value; say(); }; $('slow').onclick = () => { slow = slow === 1 ? .2 : 1; $('slow').setAttribute('aria-pressed', slow !== 1); }; $('stop').onclick = () => { going = !going; $('stop').textContent = going ? 'Pause' : 'Go on'; };
  const down = new Map(); canvas.onpointerdown = e => { down.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId); }; canvas.onpointerup = canvas.onpointercancel = e => down.delete(e.pointerId); const zoom = k => cam.far = Math.max(.12, Math.min(3, cam.far * k));
  canvas.onpointermove = e => { const a = down.get(e.pointerId); if (!a) return; if (down.size === 2) { const [p, q] = [...down.values()], was = Math.hypot(p[0] - q[0], p[1] - q[1]); a[0] = e.clientX; a[1] = e.clientY; const [r, s] = [...down.values()]; zoom(was / Math.max(Math.hypot(r[0] - s[0], r[1] - s[1]), 1)); return; } cam.turn += (e.clientX - a[0]) * .006; cam.up = Math.max(.01, Math.min(1.4, cam.up + (e.clientY - a[1]) * .004)); a[0] = e.clientX; a[1] = e.clientY; }; canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(e.deltaY * .001)); }, { passive: false });
  addEventListener('keydown', e => { if (/select|input/i.test(e.target.tagName)) return; if (e.key === ' ') { e.preventDefault(); $('stop').click(); } });
  words.hidden = true; let last = 0, told = 0; const beat = t => { const dt = Math.min(.05, (t - last) / 1000 || 0) * slow; last = t; if (going) step(dt); paint(); if (t - told > 250) { told = t; say(); } requestAnimationFrame(beat); };
  window.rowing = { crews, cam, eyes, step, paint, set(o) { if ('chosen' in o) { chosen = o.chosen; pick.value = chosen; } if ('view' in o) view = o.view; eyes.first = true; } };
  if (!/still/.test(location.hash)) requestAnimationFrame(beat); else { fit(); window.rowing.ready = true; }
}
start().catch(fail);
}
