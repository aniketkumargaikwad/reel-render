// 2D characters painted to read as 3D, on a 1024x1536 transparent canvas (feet at the bottom edge).
// draw(g, kind, pose, t): pose fields are listed in DEFAULT; t (seconds) drives breathing, blinks, smoke.
// Volume, fabric and light come from paint.js; wardrobes from cast.js.
import { INK, LIGHTS, seeded, part, path, ell, rr, line, contact, relight } from './paint.js';
import { CAST } from './cast.js';

export const CW = 512, CH = 768;
export const LOOK = CAST;
const BX = 1.10, BY = 0.84;   // short, egg-shaped bodies: about one head tall

const EXPR = { // brow raise, brow angle (+ = angry), lid 0..1, mouth, wide eyes
  neutral: [0, 0, 0.3, 'line', 0], smug: [5, -0.10, 0.5, 'smirk', 0], shock: [24, -0.28, 0, 'O', 1],
  sideeye: [0, 0.02, 0.55, 'flat', 0], deflated: [6, -0.38, 0.45, 'frown', 0], determined: [-7, 0.30, 0.35, 'flat', 0],
  angry: [-10, 0.46, 0.35, 'grit', 0], happy: [12, -0.1, 0, 'smile', 1], calm: [5, 0, 0.35, 'smallsmile', 0],
  amused: [9, -0.06, 0.4, 'smirk', 0], sheepish: [13, -0.32, 0.15, 'wavy', 0], confused: [10, -0.2, 0, 'wavy', 1],
  proud: [10, -0.1, 0.45, 'grin', 0], panic: [27, -0.42, 0, 'wavyO', 1], innocent: [18, -0.15, 0, 'whistle', 1],
  relaxed: [4, -0.05, 0.62, 'smallsmile', 0], serious: [-3, 0.16, 0.42, 'line', 0], sleep: [2, 0, 1, 'smallsmile', 0],
  yelling: [-12, 0.5, 0.1, 'yell', 0],
};

export const DEFAULT = {
  expr: 'neutral', pupil: [0, 0], facing: 1, armL: [0.25, 0.1], armR: [0.25, 0.1], legL: [0.12, 0], legR: [0.12, 0],
  tilt: 0, squash: 1, sweat: 0, anger: 0, question: 0, heart: 0, notes: 0, cough: 0, blink: 0,
  handL: null, handR: null, crossed: false, smoke: 0, flame: 0, seated: false, wave: 0, turn: null, light: 'cabin',
};

export function draw(g, kind, pose, t = 0) {
  const p = { ...DEFAULT, ...pose }, C = CAST[kind] || CAST.p1, W = g.canvas.width, H = g.canvas.height, k = W / CW;
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.scale(k, k); g.lineCap = g.lineJoin = 'round';
  if (kind === 'flames' || kind === 'smokefx' || kind === 'spray') { drawFx(g, kind, p, t); g.restore(); return; }
  const light = LIGHTS[p.light] || LIGHTS.cabin, seed = [...kind].reduce((a, c) => a + c.charCodeAt(0), 0);
  if (p.facing < 0) { g.translate(CW, 0); g.scale(-1, 1); }
  const cx = CW / 2, hipY = 296 + (C.low - 296) * BY, calm = p.expr === 'panic' || p.expr === 'yelling' ? 2.6 : 1;
  const breath = Math.sin(t * 2.2 * calm + seed);
  g.translate(cx, CH - 14); g.scale(1, p.squash); g.translate(-cx, -(CH - 14));
  g.translate(cx, hipY); g.rotate(p.tilt); g.translate(-cx, -hipY);
  const turn = p.turn ?? Math.max(-1, Math.min(1, p.pupil[0] / 14));
  const S = { g, p, C, kind, t, light, lx: light.lx * p.facing, turn, hx: cx + turn * 3, hy: 194 - breath * 1.6, R: 108, fx: turn * 15, fy: p.pupil[1] * 0.35 + (kind === 'hank' || kind === 'p3' ? 13 : 0) };
  // natural blink every few seconds
  const cyc = (t + (seed % 7) * 0.41) % (2.6 + (seed % 5) * 0.4);
  S.blink = Math.max(p.blink, cyc < 0.14 ? Math.sin(Math.PI * cyc / 0.14) : 0);

  legs(S, cx, hipY);
  C.back?.(S);
  g.save(); g.translate(cx, 296); g.scale(BX * (1 + breath * 0.007), BY * (1 + breath * 0.005)); g.translate(-cx, -296); C.body(S); g.restore();
  arms(S, cx);
  head(S);
  C.front?.(S);
  relight(g, W, H, light, light.lx);
  marks(S);
  g.restore();
}

