// Flat 2D stick characters on a 1024x1536 transparent canvas (feet at the bottom edge).
// Drawing space is 512x768; the canvas is scaled 2x so close-ups stay crisp.
// draw(g, kind, pose, t) - pose fields are listed in DEFAULT; t (seconds) animates smoke and notes.

export const CW = 512, CH = 768;
const INK = '#1d1d22';

export const LOOK = {
  hank: { hat: '#e8b923', body: '#3b6fd8', straps: '#ff8a2a', pack: '#ff8a2a', pillow: '#2bb3a3', low: 545 },
  dot: { coat: '#ffffff', shirt: '#1fa5a0', hair: '#4a2e1f', glasses: true, low: 610 },
  attendant: { body: '#1f2f5a', scarf: '#e23b3b', hair: '#3b2416', bun: true, cap: '#1f2f5a', low: 560 },
  eng1: { body: '#d9534f', hair: '#2a2a2a', short: true, low: 545 },
  eng2: { body: '#7aa6d8', tie: '#1f2f5a', bald: true, glasses: true, low: 545 },
  eng3: { body: '#e9a23b', hair: '#9a9a9a', short: true, low: 545 },
  p1: { body: '#8bc34a', hair: '#6b3e1f', short: true, low: 545 },
  p2: { body: '#e86fa8', hair: '#1d1d22', bun: true, low: 545 },
  p3: { body: '#ffffff', hair: '#c9a14a', short: true, glasses: true, low: 545 },
  p4: { body: '#5c6bc0', hair: '#3a2a20', bald: true, low: 545 },
  p5: { body: '#26a69a', hair: '#b04a2a', bun: true, low: 545 },
  p6: { body: '#ef8f3a', hair: '#2a2a2a', short: true, cap: '#c0392b', low: 545 },
};

const EXPR = { // brow raise, brow angle (+ = angry), lid 0..1, mouth, eye scale
  neutral: [0, 0, 0, 'line', 1], smug: [6, -0.12, 0.5, 'smirk', 1], shock: [28, -0.3, 0, 'O', 1.45],
  sideeye: [0, 0.02, 0.55, 'flat', 1], deflated: [6, -0.38, 0.35, 'frown', 1], determined: [-6, 0.32, 0.15, 'flat', 1],
  angry: [-8, 0.5, 0.2, 'grit', 1], happy: [12, -0.1, 0, 'smile', 1], calm: [6, 0, 0.25, 'smallsmile', 1],
  amused: [10, -0.05, 0.35, 'smirk', 1], sheepish: [14, -0.32, 0.1, 'wavy', 1], confused: [10, -0.2, 0, 'wavy', 1],
  proud: [10, -0.1, 0.4, 'grin', 1], panic: [30, -0.42, 0, 'wavyO', 1.6], innocent: [18, -0.15, 0, 'whistle', 1],
  relaxed: [4, -0.05, 0.6, 'smallsmile', 1], serious: [-2, 0.18, 0.3, 'line', 1], sleep: [0, 0, 1, 'smallsmile', 1],
  yelling: [-10, 0.55, 0.1, 'yell', 1.1],
};

export const DEFAULT = {
  expr: 'neutral', pupil: [0, 0], facing: 1, armL: [0.25, 0.1], armR: [0.25, 0.1], legL: [0.12, 0], legR: [0.12, 0],
  tilt: 0, squash: 1, sweat: 0, anger: 0, question: 0, heart: 0, notes: 0, cough: 0, blink: 0,
  handL: null, handR: null, crossed: false, smoke: 0, flame: 0, seated: false, wave: 0,
};

