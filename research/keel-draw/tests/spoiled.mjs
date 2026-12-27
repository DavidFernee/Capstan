// Spoils a picture list thousands of ways and gives each to web/screen.js, with a stand-in for the card that watches what it is asked.
//   node spoiled.mjs list.txt [how many]
// Whatever the list, only one of two things may happen: it is drawn, or it is refused in screen.js's own words. And the card is never given a word that is
// not on the list below, never asked for corners or rows past the end of what it was given, and never asked for anything back.
import fs from 'fs'; import path from 'path'; import vm from 'vm';
const [file, times = '4000'] = process.argv.slice(2), here = path.dirname(new URL(import.meta.url).pathname), told = Int32Array.from(fs.readFileSync(file, 'utf8').trim().split(/\s+/), Number);
const WORDS = new Set(`version es precision highp float int sampler2D sampler2DArray sampler3D sampler2DShadow vec2 vec3 vec4 uvec3 ivec2 ivec3 none equal return dot inversesqrt clamp floor v x y z w l a b t inverse_ unit_ smooth_ dice_
  lessThan mix sqrt max min exp2 log2 fract sin cos pow atan asin dFdx dFdy cross abs texture textureLod textureGrad texelFetch textureSize for if else discard gl_Position gl_FragCoord gl_VertexID gl_InstanceID uniform layout location in out flat void main o_ F K`.split(/\s+/));
const known = w => WORDS.has(w) || /^([xyzw]{1,4}|[a-z]\d+|v_\d+|\d+u?|e|u)$/.test(w);
const ASKS = /^(read|getBufferSubData|copy|get(?!Extension$|ProgramParameter$|ProgramInfoLog$|ShaderInfoLog$|AttachedShaders$|UniformLocation$|InternalformatParameter$|Parameter$))/;
function card() {
  let vao = null, index = null, rows = null, place = 0; const fault = why => { throw new Error('THE CARD WAS ASKED FOR ' + why); };
  const does = {
    shaderSource(_, text) { for (const w of text.match(/[A-Za-z_][A-Za-z_0-9]*|\d+u?/g)) if (!known(w)) fault('the word ' + w); if (/[^\w\s#(){}\[\].,;:=+\-*/<>?&^!|]/.test(text)) fault('a sign that no shader has'); if (text.length > 4e6) fault('a shader that long'); },
    createVertexArray: () => ({}), createBuffer: () => ({}), bindVertexArray(v) { vao = v; }, bindBuffer(kind, b) { if (kind === 'ELEMENT_ARRAY_BUFFER') { index = b; if (vao) vao.index = b; } else rows = b; },
    bufferData(kind, data) { (kind === 'ELEMENT_ARRAY_BUFFER' ? index : rows).data = data; },
    vertexAttribPointer(at, _n, _t, _s, stride, from) { if (vao) (vao.at = vao.at || {})[at] = { b: rows, stride, from }; },
    vertexAttribDivisor(at, n) { if (vao) (vao.each = vao.each || {})[at] = n; },
    drawElementsInstanced(_mode, n, _kind, from, copies) {
      const x = index.data, first = from / x.BYTES_PER_ELEMENT; if (first + n > x.length) fault('triangles past the end'); let top = -1; for (let i = first; i < first + n; i++) if (x[i] > top) top = x[i];
      for (const [at, p] of Object.entries(vao.at || {})) { const each = (vao.each || {})[at] || 0, last = each ? copies - 1 : top; if (last >= 0 && p.from + last * p.stride >= p.b.data.byteLength) fault('corners or rows past the end'); }
    },
    getExtension: n => /anisotropic/.test(n) ? null : {}, getProgramParameter: () => true, getAttachedShaders: () => [], getUniformLocation: () => ({}), getInternalformatParameter: () => [4], getParameter: () => 8, getProgramInfoLog: () => '', getShaderInfoLog: () => '', isContextLost: () => false,
    uniform4fv(_at, l, from, n) { if (from + n > l.length) fault('constants past the end'); }, texSubImage2D() { place++; },
  };
  return new Proxy(does, { get: (o, k) => typeof k !== 'string' ? undefined : ASKS.test(k) ? () => fault('something back: ' + k) : o[k] || (/^[A-Z]/.test(k) ? k : /^create/.test(k) ? () => ({}) : () => undefined) });
}
const Screen = vm.runInThisContext(fs.readFileSync(here + '/../web/screen.js', 'utf8') + ';Screen'), canvas = () => { const gl = card(); return { width: 480, height: 270, getContext: () => gl }; };
const run = l => { try { Screen.open(canvas()).do_(l); return ''; } catch (e) { return e.message.startsWith('A picture list was not as it should be: ') ? 'refused' : (e.stack || e.message); } };
const plain = run(told); if (plain) { console.error('FAIL: the list as it was: ' + plain); process.exit(1); }
let seed = 12345; const chance = n => { seed = (Math.imul(seed, 1103515245) + 12345) >>> 0; return Math.floor(seed / 4294967296 * n); };
const ODD = [-1, 0, 1, 2, 63, 64, 65, 255, 256, 4095, 4096, 65535, 65536, 1 << 20, 2147483647, -2147483648, 1 << 28];
let drawn = 0, refused = 0; for (let i = 0; i < +times; i++) {
  let l = told.slice(); const how = chance(4);
  if (how === 3) { const a = chance(l.length), n = 1 + chance(40); l = Int32Array.from([...l.subarray(0, a), ...l.subarray(a + n)]); } else if (how === 2) l = l.slice(0, chance(l.length));
  else for (let n = 1 + chance(3); n--;) { const a = chance(4) ? chance(l.length) : l.length - 1 - chance(Math.min(l.length, 600)); l[a] = how ? ODD[chance(ODD.length)] : l[a] + chance(9) - 4; }
  const said = run(l); if (said === '') drawn++; else if (said === 'refused') refused++; else { console.error(`FAIL: spoiled list ${i}: ${said.slice(0, 700)}`); process.exit(1); }
}
console.log(`PASS: ${times} spoiled lists: ${refused} refused, ${drawn} still drawn, and the card was asked for nothing that it should not be`);