// ------------------------------------------------------------------ limbs: bendy tubes with a sheen on the lit side
function tube(S, pts, w) {
  const { g } = S, [a, b, c] = pts;
  const q = path((p) => { p.moveTo(...a); const k = 0.62; p.bezierCurveTo(a[0] + (b[0] - a[0]) * k * 1.15, a[1] + (b[1] - a[1]) * k * 1.15, c[0] + (b[0] - c[0]) * k * 1.15, c[1] + (b[1] - c[1]) * k * 1.15, c[0], c[1]); });
  g.save(); g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = w; g.stroke(q);
  g.strokeStyle = S.light.rim; g.globalAlpha = 0.20; g.lineWidth = w * 0.15; g.translate(S.lx * w * 0.24, -w * 0.12); g.stroke(q); g.restore();
}
function mitt(S, x, y, r = 14, a = 0, side = 1) {
  const { g } = S; g.save(); g.fillStyle = INK; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
  void a; void side;
  g.fillStyle = S.light.rim; g.globalAlpha = 0.35; g.beginPath(); g.ellipse(x + S.lx * r * 0.42, y - r * 0.45, r * 0.24, r * 0.14, S.lx * 0.7, 0, 7); g.fill(); g.restore();
}
function legs(S, cx, hipY) {
  const { p } = S;
  if (p.seated) {
    for (const s of [-1, 1]) { const x = cx + s * 30, kx = cx + s * 46, fx = cx + s * 44, fy = hipY + 168; tube(S, [[x, hipY - 16], [kx + s * 6, hipY + 50], [fx, fy]], 14); line(S, [[fx, fy], [fx + s * 26, fy + 7]], 14); }
    return;
  }
  for (const [s, [a, b]] of [[-1, p.legL], [1, p.legR]]) {
    const x = cx + s * 29, y = hipY - 14, L = (CH - 24 - y) / 2, kx = x + s * Math.sin(a) * L, ky = y + Math.cos(a) * L;
    const fx = kx + s * Math.sin(a + b) * L, fy = ky + Math.cos(a + b) * L;
    tube(S, [[x, y], [kx + s * 5, ky], [fx, fy]], 14); line(S, [[fx, fy], [fx + s * 27, fy + 6]], 14);
  }
}
function armPts(S, x, y, [a, b], s) { const L1 = 96, L2 = 90, ex = x + s * Math.sin(a) * L1, ey = y + Math.cos(a) * L1, a2 = a + b; return [[x, y], [ex, ey], [ex + s * Math.sin(a2) * L2, ey + Math.cos(a2) * L2], a2]; }
function arms(S, cx) {
  const { p, C } = S, sx = C.w * 0.80, sy = 342;
  if (p.crossed) {
    tube(S, [[cx - sx, sy], [cx - sx - 16, 436], [cx + 38, 404]], 15); tube(S, [[cx + sx, sy], [cx + sx + 16, 442], [cx - 40, 418]], 15);
    mitt(S, cx + 42, 403, 14); mitt(S, cx - 44, 418, 14); return;
  }
  for (const [s, ang, item] of [[-1, p.armL, p.handL], [1, p.armR, p.handR]]) {
    const [a, b, c, a2] = armPts(S, cx + s * sx, sy, ang, s);
    // soft shadow the arm throws on the clothes
    S.g.save(); S.g.globalAlpha = 0.16; S.g.filter = 'blur(5px)'; S.g.translate(-S.lx * 9, 10); S.g.globalCompositeOperation = 'source-atop'; tube(S, [a, b, c], 15); S.g.restore();
    tube(S, [a, b, c], 15); hold(S, c[0], c[1], a2, item, s);
  }
}

