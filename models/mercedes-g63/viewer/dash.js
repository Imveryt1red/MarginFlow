// The instrument cluster in front of the driver, drawn live. The layout repeats ../src/textures.py.
export function dash() {
  const make = () => { const c = document.createElement('canvas'); c.width = 1024; c.height = 384; return c; }, back = make(), out = make(), F = (s, b) => `${b ? 600 : 400} ${s}px "Sofia Sans",sans-serif`;
  const text = (d, t, x, y, s, c, al = 'center', b = true) => { d.font = F(s, b); d.fillStyle = c; d.textAlign = al; d.textBaseline = 'middle'; d.fillText(t, x, y); }, A = (v, top) => (140 + 260 * v / top) * Math.PI / 180;
  function dial(d, cx, cy, r, top, step, unit, red = 1e9) {
    d.strokeStyle = '#96a0af'; d.lineWidth = 5; d.beginPath(); d.arc(cx, cy, r, 0, 7); d.stroke(); d.strokeStyle = '#3c424e'; d.lineWidth = 2; d.beginPath(); d.arc(cx, cy, r - 12, 0, 7); d.stroke(); const sub = step > 5 ? 5 : 4;
    for (let i = 0; i <= top / step * sub; i++) { const k = i * step / sub, a = A(k, top), big = i % sub === 0, c = k >= red ? '#eb3c32' : '#ebeef5', x = Math.cos(a), y = Math.sin(a), r0 = r - (big ? 34 : 22); d.strokeStyle = c; d.lineWidth = big ? 4 : 2; d.beginPath(); d.moveTo(cx + r0 * x, cy + r0 * y); d.lineTo(cx + (r - 10) * x, cy + (r - 10) * y); d.stroke(); if (big) text(d, k, cx + (r - 58) * x, cy + (r - 58) * y, 27, c); }
    d.strokeStyle = '#78808e'; d.lineWidth = 3; d.beginPath(); d.arc(cx, cy, 62, 0, 7); d.stroke(); text(d, unit, cx, cy + r * .62, 22, '#aab2c0', 'center', false);
  }
  function base() { const d = back.getContext('2d'); d.fillStyle = '#050609'; d.fillRect(0, 0, 1024, 384); dial(d, 205, 196, 172, 330, 30, 'km/h'); dial(d, 819, 196, 172, 8, 1, 'x1000 rpm', 6.8); d.fillStyle = '#0c0f16'; d.strokeStyle = '#303848'; d.lineWidth = 2; d.beginPath(); d.roundRect(398, 60, 228, 270, 18); d.fill(); d.stroke(); text(d, 'AMG', 512, 100, 42, '#ebeef5'); }
  base(); document.fonts?.ready.then(base);
  const needle = (d, cx, cy, r, a) => { d.strokeStyle = '#f03228'; d.lineWidth = 7; d.beginPath(); d.moveTo(cx + 60 * Math.cos(a), cy + 60 * Math.sin(a)); d.lineTo(cx + (r - 30) * Math.cos(a), cy + (r - 30) * Math.sin(a)); d.stroke(); };
  const arrow = (d, x, s) => { d.fillStyle = '#38d463'; d.beginPath(); d.moveTo(x + s * 26, 34); d.lineTo(x, 12); d.lineTo(x, 25); d.lineTo(x - s * 22, 25); d.lineTo(x - s * 22, 43); d.lineTo(x, 43); d.lineTo(x, 56); d.fill(); };
  return {
    canvas: out,
    draw({ kmh = 0, rpm = 0, gear = 'P', left = false, right = false, boost = 0, on = false }) {
      const d = out.getContext('2d'); d.globalAlpha = 1; d.drawImage(back, 0, 0); if (!on) { d.fillStyle = 'rgba(5,6,9,.55)'; d.fillRect(0, 0, 1024, 384); }
      needle(d, 205, 196, 172, A(Math.min(330, kmh), 330)); needle(d, 819, 196, 172, A(Math.min(8, rpm / 1000), 8)); text(d, Math.round(kmh), 205, 196, 52, '#fff'); text(d, gear, 819, 196, 56, '#fff');
      [['Oil', '92 °C'], ['Trans.', '78 °C'], ['Boost', boost.toFixed(1) + ' bar'], ['Range', '540 km']].forEach(([k, v], i) => { text(d, k, 418, 156 + i * 42, 22, '#969eac', 'left', false); text(d, v, 606, 156 + i * 42, 22, '#fff', 'right'); });
      text(d, '+18 °C', 512, 356, 22, '#c8ced8', 'center', false); if (left) arrow(d, 440, -1); if (right) arrow(d, 584, 1);
    },
  };
}
