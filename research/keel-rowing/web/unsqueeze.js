// Puts back what web/squeeze.py took out of a file on its way here: every byte as it was, a line of JSON and then numbers.
const lineEnd = (u, from) => { let i = from; while (u[i] !== 10) i++; return i + 1; };
async function unsqueeze(file) {
  const u = new Uint8Array(file), a = lineEnd(u, 0), b = lineEnd(u, a), { size, steps } = JSON.parse(new TextDecoder().decode(u.subarray(0, a)));
  const s = new Uint8Array(await new Response(new Blob([u.subarray(b)]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  const long = b - a, whole = new Uint8Array(long + size), o = whole.subarray(long); whole.set(u.subarray(a, b)); let i = 0;
  const columns = (at, n, wide) => { for (let k = 0; k < wide; k++) for (let j = 0, q = at + k; j < n; j++, q += wide) o[q] = s[i++]; };
  const sums = (at, n, wide) => { let was = 0; for (let j = 0, q = at; j < n; j++, q += wide) { let v = 0; for (let k = wide - 1; k >= 0; k--) v = v * 256 + s[i + j + k * n]; was = (was + v) % (wide === 4 ? 4294967296 : 65536); for (let k = 0, r = was; k < wide; k++) { o[q + k] = r & 255; r = Math.floor(r / 256); } } i += n * wide; };
  for (const [kind, at, n, before] of steps) {
    if (kind === 0) columns(at, n, 20); else if (kind === 3) columns(at, n, 4); else if (kind === 1) sums(at, n, 4); else if (kind === 2) sums(at, n, 2);
    else {
      for (let k = 0; k < 3; k++) { let was = 0; for (let j = 0, q = at + k * 2; j < n; j++, q += 8) { was = was + s[i + j] + s[i + j + n] * 256 & 65535; let v = was; if (before >= 0) { const e = before + q - at; v = v + o[e] + o[e + 1] * 256; } o[q] = v & 255; o[q + 1] = v >> 8 & 255; } i += n * 2; }
      for (let k = 6; k < 8; k++) for (let j = 0, q = at + k; j < n; j++, q += 8) o[q] = s[i++] + (before >= 0 ? o[before + q - at] : 0);
    }
  }
  return whole.buffer;
}
if (typeof module !== 'undefined') module.exports = { unsqueeze };
