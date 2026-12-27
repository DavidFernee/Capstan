// Shows a background that Stage.backdrop made as a desktop would, for a page: a still, lights, whoever is there, and rain or snow. On Schooner itself examples/shroud/schooner/pilot/living.cap
// does this, and refuses a list that is not exactly as it should be; here the list comes straight from Capstan, so it is only read.
const Desktop = (() => {
'use strict';
const any = (i, k) => { let n = Math.imul(i * 374761393 + k * 668265263 | 0, 1274126177); return ((n ^ n >>> 15) >>> 0) / 2 ** 32; };
function open(canvas, { text, pictures: [still, moves] }) {
  const g = canvas.getContext('2d'), l = text.split('\n').map(r => r.split(' ')), line = w => l.find(r => r[0] === w)?.slice(1).map(Number), [, across, down, tenths, x, up, tall] = line('figure'), rain = line('rain'), snow = line('snow');
  const fw = moves.width / across, ft = moves.height / down, fine = still.height / 600, lights = l.filter(r => r[0] === 'light').map(r => r.slice(1).map(Number));
  return { draw(ms) {
    const W = canvas.width, H = canvas.height, k = H / 600, wide = W / k;                    // k: dots to a point of its view, 600 high
    g.globalCompositeOperation = 'source-over'; g.drawImage(still, still.width / 2 - wide / 2 * fine, 0, wide * fine, still.height, 0, 0, W, H);
    g.globalCompositeOperation = 'lighter'; for (const [lx, ly, r, a, b, c, bright, , beat] of lights) {
      const at = beat ? ms / 1000 % beat / beat : 0, near = Math.min(Math.abs(at - .293), Math.abs(at - .41)) * 1024, much = bright / 1000 * (beat ? .24 + .76 * Math.max(0, 40 - near) / 40 : 1), px = W / 2 + lx * k, py = H - ly * k, s = g.createRadialGradient(px, py, 0, px, py, r * k);
      for (let i = 0; i <= 8; i++) s.addColorStop(i / 8, `rgba(${a},${b},${c},${much * (1 - i / 8) ** 3})`); g.fillStyle = s; g.fillRect(px - r * k, py - r * k, 2 * r * k, 2 * r * k); }
    g.globalCompositeOperation = 'source-over'; const i = Math.floor(ms / 100 / tenths) % (across * down), high = tall * k, w = high * fw / ft;
    g.drawImage(moves, i % across * fw, Math.floor(i / across) * ft, fw, ft, W / 2 + x * k - w / 2, H - up * k - high, w, high);
    if (rain) { g.strokeStyle = '#cfdcec55'; g.lineWidth = Math.max(1, k); g.beginPath(); for (let i = 0; i < rain[0]; i++) { const long = 14 + any(i, 3) * 16, y = (any(i, 1) * 640 + ms * (.75 + any(i, 3) * .5)) % 640 - 30, px = (any(i, 2) * (wide + 160) - 80 - y * rain[1] / 100) * k; g.moveTo(px, y * k); g.lineTo(px - long * rain[1] / 100 * k, (y + long) * k); } g.stroke(); }
    if (snow) { g.fillStyle = '#ffffffd0'; for (let i = 0; i < snow[0]; i++) { const y = (any(i, 1) * 620 + ms * (.03 + any(i, 3) * .05)) % 620 - 10, px = (any(i, 2) * wide + Math.sin(ms / 1400 + i) * 14) * k; g.beginPath(); g.arc(px, y * k, (1 + any(i, 3) * 2) * k, 0, 7); g.fill(); } }
  } };
}
return { open };
})();