// ------------------------------------------------------------------ held props
function hold(S, x, y, ang, item, s) {
  const { g, p, t } = S, dx = s * Math.sin(ang), dy = Math.cos(ang);
  if (item === 'cigarette') {
    g.save(); g.translate(x, y); g.rotate(s * -0.45);
    part(S, rr(-6, -60, 12, 56, 4), { fill: '#fbf7ee', lw: 5, soft: 4, grain: 0, inner: (q) => { q.fillStyle = '#d9913c'; q.fillRect(-6, -22, 12, 20); q.fillStyle = '#8a8390'; q.fillRect(-6, -60, 12, 7); } });
    if (p.smoke > 0 || p.seated) glow(g, 0, -60, 26, '#ff6a1c', 0.7 + 0.3 * Math.sin(t * 5)), (g.fillStyle = '#ff7a2a'), g.beginPath(), g.arc(0, -61, 6, 0, 7), g.fill();
    g.restore(); if (p.smoke > 0) wisp(S, x - s * 27, y - 62, p.smoke);
  } else if (item === 'lighter') {
    part(S, rr(x - 13, y - 48, 27, 48, 6), { fill: '#d8323a', lw: 6, soft: 7, gloss: 0.5, grain: 0 }); part(S, rr(x - 12, y - 61, 25, 15, 3), { fill: '#c9cfda', lw: 5, soft: 4, grain: 0 });
    if (p.flame > 0) {
      const f = p.flame * (0.9 + 0.1 * Math.sin(t * 40)), sw = Math.sin(t * 17) * 4, by = y - 62; glow(g, x + 1, by - 30, 92, '#ff9a30', 0.75 * p.flame);
      for (const [w, h, c] of [[14, 74, '#ff7a1c'], [10, 56, '#ffc23a'], [5, 34, '#fffbd6']]) { g.fillStyle = c; g.beginPath(); g.moveTo(x - w, by); g.bezierCurveTo(x - w * 1.5, by - h * 0.45 * f, x - w * 0.2 + sw, by - h * 0.7 * f, x + 1 + sw, by - h * f); g.bezierCurveTo(x + w * 0.4 + sw, by - h * 0.7 * f, x + w * 1.5, by - h * 0.4 * f, x + w, by); g.closePath(); g.fill(); }
      for (let i = 0; i < 5; i++) { const q = (t * 2.2 + seeded(i)) % 1; g.globalAlpha = (1 - q) * p.flame; g.fillStyle = '#ffd27a'; g.beginPath(); g.arc(x + (seeded(i + 9) - 0.5) * 54 * q, by - 20 - q * 95, 2.6, 0, 7); g.fill(); } g.globalAlpha = 1;
    }
  } else if (item === 'extinguisher') {
    part(S, rr(x - 32, y - 6, 64, 136, 26), { fill: '#d6242b', lw: 9, soft: 14, gloss: 0.55, inner: (q) => { q.fillStyle = '#f7efe0'; q.fillRect(x - 40, y + 42, 80, 42); q.fillStyle = '#21161f'; q.fillRect(x - 20, y + 52, 40, 5); q.fillRect(x - 20, y + 63, 28, 5); q.fillStyle = '#ffb020'; q.fillRect(x - 40, y + 88, 80, 6); } });
    part(S, rr(x - 15, y - 30, 30, 28, 6), { fill: '#454854', lw: 7, soft: 7 }); part(S, ell(x - s * 24, y - 14, 10, 10), { fill: '#fff', lw: 5, soft: 3, grain: 0 }); line(S, [[x - s * 24, y - 14], [x - s * 20, y - 19]], 3, '#d6242b');
    const hose = path((q) => { q.moveTo(x + s * 13, y - 20); q.quadraticCurveTo(x + s * 76, y - 62, x + s * 116, y - 20); }); g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = 17; g.stroke(hose); g.strokeStyle = '#4b4e5c'; g.lineWidth = 8; g.stroke(hose);
    part(S, path((q) => { q.moveTo(x + s * 104, y - 32); q.lineTo(x + s * 150, y - 20); q.lineTo(x + s * 138, y + 20); q.lineTo(x + s * 102, y - 4); q.closePath(); }), { fill: '#33343f', lw: 7, soft: 6 });
  } else if (item === 'phone') {
    part(S, rr(x - 17, y - 58, 34, 60, 7), { fill: '#2b3044', lw: 6, soft: 6, inner: (q) => { q.fillStyle = '#9fe0ff'; q.fillRect(x - 12, y - 52, 24, 42); q.fillStyle = '#fff'; q.fillRect(x - 8, y - 46, 14, 4); q.fillRect(x - 8, y - 38, 9, 4); } });
  } else if (item === 'cup') {
    part(S, path((q) => { q.moveTo(x - 17, y - 50); q.lineTo(x + 17, y - 50); q.lineTo(x + 12, y - 4); q.lineTo(x - 12, y - 4); q.closePath(); }), { fill: '#f4efe6', lw: 6, soft: 6, inner: (q) => { q.fillStyle = '#c0503e'; q.fillRect(x - 20, y - 34, 40, 16); } }); wisp(S, x, y - 54, 0.35);
  } else if (item === 'book') {
    for (const b of [-1, 1]) part(S, path((q) => { q.moveTo(x + 24, y - 18); q.quadraticCurveTo(x + 24 + b * 26, y - 30, x + 24 + b * 52, y - 20); q.lineTo(x + 24 + b * 52, y - 78); q.quadraticCurveTo(x + 24 + b * 26, y - 90, x + 24, y - 76); q.closePath(); }), { fill: b < 0 ? '#2f7f8f' : '#358c9d', lw: 7, soft: 9 });
  } else if (item === 'chalk') part(S, rr(x - 6, y - 32, 12, 32, 4), { fill: '#fff', lw: 5, soft: 4 });
  else if (item === 'ashtray') part(S, rr(x - 42, y - 46, 84, 38, 8), { fill: '#b9c2d4', lw: 7, soft: 8, gloss: 0.6, inner: (q) => { q.strokeStyle = '#4e566c'; q.lineWidth = 4; q.strokeRect(x - 31, y - 36, 62, 19); } });
  else if (item === 'point') { line(S, [[x, y], [x + dx * 34, y + dy * 34]], 10); }
  else if (item === 'thumb') { line(S, [[x, y], [x + s * 3, y - 34]], 12); }
  mitt(S, x, y, item === 'fist' ? 20 : 15, ang, s);
}
function glow(g, x, y, r, col, a) { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, col); q.addColorStop(1, 'rgba(255,120,0,0)'); g.save(); g.globalAlpha = a; g.fillStyle = q; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.restore(); }

