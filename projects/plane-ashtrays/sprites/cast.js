// The cast: one wardrobe per role. Space is 512x768, head centre (256,196), body from y=300 to `low`.
// Each entry: { low, w (half body width), back(S), body(S), hair(S), hat(S), extra(S) }.
import { INK, part, path, ell, rr, line, curve, fold, contact, tex, button } from './paint.js';

const CX = 256;
export function torso(low, w) {     // egg-shaped body: narrow shoulders, wide bottom
  const t = 296, m = (t + low) / 2;
  return path((p) => {
    p.moveTo(CX - w * 0.50, t);
    p.bezierCurveTo(CX - w * 0.86, t + 40, CX - w * 1.12, m + 6, CX - w * 1.04, low - 52);
    p.bezierCurveTo(CX - w * 1.0, low - 6, CX - w * 0.6, low, CX, low);
    p.bezierCurveTo(CX + w * 0.6, low, CX + w * 1.0, low - 6, CX + w * 1.04, low - 52);
    p.bezierCurveTo(CX + w * 1.12, m + 6, CX + w * 0.86, t + 40, CX + w * 0.50, t);
    p.closePath();
  });
}
const chin = (g, S) => contact(g, S, ell(CX - S.lx * 8, 306, 88, 27), 0.62, 9);
const wrinkles = (low, w) => (g) => {
  fold(g, [CX - w, low - 88], [CX - w * 0.6, low - 74], [CX - w * 0.3, low - 82]); fold(g, [CX + w, low - 72], [CX + w * 0.65, low - 56], [CX + w * 0.35, low - 66]);
  fold(g, [CX - w * 0.95, 376], [CX - w * 0.7, 394], [CX - w * 0.45, 388], 7); fold(g, [CX + w * 0.95, 384], [CX + w * 0.7, 402], [CX + w * 0.45, 394], 7);
};
const poly = (pts) => path((p) => { pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y))); p.closePath(); });
const tw = (S, k = 1) => S.turn * 9 * k;     // details slide with the body's turn: cheap 3/4 view

function shirtV(S, col, depth = 58, half = 27) {
  const x = CX + tw(S); part(S, poly([[x - half, 296], [x, 296 + depth], [x + half, 296]]), { fill: col, lw: 5, soft: 8, rim: 0.3, inner: chin });
}
function lapels(S, col, x, bottom, w = 34) {
  for (const s of [-1, 1]) part(S, poly([[x + s * 20, 297], [x + s * (w + 6), 306], [x + s * (w + 9), 352], [x + s * (w - 6), 362], [x + s * 2, bottom]]), { fill: col, lw: 5, soft: 9, rim: 0.5, inner: chin });
}
function tie(S, col, len = 116, stripe) {
  const x = CX + tw(S);
  part(S, poly([[x - 9, 312], [x + 9, 312], [x + 16, 312 + len - 18], [x, 312 + len], [x - 16, 312 + len - 18]]), { fill: col, lw: 5, soft: 7, rim: 0.7, inner: (g) => { if (stripe) { g.strokeStyle = stripe; g.lineWidth = 5; for (let y = 300; y < 460; y += 19) { g.beginPath(); g.moveTo(x - 20, y + 14); g.lineTo(x + 20, y - 4); g.stroke(); } } } });
  part(S, poly([[x - 12, 303], [x + 12, 303], [x + 8, 324], [x - 8, 324]]), { fill: col, lw: 5, soft: 6, rim: 0.4 });
}
function hairCap(S, col, fringe, o = {}) {       // hair hugging the skull, with a drawn fringe
  const { hx, hy, R } = S, d = S.turn * 7;
  part(S, path((p) => {
    p.moveTo(hx - R - 5, hy + (o.side ?? 6));
    p.bezierCurveTo(hx - R - 14, hy - 74, hx - 72, hy - R - (o.top ?? 14), hx, hy - R - (o.top ?? 14));
    p.bezierCurveTo(hx + 72, hy - R - (o.top ?? 14), hx + R + 14, hy - 74, hx + R + 5, hy + (o.side ?? 6));
    fringe.forEach(([x, y]) => p.lineTo(hx + d + x, hy + y)); p.closePath();
  }), { fill: col, lw: 8, soft: 15, rim: 0.7, gloss: 0.16, inner: (g) => {
    g.strokeStyle = 'rgba(255,255,255,.20)'; g.lineWidth = 3; for (let k = -4; k <= 4; k++) { g.beginPath(); g.moveTo(hx + k * 9, hy - R - 12); g.quadraticCurveTo(hx + k * 24, hy - 84, hx + k * 25, hy - 30); g.stroke(); }
    g.strokeStyle = 'rgba(20,5,20,.25)'; for (let k = -4; k <= 4; k++) { g.beginPath(); g.moveTo(hx + 5 + k * 9, hy - R - 12); g.quadraticCurveTo(hx + 7 + k * 24, hy - 84, hx + 6 + k * 25, hy - 30); g.stroke(); }
  } });
}
export function hatShade(S, y, h = 26) {         // shadow a hat or fringe drops on the forehead
  const { g, hx, hy, R } = S; g.save(); g.clip(S.headPath);
  contact(g, S, path((p) => { p.moveTo(hx - R - 20, y - 30); p.lineTo(hx + R + 20, y - 30); p.lineTo(hx + R + 20, y + h * 0.6); p.quadraticCurveTo(hx, y + h * 1.4, hx - R - 20, y + h * 0.6); p.closePath(); }), 0.55, 7); g.restore();
  void hy;
}
function glasses(S, r = 30, col = '#4a3a46', w = 6) {
  const { g, hx, hy } = S, d = S.fx;
  for (const s of [-1, 1]) {
    const x = hx + d + s * 39, y = hy + S.fy + 4;
    g.save(); g.fillStyle = 'rgba(190,225,255,.20)'; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    g.strokeStyle = INK; g.lineWidth = w + 3; g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke();
    g.strokeStyle = col; g.lineWidth = w - 1.5; g.stroke();
    g.strokeStyle = 'rgba(255,255,255,.75)'; g.lineWidth = 4; g.beginPath(); g.moveTo(x - 14, y - 6); g.lineTo(x - 5, y - 17); g.stroke(); g.restore();
    line(S, [[x + s * r, y - 4], [hx + s * (S.R - 2), y - 12]], 6);
  }
  curve(S, [hx + d - 10, hy + S.fy + 2], [hx + d, hy + S.fy - 7], [hx + d + 10, hy + S.fy + 2], 7);
}
function bun(S, x, y, r, col) {
  part(S, ell(x, y, r, r * 0.92), { fill: col, lw: 8, soft: 12, rim: 0.7, inner: (g) => { g.strokeStyle = 'rgba(255,255,255,.22)'; g.lineWidth = 3; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(x, y, r * (0.25 + k * 0.2), 0.6 + k, 3.6 + k); g.stroke(); } } });
}
function moustache(S, col, w = 30) {
  const x = S.hx + S.fx, y = S.hy + S.fy + 39;
  part(S, path((p) => { p.moveTo(x, y - 7); p.bezierCurveTo(x + 13, y - 17, x + w, y - 9, x + w + 9, y + 7); p.bezierCurveTo(x + w * 0.6, y + 12, x + 12, y + 12, x, y + 4); p.bezierCurveTo(x - 12, y + 12, x - w * 0.6, y + 12, x - w - 9, y + 7); p.bezierCurveTo(x - w, y - 9, x - 13, y - 17, x, y - 7); p.closePath(); }), { fill: col, lw: 5, soft: 6, rim: 0.5 });
}

