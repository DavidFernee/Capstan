// Keel racing, the page: small helpers for WebGL 2 and for turning things. A matrix is sixteen numbers, column after column.
'use strict';
const V = {
  less: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  plus: (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  one(a) { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  mix: (a, b, t) => a.map((x, i) => x + (b[i] - x) * t),
  far: (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])
};
const M = {
  mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    return o;
  },
  axes: (x, y, z, o) => new Float32Array([x[0], x[1], x[2], 0, y[0], y[1], y[2], 0, z[0], z[1], z[2], 0, o[0], o[1], o[2], 1]),
  put: (m, p) => [0, 1, 2].map(i => m[i] * p[0] + m[4 + i] * p[1] + m[8 + i] * p[2] + m[12 + i]),
  look(eye, to, up = [0, 1, 0]) {
    const z = V.one(V.less(eye, to)), x = V.one(V.cross(up, z)), y = V.cross(z, x);
    return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -V.dot(x, eye), -V.dot(y, eye), -V.dot(z, eye), 1]);
  },
  lens(high, wide, near, far) {
    const f = 1 / Math.tan(high / 2);
    return new Float32Array([f / wide, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) / (near - far), -1, 0, 0, 2 * far * near / (near - far), 0]);
  },
  flat: (r, near, far) => new Float32Array([1 / r, 0, 0, 0, 0, 1 / r, 0, 0, 0, 0, -2 / (far - near), 0, 0, 0, -(far + near) / (far - near), 1]),
  // The inverse of a view times a lens, for the sky: from a place on the glass to a way out into the world.
  rays(view, high, wide) {
    const t = Math.tan(high / 2), x = [view[0], view[4], view[8]], y = [view[1], view[5], view[9]], z = [view[2], view[6], view[10]];
    return [x.map(v => v * t * wide), y.map(v => v * t), z.map(v => -v)];
  }
};
const NAMES = ['pos', 'nor', 'col', 'move', 'uv', 'pos1', 'nor1', 'pos2', 'nor2', 'pos3', 'nor3', 'inst', 'inst1'];
const SLOT = Object.fromEntries(NAMES.map((n, i) => [n, i]));
function program(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [kind, text] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const h = gl.createShader(kind);
    gl.shaderSource(h, '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DShadow;\n' + text);
    gl.compileShader(h);
    if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(h));
    gl.attachShader(p, h);
  }
  NAMES.forEach((n, i) => gl.bindAttribLocation(p, i, n));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
  const u = {};
  for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i--;) { const n = gl.getActiveUniform(p, i).name; u[n.replace('[0]', '')] = gl.getUniformLocation(p, n); }
  return { p, u };
}
function buffer(gl, data, kind = gl.ARRAY_BUFFER, use = gl.STATIC_DRAW) {
  const b = gl.createBuffer();
  gl.bindBuffer(kind, b);
  gl.bufferData(kind, data, use);
  return b;
}
// name, how many, of what, whether it is a part of one, how far from one corner to the next, where it begins
function feed(gl, list, stride, once) {
  for (const [name, n, type, part, at] of list) {
    gl.enableVertexAttribArray(SLOT[name]);
    gl.vertexAttribPointer(SLOT[name], n, type, part, stride, at);
    if (once) gl.vertexAttribDivisor(SLOT[name], 1);
  }
}
function shadowMap(gl, size) {
  const f = gl.createFramebuffer(), t = gl.createTexture();
  gl.bindFramebuffer(gl.FRAMEBUFFER, f);
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, size, size);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
  for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
  for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0);
  gl.drawBuffers([gl.NONE]);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return { f, t, size };
}
// A file as web/plait.py laid it out, put back as it was: numbers one after another, each as how much more it is than the one before.
function unplait(regions, b) {
  for (const [from, rows, wide, widths, moments] of regions) {
    const all = rows * moments, d = b.slice(from, from + all * wide), step = rows * wide; let q = 0, at = from;
    for (const w of widths) {
      const most = w === 4 ? 0xFFFFFFFF : w === 2 ? 0xFFFF : 0xFF; let last = 0;
      for (let i = 0, o = at; i < all; i++, o += wide) {
        let z = d[q + i]; if (w > 1) z |= d[q + all + i] << 8; if (w > 2) z |= d[q + 2 * all + i] << 16 | d[q + 3 * all + i] << 24;
        last = last + ((z >>> 1) ^ -(z & 1)) & most;
        let v = last; if (i >= rows) { const p = o - step; v += b[p] | (w > 1 ? b[p + 1] << 8 : 0) | (w > 2 ? b[p + 2] << 16 | b[p + 3] << 24 : 0); }
        b[o] = v; if (w > 1) b[o + 1] = v >> 8; if (w > 2) { b[o + 2] = v >> 16; b[o + 3] = v >> 24; }
      }
      q += all * w; at += w;
    }
  }
}