// ------------------------------------------------------------------ head and face
function head(S) {
  const { g, C, hx, hy, R } = S;
  S.headPath = path((p) => { // a touch wider at the brow, softer at the chin: not a perfect circle
    p.moveTo(hx, hy - R); p.bezierCurveTo(hx + 66, hy - R, hx + R + 5, hy - 60, hx + R + 3, hy - 4); p.bezierCurveTo(hx + R, hy + 58, hx + 56, hy + R + 2, hx, hy + R + 2);
    p.bezierCurveTo(hx - 56, hy + R + 2, hx - R, hy + 58, hx - R - 3, hy - 4); p.bezierCurveTo(hx - R - 5, hy - 60, hx - 66, hy - R, hx, hy - R); p.closePath();
  });
  part(S, S.headPath, { fill: '#fffaf4', lw: 14, soft: 25, shade: 0.52, rim: 0, grain: 0.03 });
  C.face?.(S);
  if (S.kind === 'p6') { C.hair?.(S); face(S, true); } else { face(S); C.hair?.(S); }
  C.hat?.(S); C.extra?.(S);
  if (S.p.smoke > 0 && S.p.handR !== 'cigarette' && S.p.handL !== 'cigarette') mouthCig(S);
}
function face(S, bearded) {
  const { g, p, hx, hy } = S, [raise, ang, lid0, mouth, wide] = EXPR[p.expr] || EXPR.neutral;
  const lid = Math.max(lid0, S.blink), py = p.pupil[1], px = p.pupil[0], fx = hx + S.fx, ey = hy + 4 + S.fy;
  for (const s of [-1, 1]) {
    const x = fx + s * 39 * (1 - Math.abs(S.turn) * 0.05 * (s === Math.sign(S.turn) ? 1 : 0));
    if (wide && S.blink < 0.6) {
      const r = p.expr === 'panic' || p.expr === 'shock' ? 25 : 21; g.fillStyle = '#fff'; g.strokeStyle = INK; g.lineWidth = 6.5; g.beginPath(); g.arc(x, ey, r, 0, 7); g.fill(); g.stroke();
      g.save(); g.beginPath(); g.arc(x, ey, r - 3, 0, 7); g.clip(); g.fillStyle = 'rgba(120,90,160,.28)'; g.fillRect(x - r, ey - r, r * 2, r * 0.7); g.restore();
      const j = p.expr === 'panic' ? Math.sin(S.t * 46 + s) * 1.6 : 0; g.fillStyle = INK; g.beginPath(); g.arc(x + Math.max(-9, Math.min(9, px * 0.6)) + j, ey + Math.max(-8, Math.min(8, py * 0.5)), 9.5, 0, 7); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x + S.lx * 3 + px * 0.6, ey - 4 + py * 0.5, 3, 0, 7); g.fill();
    } else if (lid > 0.9) { g.strokeStyle = INK; g.lineWidth = 7; g.beginPath(); g.moveTo(x - 17, ey); g.quadraticCurveTo(x, ey + 9, x + 17, ey); g.stroke(); }
    else {      // half-lidded dot under a flat lid line: the deadpan look
      const top = ey - 15 + 27 * lid, ix = x + Math.max(-7, Math.min(7, px * 0.45)); g.save(); g.beginPath(); g.rect(x - 40, top, 80, 60); g.clip(); g.fillStyle = INK; g.beginPath(); g.ellipse(ix, ey, 12.5, 14.5, 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(ix + S.lx * 4, Math.max(top + 5, ey - 4), 2.8, 0, 7); g.fill(); g.restore();
      if (lid > 0.12) { g.strokeStyle = INK; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(x - 23, top + s * ang * 7); g.lineTo(x + 23, top - s * ang * 7); g.stroke(); }
    }
    g.save(); g.translate(fx + s * 41, ey - 41 - raise); g.rotate(-s * ang); g.fillStyle = INK; g.beginPath(); g.moveTo(-26, 4); g.quadraticCurveTo(0, -11, 26, 1); g.quadraticCurveTo(0, 0, -26, 4); g.closePath(); g.lineWidth = 5; g.lineJoin = 'round'; g.strokeStyle = INK; g.stroke(); g.fill(); g.restore();
  }
  const x = fx * 1, y = hy + 53 + S.fy; g.strokeStyle = INK; g.lineCap = g.lineJoin = 'round'; g.lineWidth = 7; void bearded;
  const open = (pth, teeth, tongue) => { g.fillStyle = '#42131f'; g.fill(pth); g.save(); g.clip(pth); if (tongue) { g.fillStyle = '#e0626d'; g.beginPath(); g.ellipse(x, y + tongue, 17, 10, 0, 0, 7); g.fill(); } if (teeth) { g.fillStyle = '#fffaf2'; g.fillRect(x - 40, y - 26, 80, teeth); } g.restore(); g.stroke(pth); };
  const q = (...a) => { g.beginPath(); g.moveTo(x + a[0], y + a[1]); g.quadraticCurveTo(x + a[2], y + a[3], x + a[4], y + a[5]); g.stroke(); };
  switch (mouth) {
    case 'smirk': q(-22, 3, 8, 15, 27, -9); q(23, -13, 30, -9, 30, -3); break;
    case 'O': open(ell(x, y + 7, 15, 20), 0, 18); break;
    case 'flat': q(-15, 3, 0, 1, 16, 4); break;
    case 'frown': q(-22, 12, 0, -7, 22, 12); break;
    case 'grit': { const m = rr(x - 28, y - 8, 56, 25, 9); g.fillStyle = '#fffaf2'; g.fill(m); g.stroke(m); g.lineWidth = 4; for (const a of [-14, 0, 14]) line(S, [[x + a, y - 7], [x + a, y + 16]], 3.5); line(S, [[x - 27, y + 4], [x + 27, y + 4]], 3.5); break; }
    case 'smile': open(path((m) => { m.moveTo(x - 26, y - 5); m.quadraticCurveTo(x, y + 3, x + 26, y - 5); m.quadraticCurveTo(x + 16, y + 24, x, y + 24); m.quadraticCurveTo(x - 16, y + 24, x - 26, y - 5); }), 27, 19); break;
    case 'smallsmile': q(-15, 0, 1, 13, 17, -2); break;
    case 'grin': open(path((m) => { m.moveTo(x - 27, y - 2); m.quadraticCurveTo(x + 4, y + 5, x + 31, y - 12); m.quadraticCurveTo(x + 24, y + 22, x + 2, y + 21); m.quadraticCurveTo(x - 18, y + 18, x - 27, y - 2); }), 33, 24); break;
    case 'wavy': g.beginPath(); g.moveTo(x - 23, y + 6); g.quadraticCurveTo(x - 12, y - 5, x, y + 5); g.quadraticCurveTo(x + 12, y + 15, x + 23, y + 4); g.stroke(); break;
    case 'wavyO': { const w = Math.sin(S.t * 30) * 2; open(path((m) => { m.moveTo(x - 25, y - 4); m.quadraticCurveTo(x - 12, y - 14 - w, x, y - 7); m.quadraticCurveTo(x + 12, y - 14 + w, x + 25, y - 4); m.quadraticCurveTo(x + 28, y + 29, x, y + 32); m.quadraticCurveTo(x - 28, y + 29, x - 25, y - 4); }), 24, 29); break; }
    case 'whistle': open(ell(x + 5, y + 5, 9, 10), 0, 0); break;
    case 'yell': open(path((m) => { m.moveTo(x - 32, y - 12); m.quadraticCurveTo(x, y - 18, x + 32, y - 12); m.quadraticCurveTo(x + 30, y + 38, x, y + 39); m.quadraticCurveTo(x - 30, y + 38, x - 32, y - 12); }), 21, 34); break;
    default: q(-13, 3, 0, 5, 14, 2);
  }
}
function mouthCig(S) {
  const { g, t } = S, x = S.hx + S.fx + 20, y = S.hy + 57 + S.fy; g.save(); g.translate(x, y); g.rotate(0.12 + Math.sin(t * 3) * 0.03);
  part(S, rr(0, -6, 62, 12, 4), { fill: '#fbf7ee', lw: 5, soft: 4, grain: 0, inner: (q) => { q.fillStyle = '#d9913c'; q.fillRect(0, -6, 19, 12); } }); glow(g, 63, 0, 28, '#ff6a1c', 0.7 + 0.3 * Math.sin(t * 5)); g.fillStyle = '#ff7a2a'; g.beginPath(); g.arc(63, 0, 6.5, 0, 7); g.fill(); g.restore(); wisp(S, x + 66, y - 8, S.p.smoke);
}
function wisp(S, x, y, k) {
  const { g, t } = S, rise = Math.max(30, Math.min(190, y - 16)); g.save(); g.lineCap = 'round'; g.filter = 'blur(2.5px)';
  for (let i = 0; i < 3; i++) { let px = x, py = y; for (let s = 0.04; s <= 1; s += 0.04) { const nx = x + Math.sin(s * 7 - t * 3 + i * 1.9) * 23 * s + i * 7 * s, ny = y - s * rise; g.globalAlpha = Math.min(1, k) * 0.55 * (1 - s); g.strokeStyle = i ? '#cfc9e4' : '#ffffff'; g.lineWidth = 6 + s * 15; g.beginPath(); g.moveTo(px, py); g.lineTo(nx, ny); g.stroke(); px = nx; py = ny; } }
  g.restore();
}