export const CAST = {
  // Hank: off-duty builder. Scuffed yellow hard hat, stubble, flannel under denim overalls, neck pillow, backpack.
  hank: {
    low: 556, w: 72,
    back(S) {
      part(S, rr(CX - S.lx * 40 - 48, 326, 118, 176, 32), { fill: '#e2702a', tex: tex.check('#7a2d08', 9), lw: 9 });
      part(S, rr(CX - S.lx * 58 - 30, 420, 74, 66, 14), { fill: '#c75a1c', lw: 6, soft: 10 });
    },
    body(S) {
      const p = torso(this.low, this.w), x = CX + tw(S);
      part(S, p, { fill: '#c8432f', tex: tex.plaid('#4a1220', '#ffd9a0'), inner: (g) => {
        // overalls painted inside the body so the outline stays one clean shape
        const bib = path((q) => { q.moveTo(x - 42, 398); q.quadraticCurveTo(x, 390, x + 42, 398); q.lineTo(x + 47, 448); q.quadraticCurveTo(x + 66, 460, CX + 96, 462); q.lineTo(CX + 96, 600); q.lineTo(CX - 96, 600); q.lineTo(CX - 96, 462); q.quadraticCurveTo(x - 66, 460, x - 47, 448); q.closePath(); });
        for (const s of [-1, 1]) { const st = poly([[x + s * 28, 402], [x + s * 45, 402], [CX + s * 53, 290], [CX + s * 34, 290]]); g.fillStyle = '#3c69b3'; g.fill(st); g.strokeStyle = INK; g.lineWidth = 6; g.stroke(st); }
        g.save(); g.clip(bib); g.fillStyle = '#3f70bd'; g.fillRect(100, 380, 320, 260); tex.denim(g);
        g.globalAlpha = 0.28; g.filter = 'blur(12px)'; g.fillStyle = '#dcecff'; g.beginPath(); g.ellipse(CX + S.lx * 30, 512, 30, 24, 0, 0, 7); g.fill(); g.restore();
        g.strokeStyle = INK; g.lineWidth = 7; g.stroke(bib);
        g.strokeStyle = '#f1cd86'; g.lineWidth = 2.6; g.setLineDash([8, 6]);
        g.beginPath(); g.moveTo(x - 34, 406); g.quadraticCurveTo(x, 399, x + 34, 406); g.stroke();
        g.beginPath(); g.moveTo(CX, 470); g.lineTo(CX, 560); g.stroke(); g.setLineDash([]);
        chin(g, S); wrinkles(556, 72)(g);
      } });
      part(S, rr(x - 24, 416, 48, 42, 8), { fill: '#3866ad', lw: 5, soft: 9, inner: (g) => { g.strokeStyle = '#f1cd86'; g.lineWidth = 2.4; g.setLineDash([6, 5]); g.strokeRect(x - 18, 426, 36, 26); } });
      part(S, rr(x + 6, 404, 9, 28, 3), { fill: '#f0bb3a', lw: 4, soft: 4, grain: 0 });    // carpenter's pencil
      button(S, x - 37, 406, 8); button(S, x + 37, 406, 8);
    },
    front(S) {   // neck pillow
      part(S, path((p) => { p.moveTo(CX - 82, 274); p.bezierCurveTo(CX - 104, 322, CX - 72, 358, CX - 34, 350); p.quadraticCurveTo(CX - 14, 344, CX - 13, 326); p.quadraticCurveTo(CX, 332, CX + 13, 326); p.quadraticCurveTo(CX + 14, 344, CX + 34, 350); p.bezierCurveTo(CX + 72, 358, CX + 104, 322, CX + 82, 274); p.quadraticCurveTo(CX, 324, CX - 82, 274); p.closePath(); }),
        { fill: '#2aa79c', lw: 8, soft: 14, inner: (g) => { contact(g, S, ell(CX, 292, 88, 22), 0.6, 8); g.strokeStyle = '#c9fff6'; g.lineWidth = 2.4; g.setLineDash([6, 6]); g.beginPath(); g.moveTo(CX - 82, 306); g.quadraticCurveTo(CX - 60, 342, CX - 24, 336); g.moveTo(CX + 82, 306); g.quadraticCurveTo(CX + 60, 342, CX + 24, 336); g.stroke(); } });
    },
    hair(S) { hairCap(S, '#4b2c1c', [[104, -26], [84, -40], [40, -52], [0, -50], [-44, -54], [-86, -38], [-104, -26]], { side: 14 }); },
    face(S) {    // stubble and an ear-side sideburn
      const { g, hx, hy, R } = S; g.save(); g.clip(S.headPath); g.fillStyle = '#6d5a68';
      for (let i = 0; i < 120; i++) { const a = 0.35 + (i / 120) * 2.45, rr2 = R * (0.70 + ((i * 37) % 23) / 23 * 0.26); g.globalAlpha = 0.33; g.beginPath(); g.arc(hx + Math.cos(a) * rr2, hy + Math.sin(a) * rr2, 1.7, 0, 7); g.fill(); } g.restore();
    },
    hat(S) {
      const { hx, hy, R } = S, y = hy - 58, d = S.turn * 16; hatShade(S, y + 10);
      part(S, path((p) => { p.moveTo(hx - R + 1, y); p.bezierCurveTo(hx - R + 2, y - 74, hx - 56, y - 104, hx, y - 104); p.bezierCurveTo(hx + 56, y - 104, hx + R - 2, y - 74, hx + R - 1, y); p.quadraticCurveTo(hx, y + 18, hx - R + 1, y); p.closePath(); }), { fill: '#f2b51f', lw: 10, soft: 20, gloss: 0.38, inner: (g) => {
        g.strokeStyle = 'rgba(120,70,0,.75)'; g.lineWidth = 4; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(hx + d + s * 27, y + 14); g.quadraticCurveTo(hx + d + s * 31, y - 62, hx + d * 0.6 + s * 13, y - 104); g.stroke(); }
        g.fillStyle = 'rgba(255,238,160,.5)'; g.beginPath(); g.moveTo(hx + d - 24, y + 14); g.quadraticCurveTo(hx + d - 27, y - 60, hx + d * 0.6 - 10, y - 104); g.lineTo(hx + d * 0.6 + 10, y - 104); g.quadraticCurveTo(hx + d + 27, y - 60, hx + d + 24, y + 14); g.fill();
        g.strokeStyle = 'rgba(110,60,10,.5)'; g.lineWidth = 3; for (const [a, b, c, e] of [[-78, -30, -62, -38], [-74, -22, -64, -25], [66, -52, 78, -42], [58, -18, 74, -22]]) { g.beginPath(); g.moveTo(hx + a, y + b); g.lineTo(hx + c, y + e); g.stroke(); }
      } });
      part(S, rr(hx + d + 38, y - 48, 34, 25, 5), { fill: '#e6503a', lw: 4, soft: 5, grain: 0, inner: (g) => { g.fillStyle = '#fff'; g.fillRect(hx + d + 43, y - 39, 24, 5); g.fillRect(hx + d + 43, y - 31, 16, 4); } });
      part(S, path((p) => { p.moveTo(hx - R - 16, y + 3); p.quadraticCurveTo(hx, y - 14, hx + R + 16, y + 3); p.quadraticCurveTo(hx + R + 24, y + 15, hx + R + 8, y + 18); p.quadraticCurveTo(hx + d, y + 36, hx - R - 8, y + 18); p.quadraticCurveTo(hx - R - 24, y + 15, hx - R - 16, y + 3); p.closePath(); }), { fill: '#e3a013', lw: 9, soft: 9, gloss: 0.2 });
    },
  },

  // Dot: quiet engineer. Messy bun with a pencil in it, round glasses, mustard cardigan, lanyard and pocket pens.
  dot: {
    low: 566, w: 62,
    back(S) { bun(S, S.hx + 66, S.hy - 112, 42, '#6a3a22'); line(S, [[S.hx + 28, S.hy - 150], [S.hx + 112, S.hy - 86]], 13); line(S, [[S.hx + 30, S.hy - 149], [S.hx + 106, S.hy - 91]], 7, '#f0bb3a'); line(S, [[S.hx + 28, S.hy - 150], [S.hx + 34, S.hy - 146]], 7, '#f3a7a0'); },
    body(S) {
      const x = CX + tw(S);
      part(S, torso(this.low, this.w), { fill: '#d99a2b', tex: tex.knit(11, 0.32), inner: (g) => {
        const v = poly([[x - 28, 290], [x - 14, 440], [x - 11, 580], [x + 11, 580], [x + 14, 440], [x + 28, 290]]); g.fillStyle = '#f4f1ff'; g.fill(v); g.save(); g.clip(v); tex.check('#7d84c8', 12)(g); g.restore(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke(v);
        g.fillStyle = 'rgba(90,45,0,.35)'; g.fillRect(150, 538, 220, 40); chin(g, S); wrinkles(566, 62)(g);
      } });
      for (const y of [402, 442, 482, 522]) button(S, x + 22, y, 5.5, '#7a4a21');
      for (const s of [-1, 1]) part(S, poly([[x, 316], [x + s * 26, 298], [x + s * 33, 322], [x + s * 12, 338]]), { fill: '#ffffff', lw: 5, soft: 6, rim: 0.2 });
      line(S, [[x - 21, 312], [x - 2, 420]], 6, '#2a6fc9'); line(S, [[x + 21, 312], [x + 2, 420]], 6, '#2a6fc9');
      part(S, rr(x - 17, 418, 34, 46, 5), { fill: '#ffffff', lw: 5, soft: 6, grain: 0, inner: (g) => { g.fillStyle = '#2a6fc9'; g.fillRect(x - 17, 418, 34, 12); g.fillStyle = '#d8c3b0'; g.fillRect(x - 11, 434, 13, 15); g.fillStyle = '#8a8fa6'; g.fillRect(x + 4, 436, 9, 3); g.fillRect(x + 4, 443, 9, 3); g.fillRect(x - 11, 454, 22, 3); } });
      for (const [k, c] of [[0, '#d23b3b'], [9, '#2a6fc9']]) part(S, rr(CX - 48 + k, 384, 6, 26, 2), { fill: c, lw: 3, soft: 3, grain: 0 });
      line(S, [[CX - 53, 408], [CX - 30, 410]], 5);
    },
    hair(S) { hairCap(S, '#6a3a22', [[108, 16], [90, -28], [40, -66], [6, -72], [-30, -46], [-78, -30], [-96, -6], [-106, 22]], { side: 26 }); curve(S, [S.hx + 96, S.hy + 6], [S.hx + 116, S.hy + 44], [S.hx + 98, S.hy + 66], 7, '#4b2716'); },
    face(S) { freckles(S); blush(S, 0.35); },
    extra(S) { glasses(S, 31, '#c0562c', 7); },
  },

  // Cabin crew: tailored navy jacket, wings pin, silk scarf, pillbox hat on a sleek bun.
  attendant: {
    low: 560, w: 60,
    back(S) { bun(S, S.hx - S.lx * 84, S.hy - 52, 38, '#3a2018'); },
    body(S) {
      const x = CX + tw(S), n = '#24407f';
      part(S, torso(this.low, this.w), { fill: n, tex: tex.pin('#9db8ff', 16), inner: (g) => { g.fillStyle = '#1a2f63'; g.fillRect(150, 498, 220, 80); g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(150, 498); g.quadraticCurveTo(CX, 510, 370, 498); g.stroke(); g.strokeStyle = '#d9b04a'; g.lineWidth = 3; g.beginPath(); g.moveTo(150, 491); g.quadraticCurveTo(CX, 503, 370, 491); g.stroke(); chin(g, S); wrinkles(560, 60)(g); } });
      shirtV(S, '#ffffff', 66, 26); lapels(S, '#2c4c94', x, 372, 30); line(S, [[x, 372], [x, 496]], 6);
      for (const y of [400, 434, 468]) { button(S, x - 15, y, 6); button(S, x + 15, y, 6); }
      part(S, path((p) => { p.moveTo(CX - 48, 296); p.quadraticCurveTo(CX, 330, CX + 48, 296); p.quadraticCurveTo(CX + 50, 322, x + 14, 334); p.lineTo(x + 40, 376); p.lineTo(x + 14, 372); p.lineTo(x, 338); p.lineTo(x - 8, 334); p.quadraticCurveTo(CX - 52, 322, CX - 48, 296); p.closePath(); }), { fill: '#d8313f', lw: 7, soft: 9, inner: (g) => { g.strokeStyle = '#ffd9a0'; g.lineWidth = 3; g.beginPath(); g.moveTo(CX - 40, 310); g.quadraticCurveTo(CX, 338, CX + 40, 310); g.stroke(); } });
      part(S, path((p) => { const a = CX - 38, b = 392; p.moveTo(a - 17, b - 5); p.quadraticCurveTo(a, b - 1, a + 17, b - 5); p.quadraticCurveTo(a + 8, b + 7, a, b + 6); p.quadraticCurveTo(a - 8, b + 7, a - 17, b - 5); }), { fill: '#f0c65a', lw: 3.5, soft: 3, grain: 0 });
    },
    hair(S) { hairCap(S, '#3a2018', [[106, 8], [86, -34], [44, -64], [-8, -68], [-60, -52], [-94, -18], [-106, 10]], { side: 18 }); },
    face(S) { blush(S, 0.5); lashes(S); },
    hat(S) {
      const { hx, hy, R } = S, y = hy - R + 4, d = S.turn * 14; hatShade(S, hy - 64, 14);
      part(S, path((p) => { p.moveTo(hx - 66, y + 12); p.lineTo(hx - 56, y - 40); p.quadraticCurveTo(hx, y - 58, hx + 56, y - 40); p.lineTo(hx + 66, y + 12); p.quadraticCurveTo(hx, y + 30, hx - 66, y + 12); p.closePath(); }), { fill: '#24407f', lw: 9, soft: 14, inner: (g) => { g.strokeStyle = '#e4b84e'; g.lineWidth = 6; g.beginPath(); g.moveTo(hx - 66, y + 1); g.quadraticCurveTo(hx, y + 19, hx + 66, y + 1); g.stroke(); } });
      button(S, hx + d, y - 16, 10);
    },
  },

  // Chief engineer: silver hair and moustache, tweed waistcoat, rolled shirt, watch chain.
  eng1: {
    low: 556, w: 74,
    body(S) {
      const x = CX + tw(S);
      part(S, torso(this.low, this.w), { fill: '#f3efe6', tex: tex.pin('#5b78b8', 13), inner: (g) => { const v = poly([[CX - 60, 290], [x - 32, 290], [x, 424], [x + 32, 290], [CX + 60, 290], [CX + 110, 600], [CX - 110, 600]]); g.save(); g.clip(v); g.fillStyle = '#7a5638'; g.fillRect(100, 280, 320, 320); tex.check('#2e1a10', 9)(g); g.restore(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke(v); chin(g, S); wrinkles(556, 74)(g); } });
      tie(S, '#8f2436', 104, '#e8b84a'); for (const y of [444, 476, 508]) button(S, x, y, 6.5, '#d2a24c');
      curve(S, [x, 476], [x + 24, 508], [x + 48, 478], 7); curve(S, [x, 476], [x + 24, 508], [x + 48, 478], 3.5, '#f0c65a');
    },
    hair(S) { hairCap(S, '#c9ccd6', [[106, 18], [92, -30], [62, -58], [18, -70], [-34, -58], [-76, -40], [-94, -16], [-106, 18]], { side: 26 }); },
    face(S) { moustache(S, '#dfe1e8', 30); },
  },
  // Rules guy: bald, square spectacles, crisp blue shirt, clipboard energy.
  eng2: {
    low: 566, w: 66,
    body(S) {
      const x = CX + tw(S);
      part(S, torso(this.low, this.w), { fill: '#79aede', tex: tex.check('#24508c', 14), inner: (g) => { g.fillStyle = '#2f3444'; g.fillRect(140, 512, 240, 90); g.fillStyle = '#5a3520'; g.fillRect(140, 502, 240, 18); g.strokeStyle = INK; g.lineWidth = 5; g.strokeRect(140, 502, 240, 18); g.lineWidth = 4; g.beginPath(); g.moveTo(x, 330); g.lineTo(x, 500); g.stroke(); chin(g, S); wrinkles(520, 66)(g); } });
      part(S, rr(x - 12, 500, 24, 22, 4), { fill: '#e4b84e', lw: 5, soft: 5, grain: 0 }); tie(S, '#1f2f5a', 132, '#7fc2ff');
      for (const s of [-1, 1]) part(S, poly([[x, 314], [x + s * 30, 296], [x + s * 38, 322], [x + s * 14, 340]]), { fill: '#a9cff0', lw: 5, soft: 6, rim: 0.3 });
    },
    hair(S) { for (const s of [-1, 1]) part(S, ell(S.hx + s * (S.R - 1), S.hy - 6, 17, 30, s * 0.15), { fill: '#5b3b2a', lw: 7, soft: 7 }); },
    face(S) { const { g } = S; g.save(); g.clip(S.headPath); g.filter = 'blur(6px)'; g.globalAlpha = 0.9; g.fillStyle = '#fff'; g.beginPath(); g.ellipse(S.hx + S.lx * 38, S.hy - 78, 25, 11, S.lx * 0.5, 0, 7); g.fill(); g.restore(); },
    extra(S) { glasses(S, 29, '#2c2c38', 7); },
  },
  // Project manager: big curls, teal blazer over a coral blouse, chunky necklace.
  eng3: {
    low: 560, w: 62,
    back(S) { const { hx, hy } = S; for (let k = 0; k < 11; k++) { const a = Math.PI * (0.88 + k * 0.124); part(S, ell(hx + Math.cos(a) * 110, hy + 14 + Math.sin(a) * 112, 38, 37), { fill: '#7d2f24', lw: 8, soft: 11, rim: 0.7 }); } },
    body(S) {
      const x = CX + tw(S);
      part(S, torso(this.low, this.w), { fill: '#1f8f8a', tex: tex.pin('#bdfff4', 18), inner: (g) => { chin(g, S); wrinkles(560, 62)(g); } });
      shirtV(S, '#ff8a70', 104, 32); lapels(S, '#27a49e', x, 408, 34); line(S, [[x, 408], [x, 556]], 6); button(S, x + 12, 430, 7); button(S, x + 12, 470, 7);
      for (let k = -3; k <= 3; k++) button(S, x + k * 10, 330 - Math.abs(k) * 7, 6.5, k % 2 ? '#ffd24a' : '#f3f3ff');
    },
    hair(S) { hairCap(S, '#7d2f24', [[106, 4], [92, -30], [62, -44], [34, -66], [2, -56], [-34, -68], [-66, -44], [-94, -28], [-106, 4]], { side: 12, top: 20 }); },
    face(S) { blush(S, 0.4); lashes(S); },
  },

  // Passengers -----------------------------------------------------------------
  p1: { // businessman, loosened tie
    low: 556, w: 70,
    body(S) { const x = CX + tw(S); part(S, torso(556, 70), { fill: '#4b5166', tex: tex.pin('#cfd6f2', 13), inner: (g) => { chin(g, S); wrinkles(556, 70)(g); } }); shirtV(S, '#fff', 96, 30); tie(S, '#c4542e', 86, '#ffd9a0'); lapels(S, '#5a617a', x, 404, 34); line(S, [[x, 404], [x, 552]], 6); button(S, x + 10, 432, 7, '#1f2230'); part(S, poly([[CX - 52, 382], [CX - 26, 378], [CX - 30, 396], [CX - 50, 398]]), { fill: '#ffd9a0', lw: 4, soft: 4 }); },
    hair(S) { hairCap(S, '#2b2027', [[104, 10], [90, -36], [56, -62], [-20, -78], [-70, -48], [-96, -20], [-104, 10]], { side: 20 }); }, face(S) { moustache(S, '#2b2027', 24); },
  },
  p2: { // grandmother, silver curls, lilac shawl, pearls
    low: 556, w: 74,
    back(S) { const { hx, hy } = S; for (let k = 0; k < 9; k++) { const a = Math.PI * (0.98 + k * 0.13); part(S, ell(hx + Math.cos(a) * 102, hy - 4 + Math.sin(a) * 104, 33, 32), { fill: '#d9d5e4', lw: 8, soft: 10 }); } },
    body(S) { const x = CX + tw(S); part(S, torso(556, 74), { fill: '#6c4a8e', tex: tex.flowers(['#ffb0c8', '#ffe08a']), inner: chin }); part(S, path((p) => { p.moveTo(CX - 46, 294); p.bezierCurveTo(CX - 96, 330, CX - 92, 440, CX - 74, 470); p.quadraticCurveTo(CX - 30, 440, x, 416); p.quadraticCurveTo(CX + 30, 440, CX + 74, 470); p.bezierCurveTo(CX + 92, 440, CX + 96, 330, CX + 46, 294); p.quadraticCurveTo(x, 356, CX - 46, 294); p.closePath(); }), { fill: '#b99be0', tex: tex.knit(13, 0.36), lw: 8, soft: 14, inner: chin }); button(S, x, 412, 11, '#f0c65a'); for (let k = -4; k <= 4; k++) button(S, x + k * 9, 334 - k * k * 1.4, 5.5, '#fffaf0'); },
    hair(S) { hairCap(S, '#d9d5e4', [[102, -4], [80, -38], [50, -46], [24, -64], [-6, -50], [-36, -64], [-66, -44], [-88, -30], [-102, -4]], { side: 8, top: 18 }); }, face(S) { blush(S, 0.7); }, extra(S) { glasses(S, 27, '#d9a441', 5); },
  },
  p3: { // tourist, straw hat, loud shirt, camera
    low: 556, w: 72,
    body(S) { const x = CX + tw(S); part(S, torso(556, 72), { fill: '#1e8fc4', tex: tex.flowers(['#ff6f61', '#fff1c9', '#ffb03a']), inner: (g) => { g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.moveTo(x, 330); g.lineTo(x, 560); g.stroke(); chin(g, S); wrinkles(556, 72)(g); } }); line(S, [[CX - 40, 300], [x - 20, 440]], 9); line(S, [[CX + 40, 300], [x + 20, 440]], 9); part(S, rr(x - 36, 430, 72, 48, 9), { fill: '#3a3a46', lw: 7, soft: 9 }); part(S, ell(x, 455, 19, 19), { fill: '#7f8db0', lw: 6, soft: 7, gloss: 0.4 }); part(S, ell(x, 455, 9, 9), { fill: '#1c2440', lw: 4, soft: 3 }); button(S, x + 27, 440, 4, '#ff5a4a'); },
    hair(S) { hairCap(S, '#c98a3a', [[104, 8], [88, -28], [50, -40], [0, -46], [-50, -40], [-88, -28], [-104, 8]], { side: 18 }); }, face(S) { blush(S, 0.8); },
    hat(S) { const { hx, hy, R } = S, y = hy - 60; hatShade(S, y + 6); const straw = (g) => { g.strokeStyle = 'rgba(120,70,10,.45)'; g.lineWidth = 2; for (let k = -20; k < 20; k++) { g.beginPath(); g.moveTo(hx + k * 14, y - 110); g.lineTo(hx + k * 14 + 70, y + 50); g.moveTo(hx + k * 14 + 70, y - 110); g.lineTo(hx + k * 14, y + 50); g.stroke(); } };
      part(S, path((p) => { p.moveTo(hx - 78, y); p.bezierCurveTo(hx - 80, y - 84, hx - 40, y - 92, hx, y - 88); p.bezierCurveTo(hx + 40, y - 92, hx + 80, y - 84, hx + 78, y); p.closePath(); }), { fill: '#e8c063', lw: 9, inner: (g) => { straw(g); g.fillStyle = '#c23b45'; g.fillRect(hx - 90, y - 28, 180, 26); g.strokeStyle = INK; g.lineWidth = 5; g.strokeRect(hx - 90, y - 28, 180, 34); } });
      part(S, path((p) => { p.moveTo(hx - R - 40, y + 8); p.quadraticCurveTo(hx, y - 26, hx + R + 40, y + 8); p.quadraticCurveTo(hx, y + 40, hx - R - 40, y + 8); p.closePath(); }), { fill: '#eccb74', lw: 9, soft: 10, inner: straw }); },
  },
  p4: { // teenager, headphones over a hoodie
    low: 556, w: 68,
    back(S) { part(S, path((p) => { p.moveTo(CX - 74, 318); p.bezierCurveTo(CX - 118, 240, CX + 118, 240, CX + 74, 318); p.closePath(); }), { fill: '#5b43a8', lw: 9 }); },
    body(S) { const x = CX + tw(S); part(S, torso(556, 68), { fill: '#7357cf', inner: (g) => { const k = path((q) => { q.moveTo(x - 38, 462); q.lineTo(x + 38, 462); q.lineTo(x + 58, 524); q.lineTo(x - 58, 524); q.closePath(); }); g.strokeStyle = INK; g.lineWidth = 6; g.fillStyle = '#6448ba'; g.fill(k); g.stroke(k); g.fillStyle = '#ffe08a'; g.beginPath(); g.moveTo(x + 6, 374); g.lineTo(x - 18, 418); g.lineTo(x - 2, 418); g.lineTo(x - 8, 450); g.lineTo(x + 20, 404); g.lineTo(x + 3, 404); g.closePath(); g.fill(); g.lineWidth = 5; g.stroke(); chin(g, S); wrinkles(556, 68)(g); } }); for (const s of [-1, 1]) { line(S, [[x + s * 15, 322], [x + s * 18, 376]], 8); line(S, [[x + s * 15, 322], [x + s * 18, 374]], 4, '#fff'); } },
    hair(S) { hairCap(S, '#23262f', [[100, 0], [88, -34], [74, -14], [48, -46], [28, -22], [2, -52], [-22, -20], [-46, -46], [-68, -14], [-88, -34], [-102, 0]], { side: 14, top: 18 }); },
    extra(S) { const { g, hx, hy, R } = S; for (const [w, c] of [[24, INK], [13, '#ff6b4a']]) { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.arc(hx, hy - 6, R + 12, Math.PI * 1.06, Math.PI * 1.94); g.stroke(); } for (const s of [-1, 1]) part(S, rr(hx + s * (R + 6) - 17, hy - 30, 34, 62, 15), { fill: '#ff6b4a', lw: 8, soft: 9, gloss: 0.3 }); },
  },
  p5: { // traveller in a chunky green turtleneck with a red bun
    low: 556, w: 64,
    back(S) { bun(S, S.hx, S.hy - 130, 42, '#b4482a'); },
    body(S) { part(S, torso(556, 64), { fill: '#3f8f5c', tex: tex.knit(16, 0.42), inner: (g) => { chin(g, S); wrinkles(556, 64)(g); } }); part(S, rr(CX - 44, 288, 88, 40, 17), { fill: '#4aa56b', tex: tex.knit(9, 0.4), lw: 7, soft: 9, inner: chin }); },
    hair(S) { hairCap(S, '#b4482a', [[106, 12], [84, -36], [40, -70], [0, -80], [-40, -70], [-84, -36], [-106, 12]], { side: 20 }); }, face(S) { freckles(S); blush(S, 0.5); lashes(S); },
  },
  p7: { // consultant: sleek black bob, plum suit, gold hoops
    low: 556, w: 62,
    body(S) { const x = CX + tw(S); part(S, torso(556, 62), { fill: '#7a3b78', tex: tex.pin('#ffd7f4', 17), inner: (g) => { chin(g, S); wrinkles(556, 62)(g); } }); shirtV(S, '#fff4e6', 92, 28); lapels(S, '#8d4a8a', x, 398, 32); line(S, [[x, 398], [x, 552]], 6); button(S, x + 11, 428, 7); },
    back(S) { part(S, path((p) => { const { hx, hy, R } = S; p.moveTo(hx - R - 12, hy - 20); p.quadraticCurveTo(hx - R - 22, hy + 80, hx - R + 6, hy + 92); p.lineTo(hx + R - 6, hy + 92); p.quadraticCurveTo(hx + R + 22, hy + 80, hx + R + 12, hy - 20); p.closePath(); }), { fill: '#1f1b2a', lw: 9, soft: 14, rim: 0.8 }); },
    hair(S) { hairCap(S, '#1f1b2a', [[108, 30], [98, -26], [60, -42], [0, -46], [-60, -42], [-98, -26], [-108, 30]], { side: 44 }); }, face(S) { blush(S, 0.4); lashes(S); }, extra(S) { for (const s of [-1, 1]) button(S, S.hx + s * (S.R + 2), S.hy + 58, 9, '#f0c65a'); },
  },
  p8: { // grandfather: bald crown, white side hair, burgundy cardigan, bow tie
    low: 560, w: 74,
    body(S) { const x = CX + tw(S); part(S, torso(560, 74), { fill: '#8c2f3b', tex: tex.knit(12, 0.36), inner: (g) => { const v = poly([[x - 34, 288], [x, 452], [x + 34, 288]]); g.fillStyle = '#f4efe2'; g.fill(v); g.strokeStyle = INK; g.lineWidth = 6; g.stroke(v); g.beginPath(); g.moveTo(x, 452); g.lineTo(x, 560); g.stroke(); chin(g, S); wrinkles(560, 74)(g); } }); for (const s of [-1, 1]) part(S, poly([[x, 330], [x + s * 30, 314], [x + s * 30, 348]]), { fill: '#e0a83c', lw: 6, soft: 5 }); button(S, x, 331, 7, '#c98a24'); for (const y of [470, 506]) button(S, x + 13, y, 6.5, '#e6d3a8'); },
    hair(S) { for (const s of [-1, 1]) for (const [dy, r] of [[-26, 19], [4, 21], [32, 17]]) part(S, ell(S.hx + s * (S.R + 3), S.hy + dy, r, r), { fill: '#eceaf2', lw: 7, soft: 7 }); }, face(S) { moustache(S, '#eceaf2', 32); }, extra(S) { glasses(S, 27, '#8a6a3a', 5); },
  },
  p9: { // chatty red-lipstick blonde in a polka coral blouse
    low: 556, w: 64,
    back(S) { for (const s of [-1, 1]) for (const [dx, dy, r] of [[96, 34, 36], [92, 78, 34], [104, -8, 32]]) part(S, ell(S.hx + s * dx, S.hy + dy, r, r), { fill: '#e6b450', lw: 8, soft: 11 }); },
    body(S) { part(S, torso(556, 64), { fill: '#ef7a5e', inner: (g) => { g.fillStyle = 'rgba(255,244,226,.92)'; for (let k = 0; k < 40; k++) { g.beginPath(); g.arc(176 + (k % 7) * 27 + (Math.floor(k / 7) % 2) * 13, 330 + Math.floor(k / 7) * 40, 6, 0, 7); g.fill(); } chin(g, S); wrinkles(556, 64)(g); } }); const x = CX + tw(S); for (let k = -3; k <= 3; k++) button(S, x + k * 11, 332 - k * k * 2, 6, '#3fb0a0'); },
    hair(S) { hairCap(S, '#e6b450', [[106, 6], [90, -34], [58, -40], [22, -66], [-24, -50], [-70, -56], [-96, -22], [-106, 6]], { side: 16, top: 20 }); }, face(S) { blush(S, 0.7); lashes(S); },
  },
  p10: { // excited kid: green cap, gap-year energy, dinosaur tee
    low: 540, w: 60,
    body(S) { const x = CX + tw(S); part(S, torso(540, 60), { fill: '#f2c23e', inner: (g) => { g.fillStyle = '#2f8f5a'; g.strokeStyle = INK; g.lineWidth = 5; const d = path((p) => { p.moveTo(x - 38, 470); p.quadraticCurveTo(x - 30, 420, x, 418); p.lineTo(x + 8, 392); p.quadraticCurveTo(x + 40, 384, x + 42, 404); p.lineTo(x + 24, 414); p.quadraticCurveTo(x + 34, 452, x + 22, 472); p.closePath(); }); g.fill(d); g.stroke(d); g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 24, 399, 4, 0, 7); g.fill(); chin(g, S); wrinkles(540, 60)(g); } }); },
    hair(S) { hairCap(S, '#7a4a24', [[106, 14], [92, -14], [60, -34], [20, -28], [-20, -36], [-62, -26], [-94, -12], [-106, 14]], { side: 24 }); }, face(S) { freckles(S); blush(S, 0.8); },
    hat(S) { const { hx, hy, R } = S, y = hy - 52, d = S.turn * 20; hatShade(S, y + 6); part(S, path((p) => { p.moveTo(hx - R - 2, y); p.bezierCurveTo(hx - R, y - 76, hx - 54, y - 92, hx, y - 92); p.bezierCurveTo(hx + 54, y - 92, hx + R, y - 76, hx + R + 2, y); p.closePath(); }), { fill: '#2f8f5a', lw: 9, gloss: 0.2, inner: (g) => { g.strokeStyle = 'rgba(10,40,20,.6)'; g.lineWidth = 4; for (const s of [-1, 0, 1]) { g.beginPath(); g.moveTo(hx + s * 60, y); g.quadraticCurveTo(hx + s * 46, y - 66, hx, y - 92); g.stroke(); } } }); part(S, path((p) => { p.moveTo(hx + d - 74, y + 2); p.quadraticCurveTo(hx + d, y - 16, hx + d + 74, y + 2); p.quadraticCurveTo(hx + d + 64, y + 30, hx + d, y + 32); p.quadraticCurveTo(hx + d - 64, y + 30, hx + d - 74, y + 2); p.closePath(); }), { fill: '#f07a3c', lw: 8, soft: 8 }); button(S, hx, y - 92, 9, '#f07a3c'); },
  },
  p11: { // grumpy biker: bandana, black moustache, leather vest, tattooed-look tee
    low: 556, w: 80,
    body(S) { const x = CX + tw(S); part(S, torso(556, 80), { fill: '#e9e4da', inner: (g) => { for (const s of [-1, 1]) { const v = poly([[x + s * 22, 288], [x + s * 34, 420], [x + s * 26, 580], [CX + s * 130, 580], [CX + s * 130, 288]]); g.fillStyle = '#33303c'; g.fill(v); g.strokeStyle = INK; g.lineWidth = 6; g.stroke(v); g.strokeStyle = '#8f8a9c'; g.lineWidth = 2.4; g.setLineDash([7, 6]); g.beginPath(); g.moveTo(x + s * 30, 300); g.lineTo(x + s * 42, 420); g.lineTo(x + s * 34, 550); g.stroke(); g.setLineDash([]); } chin(g, S); wrinkles(556, 80)(g); } }); for (const s of [-1, 1]) button(S, x + s * 48, 392, 7, '#c9cfda'); },
    hair(S) { hairCap(S, '#c23b3b', [[106, -18], [60, -44], [0, -50], [-60, -44], [-106, -18]], { side: -14, top: 10 }); const { g, hx, hy } = S; g.fillStyle = 'rgba(255,240,220,.9)'; for (const [a, b] of [[-66, -66], [-30, -84], [8, -72], [44, -88], [76, -62]]) { g.beginPath(); g.arc(hx + a, hy + b, 5.5, 0, 7); g.fill(); } }, face(S) { moustache(S, '#26202a', 40); },
  },
  p12: { // off-duty nurse: mint scrubs, ponytail, sleep mask pushed up
    low: 556, w: 62,
    back(S) { part(S, ell(S.hx + 96, S.hy - 60, 34, 58, 0.5), { fill: '#5a3420', lw: 8, soft: 12 }); },
    body(S) { const x = CX + tw(S); part(S, torso(556, 62), { fill: '#7fcdb4', inner: (g) => { g.fillStyle = '#6bb9a1'; const k = rr(x + 8, 384, 38, 42, 5); g.fill(k); g.strokeStyle = INK; g.lineWidth = 5; g.stroke(k); chin(g, S); wrinkles(556, 62)(g); } }); part(S, poly([[x - 28, 296], [x, 348], [x + 28, 296]]), { fill: '#fff', lw: 6, soft: 6, inner: chin }); for (const [k, c] of [[16, '#e0503e'], [26, '#2a6fc9']]) part(S, rr(x + k, 370, 6, 30, 2), { fill: c, lw: 3, soft: 3, grain: 0 }); },
    hair(S) { hairCap(S, '#5a3420', [[106, 6], [88, -38], [44, -64], [0, -70], [-44, -64], [-88, -38], [-106, 6]], { side: 16 }); part(S, rr(S.hx - 78, S.hy - 92, 156, 36, 17), { fill: '#6f5bb8', lw: 7, soft: 8, inner: (g) => { g.strokeStyle = '#fff'; g.lineWidth = 3; for (const s of [-1, 1]) { g.beginPath(); g.arc(S.hx + s * 36, S.hy - 80, 13, 0.3, 2.8); g.stroke(); } } }); }, face(S) { blush(S, 0.5); lashes(S); },
  },
  p6: { // sleepy man in a striped sweater and beanie
    low: 556, w: 74,
    body(S) { part(S, torso(556, 74), { fill: '#f1e7d2', tex: tex.stripes('#c2443c', 22), inner: (g) => { tex.knit(12, 0.22)(g); chin(g, S); wrinkles(556, 74)(g); } }); },
    hair(S) { hairCap(S, '#2b2027', [[104, 20], [96, -20], [50, -34], [-50, -34], [-96, -20], [-104, 20]], { side: 30 }); },
    face(S) { moustache(S, '#3a2a30', 34); blush(S, 0.4); },
    hat(S) { const { hx, hy, R } = S, y = hy - 48; hatShade(S, y + 6); const ribs = (g) => { for (let k = -14; k <= 14; k++) { g.strokeStyle = 'rgba(20,10,40,.45)'; g.lineWidth = 3.5; g.beginPath(); g.moveTo(hx + k * 9, y + 24); g.quadraticCurveTo(hx + k * 8, y - 60, hx + k * 2.4, y - 98); g.stroke(); g.strokeStyle = 'rgba(255,255,255,.28)'; g.lineWidth = 2; g.beginPath(); g.moveTo(hx + k * 9 + 4, y + 24); g.quadraticCurveTo(hx + k * 8 + 4, y - 60, hx + k * 2.4, y - 98); g.stroke(); } };
      part(S, path((p) => { p.moveTo(hx - R - 2, y + 4); p.bezierCurveTo(hx - R, y - 78, hx - 50, y - 98, hx, y - 98); p.bezierCurveTo(hx + 50, y - 98, hx + R, y - 78, hx + R + 2, y + 4); p.closePath(); }), { fill: '#35608f', lw: 9, inner: ribs }); part(S, path((p) => { p.moveTo(hx - R - 8, y - 14); p.quadraticCurveTo(hx, y - 26, hx + R + 8, y - 14); p.lineTo(hx + R + 6, y + 18); p.quadraticCurveTo(hx, y + 10, hx - R - 6, y + 18); p.closePath(); }), { fill: '#457bb3', lw: 9, soft: 9, inner: ribs }); part(S, ell(hx, y - 106, 21, 20), { fill: '#f1e7d2', lw: 7, soft: 7 }); },
  },
};

function blush(S, k) { const { g, hx, hy } = S; g.save(); g.clip(S.headPath); g.filter = 'blur(7px)'; g.globalAlpha = 0.42 * k; g.fillStyle = '#ff6f6a'; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(hx + S.fx + s * 60, hy + S.fy + 34, 20, 12, 0, 0, 7); g.fill(); } g.restore(); }
function freckles(S) { const { g, hx, hy } = S; g.save(); g.fillStyle = '#c9784a'; g.globalAlpha = 0.75; for (const s of [-1, 1]) for (const [a, b] of [[48, 32], [58, 38], [66, 30], [54, 44]]) { g.beginPath(); g.arc(hx + S.fx + s * a, hy + S.fy + b, 2.3, 0, 7); g.fill(); } g.restore(); }
function lashes(S) { for (const s of [-1, 1]) { const x = S.hx + S.fx + s * 39, y = S.hy + S.fy - 6; line(S, [[x + s * 17, y], [x + s * 27, y - 9]], 5); line(S, [[x + s * 19, y + 6], [x + s * 30, y + 1]], 4.5); } }
