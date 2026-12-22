// Painter for 2D characters that read as 3D: every part gets a base colour, a fabric texture, a soft
// coloured shadow on the side away from the light, a crisp rim light, and a heavy plum outline that is
// thicker on the shadow side. Pure functions of the inputs (no random state, no clock).

export const INK = '#21161f';

export function seeded(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

// Light presets. lx: side the key light comes from in the picture (-1 left, 1 right).
export const LIGHTS = {
  day: { lx: 1, rim: '#fff6dc', shade: '#8a6cae', key: '#ffe2ae', cool: '#7f86d6', wash: 0.16 },
  cabin: { lx: 1, rim: '#fff0cf', shade: '#7f669f', key: '#ffd79a', cool: '#6f7cc4', wash: 0.18 },
  sunset: { lx: 1, rim: '#ffe0a0', shade: '#7a4f94', key: '#ff9e4a', cool: '#5a56b0', wash: 0.30 },
  night: { lx: -1, rim: '#bcd8ff', shade: '#4a4488', key: '#7fa6ff', cool: '#352f78', wash: 0.42 },
  lav: { lx: -1, rim: '#fff3d8', shade: '#8568a4', key: '#ffdca6', cool: '#6a86cf', wash: 0.18 },
  fire: { lx: 1, rim: '#ffc061', shade: '#6b2f63', key: '#ff7a24', cool: '#4b3a86', wash: 0.38 },
  office: { lx: -1, rim: '#ffffff', shade: '#8574b4', key: '#fff0cf', cool: '#7f93d8', wash: 0.14 },
};

let noiseTile = null;
function noise() {
  if (noiseTile) return noiseTile;
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const n = c.getContext('2d'), d = n.createImageData(256, 256);
  for (let i = 0; i < 256 * 256; i++) {
    const v = seeded(i * 0.731 + 9) * 255;
    d.data[i * 4] = d.data[i * 4 + 1] = d.data[i * 4 + 2] = v; d.data[i * 4 + 3] = 255;
  }
  n.putImageData(d, 0, 0);
  return (noiseTile = c);
}

export function path(fn) { const p = new Path2D(); fn(p); return p; }
export const ell = (x, y, rx, ry, rot = 0) => path((p) => p.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2));
export const rr = (x, y, w, h, r) => path((p) => p.roundRect(x, y, w, h, r));

/** One solid, shaded part. o: { fill, tex, lw, shade 0..1, rim 0..1, gloss, grain, inner(g), outline } */
export function part(S, p, o = {}) {
  const { g, light } = S, lx = S.lx;
  const { fill = '#ccc', tex, lw = 9, shade = 1, rim = 1, gloss = 0, grain = 0.10, inner, outline = true, soft = 20 } = o;
  g.save();
  g.lineJoin = g.lineCap = 'round';
  if (outline) {
    g.strokeStyle = INK; g.lineWidth = lw; g.stroke(p);
    g.save(); g.translate(-lx * lw * 0.28, lw * 0.26); g.stroke(p); g.restore();   // heavier on the shadow side
  }
  g.save(); g.clip(p);
  g.fillStyle = fill; g.fillRect(-200, -200, 1000, 1200);
  if (tex) tex(g, S);
  if (grain > 0) {
    g.globalCompositeOperation = 'overlay'; g.globalAlpha = grain;
    g.save(); g.scale(0.5, 0.5); g.fillStyle = g.createPattern(noise(), 'repeat'); g.fillRect(-400, -400, 2000, 2400); g.restore();
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  }
  if (inner) inner(g, S);
  // soft form shadow: a blurred stroke of the same shape slid toward the light
  g.globalCompositeOperation = 'multiply'; g.strokeStyle = light.shade;
  g.filter = `blur(${soft}px)`; g.globalAlpha = 0.80 * shade; g.lineWidth = soft * 2.1;
  g.save(); g.translate(lx * soft * 0.95, -soft * 0.8); g.stroke(p); g.restore();
  g.filter = `blur(${soft * 0.3}px)`; g.globalAlpha = 0.34 * shade; g.lineWidth = soft * 0.7;
  g.save(); g.translate(lx * 7, -5); g.stroke(p); g.restore();
  // rim light: the same shape slid away from the light, so only its lit edge falls inside
  g.globalCompositeOperation = 'screen'; g.strokeStyle = light.rim;
  if (rim > 0) {
    g.filter = 'blur(6px)'; g.globalAlpha = 0.50 * rim; g.lineWidth = 15;
    g.save(); g.translate(-lx * 12, 9); g.stroke(p); g.restore();
    g.filter = 'blur(0.6px)'; g.globalAlpha = 0.85 * rim; g.lineWidth = 3.4;
    g.save(); g.translate(-lx * 11, 7); g.stroke(p); g.restore();
  }
  if (gloss > 0) { g.filter = 'none'; g.globalAlpha = gloss; gl(g, p, lx); }
  g.restore();
  if (outline) { g.strokeStyle = INK; g.lineWidth = lw * 0.86; g.stroke(p); }
  g.restore();
}
function gl(g, p, lx) { g.filter = 'blur(3px)'; g.lineWidth = 9; g.strokeStyle = '#fff'; g.save(); g.translate(-lx * 22, 18); g.stroke(p); g.restore(); }