// ------------------------------------------------------------------ emotion marks
function marks(S) {
  const { g, p, hx, hy, t } = S;
  if (p.sweat > 0) for (const [dx, dy, o] of [[100, -40, 0], [-108, -18, 0.5], [112, 14, 0.3]]) { const q = (t * 1.1 + o) % 1; g.save(); g.globalAlpha = Math.min(1, p.sweat * 1.5) * Math.sin(Math.PI * q); g.translate(hx + dx, hy + dy + q * 46); part(S, path((m) => { m.moveTo(0, -21); m.quadraticCurveTo(17, 6, 0, 13); m.quadraticCurveTo(-17, 6, 0, -21); }), { fill: '#6fd0ff', lw: 5, soft: 5, grain: 0, gloss: 0.4 }); g.restore(); }
  if (p.anger > 0) { g.save(); g.translate(hx + 92, hy - 118); const z = p.anger * (1 + 0.08 * Math.sin(t * 18)); g.scale(z, z); for (const [c, w] of [[INK, 17], ['#f0382f', 9]]) { g.strokeStyle = c; g.lineWidth = w; for (let i = 0; i < 4; i++) { g.save(); g.rotate(i * Math.PI / 2); g.beginPath(); g.moveTo(8, -26); g.quadraticCurveTo(8, -8, 26, -8); g.stroke(); g.restore(); } } g.restore(); }
  if (p.notes > 0) { g.save(); g.font = '800 62px Poppins'; for (let i = 0; i < 3; i++) { const q = (t * 0.7 + i / 3) % 1; g.globalAlpha = Math.min(1, p.notes) * Math.sin(Math.PI * q); const x = hx + 108 + i * 14 + Math.sin(q * 7) * 10, y = hy + 20 - q * 160; g.strokeStyle = INK; g.lineWidth = 11; g.strokeText(i % 2 ? '\u266B' : '\u266A', x, y); g.fillStyle = ['#ffd24a', '#7fe0ff', '#ff9ab8'][i]; g.fillText(i % 2 ? '\u266B' : '\u266A', x, y); } g.restore(); }
  if (p.question > 0) { g.save(); g.translate(hx + 120, hy - 120); g.scale(p.question, p.question); g.font = '800 100px Poppins'; g.textAlign = 'center'; g.lineWidth = 16; g.strokeStyle = INK; g.strokeText('?', 0, 0); g.fillStyle = '#ffd23f'; g.fillText('?', 0, 0); g.restore(); }
  if (p.cough > 0) for (let i = 0; i < 5; i++) { const q = (t * 1.3 + i / 5) % 1; g.save(); g.globalAlpha = Math.min(1, p.cough) * (1 - q) * 0.75; cloudBall(g, hx + 60 + q * 120, hy + 56 - q * 50 + (i % 3) * 9, 14 + q * 30, '#e9e4f2', '#9a8fb4'); g.restore(); }
}