// 2D effects drawn on the same cards: flames, smoke, extinguisher spray. pose.k = intensity 0..1.
function seeded(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
function drawFx(g, kind, p, t) {
  const k = p.k ?? 1;
  g.lineJoin = g.lineCap = 'round';
  if (kind === 'flames') {
    for (let layer = 0; layer < 3; layer++) {
      const col = ['#ff5a1f', '#ff9a2a', '#ffe27a'][layer], sc = [1, 0.72, 0.42][layer];
      for (let i = 0; i < 5; i++) {
        const x = 256 + (i - 2) * 62 * sc, flick = 0.8 + 0.25 * Math.sin(t * (9 + i * 2.3) + i * 1.7) + 0.12 * Math.sin(t * 23 + i);
        const h = (260 + seeded(i) * 220) * sc * flick * k, w = 70 * sc;
        const base = 740, sway = Math.sin(t * 5 + i) * 18 * sc;
        g.fillStyle = col; g.strokeStyle = layer === 0 ? INK : col; g.lineWidth = layer === 0 ? 8 : 0;
        g.beginPath(); g.moveTo(x - w, base);
        g.bezierCurveTo(x - w * 1.1, base - h * 0.45, x - w * 0.2 + sway, base - h * 0.75, x + sway * 1.6, base - h);
        g.bezierCurveTo(x + w * 0.3 + sway, base - h * 0.7, x + w * 1.1, base - h * 0.45, x + w, base);
        g.closePath(); g.fill(); if (layer === 0) g.stroke();
      }
    }
    return;
  }
  const n = kind === 'spray' ? 26 : 18;
  for (let i = 0; i < n; i++) {
    const r0 = seeded(i + 3), r1 = seeded(i + 41), life = kind === 'spray' ? 0.9 : 2.4;
    const ph = ((t + r0 * life) / life) % 1;
    let x, y, r;
    if (kind === 'spray') { x = 80 + ph * 380 + (r1 - 0.5) * 120 * ph; y = 420 + (r1 - 0.5) * 380 * ph - ph * 60; r = 18 + ph * 70; }
    else { x = 256 + (r1 - 0.5) * 300 * (0.4 + ph); y = 720 - ph * 640; r = 30 + ph * 80; }
    g.globalAlpha = Math.min(1, k) * (kind === 'spray' ? 0.95 : 0.85) * Math.sin(Math.PI * Math.min(1, ph * 1.2));
    g.fillStyle = kind === 'spray' ? '#ffffff' : (i % 3 ? '#5a5a60' : '#7a7a80');
    g.strokeStyle = INK; g.lineWidth = 5;
    g.beginPath(); g.arc(x, y, r * (0.6 + 0.4 * Math.min(1, k)), 0, Math.PI * 2); g.fill(); g.stroke();
  }
  g.globalAlpha = 1;
}

export function draw(g, kind, pose, t = 0) {
  const p = { ...DEFAULT, ...pose }, L = LOOK[kind] || LOOK.p1;
  g.save();
  g.clearRect(0, 0, CW * 2, CH * 2);
  g.scale(2, 2);
  if (kind === 'flames' || kind === 'smokefx' || kind === 'spray') { drawFx(g, kind, p, t); g.restore(); return; }
  if (p.facing < 0) { g.translate(CW, 0); g.scale(-1, 1); }
  g.lineCap = g.lineJoin = 'round';
  g.translate(CW / 2, CH - 14); g.scale(1, p.squash); g.translate(-CW / 2, -(CH - 14));
  const hipY = L.low, cx = CW / 2;
  g.translate(cx, hipY); g.rotate(p.tilt); g.translate(-cx, -hipY);
  const hx = cx, hy = 196, R = 108, shY = 352, shX = 50, hipX = 26;
  const S = { g, p, L, kind, t };

  if (p.seated) {   // front view of a seated figure: short foreshortened thighs, shins straight down
    g.strokeStyle = INK; g.lineWidth = 12;
    for (const s of [-1, 1]) {
      const kx = cx + s * (hipX + 10), ky = hipY + 34, fx = cx + s * (hipX + 16), fy = hipY + 168;
      g.beginPath(); g.moveTo(cx + s * hipX, hipY); g.lineTo(kx, ky); g.lineTo(fx, fy); g.stroke();
      g.fillStyle = INK; g.beginPath(); g.ellipse(fx + s * 8, fy + 2, 20, 10, 0, 0, Math.PI * 2); g.fill();
    }
  }
  else { limb(S, cx - hipX, hipY, p.legL, -1, 104, 100, false); limb(S, cx + hipX, hipY, p.legR, 1, 104, 100, false); }

  if (kind === 'hank') rrect(S, cx + 26, 340, 92, 150, 22, L.pack);
  if (L.hair && !L.bald && kind === 'dot') { g.fillStyle = L.hair; g.strokeStyle = INK; g.lineWidth = 7; g.beginPath(); g.ellipse(hx + 112, hy - 30, 34, 62, 0.5, 0, Math.PI * 2); g.fill(); g.stroke(); }
  if (L.bun) { g.fillStyle = L.hair; g.strokeStyle = INK; g.lineWidth = 7; g.beginPath(); g.arc(hx, hy - R - 18, 36, 0, Math.PI * 2); g.fill(); g.stroke(); }

  body(S, cx, hx, hy);
  if (p.crossed) {
    g.strokeStyle = INK; g.lineWidth = 11;
    g.beginPath(); g.moveTo(cx - shX, shY); g.lineTo(cx - 40, 430); g.lineTo(cx + 46, 410); g.stroke();
    g.beginPath(); g.moveTo(cx + shX, shY); g.lineTo(cx + 40, 438); g.lineTo(cx - 46, 418); g.stroke();
    dot(S, cx + 48, 410, 15); dot(S, cx - 48, 418, 15);
  } else {
    const hl = limb(S, cx - shX, shY, p.armL, -1, 100, 92, true);
    const hr = limb(S, cx + shX, shY, p.armR, 1, 100, 92, true);
    hand(S, hl, p.handL, -1); hand(S, hr, p.handR, 1);
  }
  head(S, hx, hy, R);
  if (kind === 'hank') pillow(S, cx);
  if (p.sweat > 0) sweat(S, hx + 96, hy - 50 + p.sweat * 30, p.sweat);
  if (p.anger > 0) anger(S, hx + 84, hy - 118, p.anger);
  if (p.question > 0) glyph(S, '?', hx + 120, hy - 130, p.question, '#ffd23f');
  if (p.heart > 0) heart(S, hx - 150, hy - 120, p.heart);
  if (p.notes > 0) notes(S, hx + 90, hy + 10, p.notes, t);
  if (p.cough > 0) puffs(S, hx + 60, hy + 50, p.cough, t);
  g.restore();
}

function body(S, cx, hx, hy) {
  const { g, L, kind } = S;
  if (kind === 'dot') {
    rrect(S, cx - 62, 318, 124, L.low - 318, 30, L.coat);
    g.fillStyle = L.shirt; g.beginPath(); g.moveTo(cx - 26, 322); g.lineTo(cx, 380); g.lineTo(cx + 26, 322); g.closePath(); g.fill();
    g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(cx - 30, 322); g.lineTo(cx, 386); g.lineTo(cx + 30, 322); g.stroke();
    g.beginPath(); g.moveTo(cx, 386); g.lineTo(cx, L.low - 6); g.stroke();
    rrect(S, cx + 18, 470, 34, 30, 6, L.coat);
    return;
  }
  rrect(S, cx - 56, 318, 112, L.low - 318, 34, L.body);
  if (kind === 'hank') {
    rrect(S, cx - 30, 360, 60, 54, 10, '#5b8ae6');
    g.strokeStyle = L.straps; g.lineWidth = 12;
    for (const sx of [-34, 34]) { g.beginPath(); g.moveTo(cx + sx, 322); g.lineTo(cx + sx * 0.8, 440); g.stroke(); }
  } else if (kind === 'attendant') {
    g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(cx - 24, 322); g.lineTo(cx, 372); g.lineTo(cx + 24, 322); g.closePath(); g.fill();
    g.fillStyle = L.scarf; g.strokeStyle = INK; g.lineWidth = 5;
    g.beginPath(); g.moveTo(cx - 30, 326); g.quadraticCurveTo(cx, 352, cx + 30, 326); g.lineTo(cx + 40, 360); g.lineTo(cx + 18, 352); g.closePath(); g.fill(); g.stroke();
    for (const by of [400, 440, 480]) { g.fillStyle = '#e8c35a'; g.beginPath(); g.arc(cx, by, 6, 0, Math.PI * 2); g.fill(); }
  } else if (L.tie) {
    g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(cx - 22, 322); g.lineTo(cx, 360); g.lineTo(cx + 22, 322); g.closePath(); g.fill();
    g.fillStyle = L.tie; g.strokeStyle = INK; g.lineWidth = 5;
    g.beginPath(); g.moveTo(cx - 9, 330); g.lineTo(cx + 9, 330); g.lineTo(cx + 13, 430); g.lineTo(cx, 446); g.lineTo(cx - 13, 430); g.closePath(); g.fill(); g.stroke();
  } else {
    g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(cx - 26, 324); g.quadraticCurveTo(cx, 350, cx + 26, 324); g.stroke();
  }
}

function head(S, hx, hy, R) {
  const { g, p, L, kind } = S;
  g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = 8;
  g.beginPath(); g.arc(hx, hy, R, 0, Math.PI * 2); g.fill(); g.stroke();
  if (L.hair && !L.bald) {
    g.fillStyle = L.hair;
    if (kind === 'dot' || L.bun) { g.beginPath(); g.arc(hx, hy, R - 4, Math.PI * 1.08, Math.PI * 1.92); g.quadraticCurveTo(hx + 10, hy - 52, hx - 98, hy - 40); g.fill(); }
    else if (L.short) { g.beginPath(); g.arc(hx, hy, R - 4, Math.PI * 1.02, Math.PI * 1.98); g.quadraticCurveTo(hx + 40, hy - 70, hx - 20, hy - 66); g.quadraticCurveTo(hx - 70, hy - 60, hx - 104, hy - 10); g.fill(); }
  }
  face(S, hx, hy);
  if (L.hat) hat(S, hx, hy, R, L.hat);
  if (L.cap && kind === 'attendant') { rrect(S, hx - 54, hy - R - 20, 108, 34, 12, L.cap); g.fillStyle = '#e8c35a'; g.beginPath(); g.arc(hx, hy - R - 3, 7, 0, Math.PI * 2); g.fill(); }
  if (L.cap && kind !== 'attendant') { g.fillStyle = L.cap; g.strokeStyle = INK; g.lineWidth = 7; g.beginPath(); g.ellipse(hx, hy - 64, R - 6, 52, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke(); rrect(S, hx - 20, hy - 76, 150, 18, 9, L.cap); }
  if (L.glasses) {
    g.strokeStyle = INK; g.lineWidth = 6;
    for (const ex of [-38, 38]) { g.beginPath(); g.arc(hx + ex, hy - 2, 30, 0, Math.PI * 2); g.stroke(); }
    g.beginPath(); g.moveTo(hx - 8, hy - 4); g.lineTo(hx + 8, hy - 4); g.stroke();
  }
}

function face(S, hx, hy) {
  const { g, p } = S;
  const [raise, ang, lid0, mouth, es] = EXPR[p.expr] || EXPR.neutral;
  const lid = Math.max(lid0, p.blink);
  const [px, py] = p.pupil;
  for (const s of [-1, 1]) {
    const ex = hx + s * 38 + px, ey = hy - 2 + py;
    if (es > 1.3) { g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.arc(ex, ey, 20, 0, Math.PI * 2); g.fill(); g.stroke(); }
    g.fillStyle = INK; g.beginPath(); g.arc(ex, ey, 11 * es * (es > 1.3 ? 0.55 : 1), 0, Math.PI * 2); g.fill();
    if (lid > 0) {
      g.fillStyle = '#ffffff'; g.fillRect(ex - 22, ey - 22, 44, 34 * lid + 2);
      g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(ex - 16, ey - 20 + 34 * lid); g.lineTo(ex + 16, ey - 20 + 34 * lid); g.stroke();
    }
    g.save(); g.translate(hx + s * 40, hy - 52 - raise); g.rotate(s * ang);
    g.strokeStyle = INK; g.lineWidth = 10; g.beginPath(); g.moveTo(-24, 0); g.lineTo(24, 0); g.stroke(); g.restore();
  }
  const my = hy + 48;
  g.strokeStyle = INK; g.lineWidth = 8; g.fillStyle = '#5a1d1d';
  g.beginPath();
  switch (mouth) {
    case 'smirk': g.moveTo(hx - 26, my + 2); g.quadraticCurveTo(hx + 4, my + 16, hx + 30, my - 10); g.stroke(); break;
    case 'O': g.ellipse(hx, my + 6, 16, 22, 0, 0, Math.PI * 2); g.fill(); g.stroke(); break;
    case 'flat': g.moveTo(hx - 18, my + 4); g.lineTo(hx + 18, my + 4); g.stroke(); break;
    case 'frown': g.moveTo(hx - 24, my + 14); g.quadraticCurveTo(hx, my - 6, hx + 24, my + 14); g.stroke(); break;
    case 'grit': g.fillStyle = '#ffffff'; g.rect(hx - 26, my - 4, 52, 20); g.fill(); g.stroke(); g.beginPath(); for (const tx of [-9, 9]) { g.moveTo(hx + tx, my - 4); g.lineTo(hx + tx, my + 16); } g.stroke(); break;
    case 'smile': g.moveTo(hx - 28, my - 2); g.quadraticCurveTo(hx, my + 26, hx + 28, my - 2); g.stroke(); break;
    case 'smallsmile': g.moveTo(hx - 16, my + 2); g.quadraticCurveTo(hx, my + 14, hx + 16, my + 2); g.stroke(); break;
    case 'grin': g.moveTo(hx - 30, my - 4); g.quadraticCurveTo(hx, my + 34, hx + 30, my - 4); g.closePath(); g.fill(); g.stroke(); break;
    case 'wavy': g.moveTo(hx - 24, my + 6); g.quadraticCurveTo(hx - 12, my - 4, hx, my + 6); g.quadraticCurveTo(hx + 12, my + 16, hx + 24, my + 6); g.stroke(); break;
    case 'wavyO': g.ellipse(hx, my + 10, 22, 26, 0, 0, Math.PI * 2); g.fill(); g.stroke(); break;
    case 'whistle': g.ellipse(hx + 6, my + 6, 8, 9, 0, 0, Math.PI * 2); g.stroke(); break;
    case 'yell': g.moveTo(hx - 30, my - 6); g.lineTo(hx + 30, my - 6); g.quadraticCurveTo(hx, my + 44, hx - 30, my - 6); g.fill(); g.stroke(); break;
    default: g.moveTo(hx - 22, my + 4); g.lineTo(hx + 22, my + 4); g.stroke();
  }
  if (S.p.smoke > 0 && S.p.handR !== 'cigarette' && S.p.handL !== 'cigarette') cigaretteInMouth(S, hx + 22, my + 6);
}

function hat(S, hx, hy, R, col) {
  const { g } = S;
  g.fillStyle = col; g.strokeStyle = INK; g.lineWidth = 8;
  g.beginPath(); g.ellipse(hx, hy - 60, R - 2, 74, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(hx, hy - 132); g.lineTo(hx, hy - 64); g.lineWidth = 10; g.stroke();
  rrect(S, hx - R - 26, hy - 72, 2 * R + 52, 20, 10, col);
}

function pillow(S, cx) {
  const { g, L } = S;
  g.fillStyle = L.pillow; g.strokeStyle = INK; g.lineWidth = 7;
  g.beginPath(); g.moveTo(cx - 74, 300); g.quadraticCurveTo(cx - 80, 352, cx - 30, 352); g.quadraticCurveTo(cx, 360, cx + 30, 352);
  g.quadraticCurveTo(cx + 80, 352, cx + 74, 300); g.quadraticCurveTo(cx + 40, 326, cx, 328); g.quadraticCurveTo(cx - 40, 326, cx - 74, 300); g.closePath(); g.fill(); g.stroke();
}

function limb(S, x, y, [a, b], side, l1, l2, isArm) {
  const { g } = S;
  const ex = x + side * Math.sin(a) * l1, ey = y + Math.cos(a) * l1;
  const a2 = a + b, hx = ex + side * Math.sin(a2) * l2, hy = ey + Math.cos(a2) * l2;
  g.strokeStyle = INK; g.lineWidth = isArm ? 11 : 12;
  g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.lineTo(hx, hy); g.stroke();
  if (!isArm) { g.fillStyle = INK; g.beginPath(); g.ellipse(hx + side * 10, hy + 2, 20, 10, 0, 0, Math.PI * 2); g.fill(); }
  return [hx, hy, a2];
}

function hand(S, [x, y, ang], item, side) {
  const { g, p, t } = S;
  const dx = side * Math.sin(ang), dy = Math.cos(ang);
  if (item === 'cigarette') {
    g.save(); g.translate(x, y); g.rotate(side * -0.5);
    g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = 4; g.fillRect(-4, -46, 10, 44); g.strokeRect(-4, -46, 10, 44);
    g.fillStyle = '#e9a23b'; g.fillRect(-4, -14, 10, 12);
    g.fillStyle = p.smoke > 0 ? '#ff5a1f' : '#9a9a9a'; g.beginPath(); g.arc(1, -48, 6, 0, Math.PI * 2); g.fill();
    if (p.smoke > 0) { g.fillStyle = 'rgba(255,170,60,0.55)'; g.beginPath(); g.arc(1, -48, 12, 0, Math.PI * 2); g.fill(); }
    g.restore();
    if (p.smoke > 0) wisp(S, x + side * 18, y - 60, p.smoke);
  }
  if (item === 'lighter') {
    g.fillStyle = '#e23b3b'; g.strokeStyle = INK; g.lineWidth = 5; g.fillRect(x - 10, y - 40, 22, 38); g.strokeRect(x - 10, y - 40, 22, 38);
    if (p.flame > 0) {
      const fl = p.flame * (0.9 + 0.1 * Math.sin(t * 40));
      g.fillStyle = '#ffb020'; g.beginPath(); g.moveTo(x - 9, y - 44); g.quadraticCurveTo(x + 1, y - 44 - 70 * fl, x + 11, y - 44); g.closePath(); g.fill();
      g.fillStyle = '#fff2a8'; g.beginPath(); g.moveTo(x - 4, y - 44); g.quadraticCurveTo(x + 1, y - 44 - 34 * fl, x + 6, y - 44); g.closePath(); g.fill();
    }
  }
  if (item === 'extinguisher') {
    rrect(S, x - 28, y - 10, 56, 120, 20, '#d92b2b');
    rrect(S, x - 12, y - 30, 24, 24, 6, '#2a2a2a');
    g.strokeStyle = INK; g.lineWidth = 9; g.beginPath(); g.moveTo(x + 10, y - 22); g.quadraticCurveTo(x + side * 90, y - 40, x + side * 120, y - 10); g.stroke();
  }
  if (item === 'chalk') { g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = 4; g.fillRect(x - 6, y - 26, 12, 30); g.strokeRect(x - 6, y - 26, 12, 30); }
  if (item === 'thumb') { g.strokeStyle = INK; g.lineWidth = 11; g.beginPath(); g.moveTo(x, y); g.lineTo(x + side * 4, y - 34); g.stroke(); }
  if (item === 'point') { g.strokeStyle = INK; g.lineWidth = 10; g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx * 36, y + dy * 36); g.stroke(); }
  if (item === 'fist') { dot(S, x, y, 22); return; }
  if (item === 'ashtray') { rrect(S, x - 34, y - 30, 68, 26, 6, '#b9bec6'); }
  dot(S, x, y, 16);
}

function cigaretteInMouth(S, x, y) {
  const { g, p } = S;
  g.save(); g.translate(x, y); g.rotate(0.15);
  g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = 4; g.fillRect(0, -5, 56, 10); g.strokeRect(0, -5, 56, 10);
  g.fillStyle = '#e9a23b'; g.fillRect(0, -5, 14, 10);
  g.fillStyle = '#ff5a1f'; g.beginPath(); g.arc(58, 0, 6, 0, Math.PI * 2); g.fill();
  g.restore();
  wisp(S, x + 64, y - 14, p.smoke);
}

function wisp(S, x, y, k) {
  const { g, t } = S;
  g.save(); g.globalAlpha = Math.min(1, k); g.strokeStyle = 'rgba(235,235,240,0.85)'; g.lineWidth = 9;
  for (let i = 0; i < 2; i++) {
    g.beginPath();
    for (let s = 0; s <= 1.001; s += 0.05) {
      const yy = y - s * 150, xx = x + Math.sin(s * 7 + t * 3 + i * 2) * 16 * s + i * 12;
      s === 0 ? g.moveTo(xx, yy) : g.lineTo(xx, yy);
    }
    g.stroke();
  }
  g.restore();
}

function rrect(S, x, y, w, h, r, fill) {
  const { g } = S;
  g.fillStyle = fill; g.strokeStyle = INK; g.lineWidth = 7;
  g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); g.stroke();
}
function dot(S, x, y, r) { const { g } = S; g.fillStyle = INK; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); }
function sweat(S, x, y, k) {
  const { g } = S; g.globalAlpha = Math.min(1, k * 2);
  g.fillStyle = '#5fc3ff'; g.strokeStyle = INK; g.lineWidth = 5;
  g.beginPath(); g.moveTo(x, y - 30); g.quadraticCurveTo(x + 20, y, x, y + 10); g.quadraticCurveTo(x - 20, y, x, y - 30); g.fill(); g.stroke();
  g.globalAlpha = 1;
}
function anger(S, x, y, k) {
  const { g } = S; g.save(); g.translate(x, y); g.scale(k, k);
  g.strokeStyle = '#e8322b'; g.lineWidth = 9;
  for (let i = 0; i < 4; i++) { g.save(); g.rotate(i * Math.PI / 2); g.beginPath(); g.moveTo(8, -24); g.quadraticCurveTo(8, -8, 24, -8); g.stroke(); g.restore(); }
  g.restore();
}
function glyph(S, ch, x, y, k, col) {
  const { g } = S; g.save(); g.translate(x, y); g.scale(k, k);
  g.font = '800 110px Poppins'; g.textAlign = 'center'; g.lineWidth = 10; g.strokeStyle = INK; g.fillStyle = col;
  g.strokeText(ch, 0, 0); g.fillText(ch, 0, 0); g.restore();
}
function heart(S, x, y, k) {
  const { g } = S; g.save(); g.translate(x, y); g.scale(k, k);
  g.fillStyle = '#ff4d6d'; g.strokeStyle = INK; g.lineWidth = 6;
  g.beginPath(); g.moveTo(0, 18); g.bezierCurveTo(-46, -12, -20, -48, 0, -22); g.bezierCurveTo(20, -48, 46, -12, 0, 18); g.fill(); g.stroke();
  g.restore();
}
function notes(S, x, y, k, t) {
  const { g } = S; g.save(); g.globalAlpha = Math.min(1, k);
  for (let i = 0; i < 2; i++) {
    const ph = (t * 0.8 + i * 0.5) % 1;
    g.save(); g.translate(x + 30 + i * 40 + Math.sin(ph * 6) * 8, y - ph * 140); g.globalAlpha = Math.min(1, k) * (1 - ph);
    g.font = '800 64px Poppins'; g.fillStyle = INK; g.fillText(i ? '\u266B' : '\u266A', 0, 0); g.restore();
  }
  g.restore();
}
function puffs(S, x, y, k, t) {
  const { g } = S; g.save();
  for (let i = 0; i < 3; i++) {
    const ph = (t * 1.6 + i / 3) % 1;
    g.globalAlpha = Math.min(1, k) * (1 - ph); g.fillStyle = '#d8d8dc'; g.strokeStyle = INK; g.lineWidth = 4;
    g.beginPath(); g.arc(x + ph * 90, y - ph * 40 + i * 6, 14 + ph * 22, 0, Math.PI * 2); g.fill(); g.stroke();
  }
  g.restore();
}