/** Soft dark patch (contact shadow) drawn inside the current clip. */
export function contact(g, S, p, alpha = 0.55, blur = 9) {
  g.save(); g.globalCompositeOperation = 'multiply'; g.filter = `blur(${blur}px)`; g.globalAlpha = alpha;
  g.fillStyle = S.light.shade; g.fill(p); g.fillStyle = '#3a2440'; g.globalAlpha = alpha * 0.5; g.fill(p); g.restore();
}

export function line(S, pts, w = 5, col = INK, dash) {
  const { g } = S; g.save(); g.lineCap = g.lineJoin = 'round'; g.strokeStyle = col; g.lineWidth = w; if (dash) g.setLineDash(dash);
  g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke(); g.restore();
}
export function curve(S, a, c, b, w = 5, col = INK, dash) {
  const { g } = S; g.save(); g.lineCap = 'round'; g.strokeStyle = col; g.lineWidth = w; if (dash) g.setLineDash(dash);
  g.beginPath(); g.moveTo(...a); g.quadraticCurveTo(...c, ...b); g.stroke(); g.restore();
}
export function fold(g, a, c, b, w = 9, alpha = 0.32) {
  g.save(); g.lineCap = 'round'; g.globalCompositeOperation = 'multiply'; g.filter = 'blur(2.5px)'; g.globalAlpha = alpha;
  g.strokeStyle = '#4a2f5a'; g.lineWidth = w; g.beginPath(); g.moveTo(...a); g.quadraticCurveTo(...c, ...b); g.stroke();
  g.globalCompositeOperation = 'screen'; g.globalAlpha = alpha * 0.7; g.strokeStyle = '#fff'; g.lineWidth = w * 0.4;
  g.beginPath(); g.moveTo(a[0], a[1] - w * 0.8); g.quadraticCurveTo(c[0], c[1] - w * 0.8, b[0], b[1] - w * 0.8); g.stroke(); g.restore();
}