// ------------------------------------------------------------------ effects cards: fire, smoke, extinguisher powder
function cloudBall(g, x, y, r, lit, dark) { const q = g.createRadialGradient(x + r * 0.3, y - r * 0.38, r * 0.05, x, y, r); q.addColorStop(0, lit); q.addColorStop(0.38, mixc(lit, dark, 0.35, 0.9)); q.addColorStop(0.7, mixc(lit, dark, 0.8, 0.5)); q.addColorStop(1, mixc(lit, dark, 1, 0)); g.fillStyle = q; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
function mixc(a, b, k, al) { const h = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), x = h(a), y = h(b); return `rgba(${x.map((v, i) => Math.round(v + (y[i] - v) * k)).join(',')},${al})`; }
function drawFx(g, kind, p, t) {
  const k = p.k ?? 1;
  if (kind === 'flames') {
    glow(g, 256, 620, 250, '#ff7a1c', 0.6 * k);
    for (const [c, sc, bl, a] of [['#c92a12', 1.05, 7, 0.75], ['#ff5a16', 0.92, 3, 0.95], ['#ff9a22', 0.7, 2, 1], ['#ffd34a', 0.47, 2, 1], ['#fffbe0', 0.24, 3, 1]]) {
      g.save(); g.filter = `blur(${bl}px)`; g.globalAlpha = a; g.fillStyle = c;
      for (let i = 0; i < 7; i++) { const x = 256 + (i - 3) * 50 * (0.35 + sc * 0.65), f = 0.72 + 0.2 * Math.sin(t * (8 + i * 1.9) + i * 2.1) + 0.13 * Math.sin(t * 21 + i * 5), h = (300 + seeded(i) * 250 - Math.abs(i - 3) * 55) * sc * f * k, w = 58 * (0.35 + sc * 0.65), sw = Math.sin(t * 6 + i * 1.3) * 24, b = 744;
        g.beginPath(); g.moveTo(x - w, b); g.bezierCurveTo(x - w * 1.35, b - h * 0.38, x - w * 0.15 - sw, b - h * 0.6, x + sw, b - h); g.bezierCurveTo(x + w * 0.1 + sw * 1.4, b - h * 0.62, x + w * 1.4, b - h * 0.36, x + w, b); g.closePath(); g.fill(); }
      g.restore();
    }
    for (let i = 0; i < 26; i++) { const q = (t * (0.7 + seeded(i) * 0.6) + seeded(i + 50)) % 1; g.globalAlpha = (1 - q) * k; g.fillStyle = i % 3 ? '#ffb03a' : '#fff1b0'; g.beginPath(); g.arc(256 + (seeded(i + 7) - 0.5) * 300 + Math.sin(q * 9 + i) * 22, 640 - q * 560 * k, 2 + seeded(i + 3) * 3.4, 0, 7); g.fill(); } g.globalAlpha = 1; return;
  }
  const spray = kind === 'spray', n = spray ? 90 : 80;
  const ps = []; for (let i = 0; i < n; i++) { const a = seeded(i + 3), b = seeded(i + 41), life = spray ? 0.8 : 3.1, q = (t / life + a) % 1; ps.push(spray ? [90 + q * 360, 430 + (b - 0.5) * 430 * q - q * 40, 16 + q * 72, q] : [256 + (b - 0.5) * 330 * (0.35 + q) + Math.sin(q * 5 + i) * 24, 730 - q * 640, 34 + q * 92, q]); }
  ps.sort((a, b) => b[3] - a[3]);
  for (const [x, y, r, q] of ps) { g.globalAlpha = Math.min(1, k) * Math.pow(Math.sin(Math.PI * Math.min(1, q * 0.96 + 0.04)), 0.7) * (spray ? 0.75 : 0.7); cloudBall(g, x, y, r * 1.25, spray ? '#ffffff' : (q < 0.18 ? '#c8683a' : '#6f6675'), spray ? '#b9c4ea' : '#352b3c'); }
  g.globalAlpha = 1;
}
void contact;