// ------------------------------------------------------------------ fabrics (drawn inside a clip)
const X0 = 90, X1 = 430, Y0 = 280, Y1 = 660;
export const tex = {
  plaid: (dark, light, step = 34) => (g) => {
    g.save();
    for (let x = X0; x < X1; x += step) { g.fillStyle = dark; g.globalAlpha = 0.42; g.fillRect(x, Y0, step * 0.42, 420); g.fillStyle = light; g.globalAlpha = 0.5; g.fillRect(x + step * 0.7, Y0, 2.2, 420); }
    for (let y = Y0; y < Y1; y += step) { g.fillStyle = dark; g.globalAlpha = 0.42; g.fillRect(X0, y, 400, step * 0.42); g.fillStyle = light; g.globalAlpha = 0.5; g.fillRect(X0, y + step * 0.7, 400, 2.2); }
    g.restore();
  },
  denim: (g) => {
    g.save(); g.lineWidth = 1.1;
    for (let k = -400; k < 700; k += 4) { g.globalAlpha = 0.20; g.strokeStyle = k % 8 ? '#0d2550' : '#d6e6ff'; g.beginPath(); g.moveTo(X0 + k, Y0); g.lineTo(X0 + k + 300, Y0 + 400); g.stroke(); }
    g.restore();
  },
  knit: (step = 11, a = 0.30) => (g) => {
    g.save(); g.lineWidth = 2;
    for (let x = X0; x < X1; x += step) {
      g.globalAlpha = a; g.strokeStyle = '#26122a'; g.beginPath(); g.moveTo(x, Y0); g.lineTo(x, Y1); g.stroke();
      g.globalAlpha = a * 0.8; g.strokeStyle = '#fff'; g.beginPath(); g.moveTo(x + 3, Y0); g.lineTo(x + 3, Y1); g.stroke();
      for (let y = Y0; y < Y1; y += 8) { g.globalAlpha = a * 0.55; g.strokeStyle = '#26122a'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + step / 2, y + 4); g.lineTo(x + step, y); g.stroke(); }
    }
    g.restore();
  },
  pin: (col = '#fff', step = 15) => (g) => { g.save(); g.globalAlpha = 0.28; g.fillStyle = col; for (let x = X0; x < X1; x += step) g.fillRect(x, Y0, 1.8, 420); g.restore(); },
  stripes: (col, h = 26) => (g) => { g.save(); g.fillStyle = col; for (let y = Y0 + 8; y < Y1; y += h * 2) { g.beginPath(); g.moveTo(X0, y); g.quadraticCurveTo(256, y + 16, X1, y); g.lineTo(X1, y + h); g.quadraticCurveTo(256, y + h + 16, X0, y + h); g.fill(); } g.restore(); },
  check: (col, step = 13) => (g) => { g.save(); g.fillStyle = col; g.globalAlpha = 0.30; for (let x = X0; x < X1; x += step) g.fillRect(x, Y0, 2.4, 420); for (let y = Y0; y < Y1; y += step) g.fillRect(X0, y, 400, 2.4); g.restore(); },
  flowers: (cols) => (g) => {
    g.save();
    for (let i = 0; i < 20; i++) {
      const x = 170 + (i % 5) * 42 + (Math.floor(i / 5) % 2) * 20, y = 330 + Math.floor(i / 5) * 58 + seeded(i) * 14, c = cols[i % cols.length], r = 11;
      g.fillStyle = '#1f7a55'; g.beginPath(); g.ellipse(x + 13, y + 11, 13, 5, 0.7, 0, 7); g.fill();
      g.fillStyle = c; for (let k = 0; k < 5; k++) { g.beginPath(); g.ellipse(x + Math.cos(k * 1.257) * r * 0.75, y + Math.sin(k * 1.257) * r * 0.75, r * 0.62, r * 0.62, 0, 0, 7); g.fill(); }
      g.fillStyle = '#ffd24a'; g.beginPath(); g.arc(x, y, 4, 0, 7); g.fill();
    }
    g.restore();
  },
};

export function button(S, x, y, r = 6, col = '#e8b84a') { part(S, ell(x, y, r, r), { fill: col, lw: 4, soft: 5, grain: 0, rim: 0 }); const { g } = S; g.fillStyle = 'rgba(255,255,255,.85)'; g.beginPath(); g.arc(x + S.lx * r * 0.3, y - r * 0.35, r * 0.28, 0, 7); g.fill(); }

/** Final pass: tints the finished figure with the scene's key and ambient light so it sits in the set. */
export function relight(g, W, H, light, lx) {
  // multiply + screen on a copy, then cut back to the figure's own alpha, so the ink stays dark
  const c = (relight.c ||= document.createElement('canvas')); c.width = W; c.height = H; c.getContext('2d').drawImage(g.canvas, 0, 0);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'multiply';
  const a = lx > 0 ? W * 0.78 : W * 0.22, b = W - a, gr = g.createLinearGradient(a, H * 0.1, b, H * 0.85);
  gr.addColorStop(0, light.key); gr.addColorStop(0.45, 'rgba(255,255,255,0)'); gr.addColorStop(1, light.cool);
  g.globalAlpha = Math.min(1, light.wash * 1.5); g.fillStyle = gr; g.fillRect(0, 0, W, H);
  g.globalAlpha = 1; g.globalCompositeOperation = 'destination-in'; g.drawImage(c, 0, 0); g.restore();
}
