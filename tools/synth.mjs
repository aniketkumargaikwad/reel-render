// Shared sound synthesis: wav io, small DSP helpers, cartoon sound effects and a plucked-string voice.
// Everything is deterministic (seeded noise). 48 kHz mono float buffers.
import fs from 'node:fs';
import { mulberry32 } from '../coded-short/src/util.js';

export const SR = 48000;

// ---------- wav io ----------
export function readWav(file) {
  const b = fs.readFileSync(file);
  let o = 12, fmt, data;
  while (o < b.length) {
    const id = b.toString('ascii', o, o + 4), len = b.readUInt32LE(o + 4);
    if (id === 'fmt ') fmt = { ch: b.readUInt16LE(o + 10), sr: b.readUInt32LE(o + 12), bits: b.readUInt16LE(o + 22) };
    if (id === 'data') data = b.subarray(o + 8, o + 8 + len);
    o += 8 + len + (len % 2);
  }
  if (fmt.bits !== 16 || fmt.sr !== SR) throw new Error('expected 16-bit 48 kHz');
  const n = data.length / 2 / fmt.ch, out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = data.readInt16LE(i * 2 * fmt.ch) / 32768;
  return out;
}
export function writeWav(file, L, R) {
  const n = L.length, b = Buffer.alloc(44 + n * 4);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 4, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 4, 28);
  b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n; i++) {
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i])) * 32767), 44 + i * 4);
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i])) * 32767), 46 + i * 4);
  }
  fs.writeFileSync(file, b);
}

// ---------- dsp helpers ----------
export const buf = (sec) => new Float32Array(Math.ceil(sec * SR));
export const noise = (seed) => { const r = mulberry32(seed); return () => r() * 2 - 1; };
/** Band-pass filter whose centre frequency follows f(t) (seconds). */
export function bandpass(x, f, q = 2) {
  const y = new Float32Array(x.length);
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0, b0, b2, a1, a2;
  for (let i = 0; i < x.length; i++) {
    if (i % 32 === 0) {
      const w = 2 * Math.PI * Math.min(f(i / SR), SR * 0.45) / SR, al = Math.sin(w) / (2 * q), a0 = 1 + al;
      b0 = al / a0; b2 = -al / a0; a1 = -2 * Math.cos(w) / a0; a2 = (1 - al) / a0;
    }
    const v = b0 * x[i] + b2 * x2 - a1 * y1 - a2 * y2;
    x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v;
  }
  return y;
}
export function lowpass(x, fc) { const y = new Float32Array(x.length), a = 1 - Math.exp(-2 * Math.PI * fc / SR); let s = 0; for (let i = 0; i < x.length; i++) { s += a * (x[i] - s); y[i] = s; } return y; }
export function partials(sec, list, seed = 1) { // [freq, amp, decay/s]
  const y = buf(sec);
  list.forEach(([f, a, d], k) => { const ph = mulberry32(seed + k)() * 6.28; for (let i = 0; i < y.length; i++) { const t = i / SR; y[i] += a * Math.sin(2 * Math.PI * f * t + ph) * Math.exp(-d * t); } });
  return y;
}
export function sweep(sec, f0, f1, decay, shape = 'exp') {
  const y = buf(sec); let ph = 0;
  for (let i = 0; i < y.length; i++) {
    const k = i / y.length, f = shape === 'exp' ? f0 * Math.pow(f1 / f0, k) : f0 + (f1 - f0) * k;
    ph += 2 * Math.PI * f / SR; y[i] = Math.sin(ph) * Math.exp(-decay * i / SR);
  }
  return y;
}
export function env(y, attack = 0.005) { const a = attack * SR; for (let i = 0; i < Math.min(a, y.length); i++) y[i] *= i / a; return y; }
export function add(dst, src, at, gain = 1) { const o = Math.round(at * SR); for (let i = 0; i < src.length; i++) if (o + i >= 0 && o + i < dst.length) dst[o + i] += src[i] * gain; }
export function norm(y, peak = 0.9) { let m = 0; for (const v of y) m = Math.max(m, Math.abs(v)); if (m) for (let i = 0; i < y.length; i++) y[i] *= peak / m; return y; }

// ---------- effects ----------
export const FX = {
  whoosh(s) { const n = noise(s), x = buf(0.38).map(n); const y = bandpass(x, (t) => 500 + 5000 * t, 1.2); for (let i = 0; i < y.length; i++) y[i] *= Math.sin(Math.PI * i / y.length) ** 2; return norm(y, 0.7); },
  clank(s) { const y = partials(0.8, [[523, 1, 6], [1371, 0.7, 9], [2213, 0.5, 12], [3170, 0.35, 15], [4230, 0.2, 18]], s); const n = noise(s); for (let i = 0; i < 300; i++) y[i] += n() * (1 - i / 300); return norm(env(y, 0.001), 0.85); },
  clunk(s) { const y = partials(0.4, [[180, 1, 14], [420, 0.6, 18], [910, 0.35, 24]], s); const n = noise(s), lp = lowpass(buf(0.4).map(n), 600); for (let i = 0; i < y.length; i++) y[i] += lp[i] * 3 * Math.exp(-30 * i / SR); return norm(env(y, 0.001), 0.85); },
  thud(s) { const y = sweep(0.35, 95, 40, 11); const n = noise(s), lp = lowpass(buf(0.35).map(n), 250); for (let i = 0; i < y.length; i++) y[i] += lp[i] * 4 * Math.exp(-25 * i / SR); return norm(env(y, 0.002), 0.95); },
  pop() { return norm(env(sweep(0.09, 480, 1500, 40), 0.002), 0.7); },
  tink(s) { return norm(env(partials(0.18, [[2093, 1, 30], [3400, 0.6, 40], [5200, 0.3, 55]], s), 0.0005), 0.6); },
  ding(s) { return norm(env(partials(0.9, [[1568, 1, 5], [2350, 0.5, 7], [3136, 0.3, 9]], s), 0.002), 0.55); },
  bonk() { const y = sweep(0.2, 560, 170, 14); const h = sweep(0.2, 1120, 340, 20); for (let i = 0; i < y.length; i++) y[i] += 0.35 * h[i]; return norm(env(y, 0.001), 0.85); },
  boing() { const y = buf(0.55); let ph = 0; for (let i = 0; i < y.length; i++) { const t = i / SR; const f = (170 + 140 * t / 0.55) * (1 + 0.22 * Math.sin(2 * Math.PI * 13 * t) * Math.exp(-5 * t)); ph += 2 * Math.PI * f / SR; y[i] = Math.sin(ph) * Math.exp(-4 * t); } return norm(env(y), 0.75); },
  scrape(s) { const n = noise(s), x = buf(0.4).map(n); const y = bandpass(x, () => 1900, 3); const r = mulberry32(s + 9); for (let i = 0; i < y.length; i++) y[i] *= (0.5 + 0.5 * Math.sin(i / 90 + r())) * Math.sin(Math.PI * i / y.length); return norm(y, 0.55); },
  fallwhistle() { const y = buf(0.7); let ph = 0; for (let i = 0; i < y.length; i++) { const t = i / SR; const f = 1500 * Math.pow(350 / 1500, t / 0.7) * (1 + 0.012 * Math.sin(2 * Math.PI * 7 * t)); ph += 2 * Math.PI * f / SR; y[i] = Math.sin(ph) * Math.min(1, t * 20) * (1 - t / 0.7); } return norm(y, 0.45); },
  rumble(s) { const d = 2.5, y = buf(d), n = noise(s), lp = lowpass(buf(d).map(n), 140); for (let i = 0; i < y.length; i++) { const t = i / SR; const e = Math.sin(Math.PI * Math.min(1, t / d)) ** 1.5; y[i] = e * (lp[i] * 5 + 0.35 * Math.sin(2 * Math.PI * 48 * t) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 9 * t))); } return norm(y, 0.8); },
  grumble(s) { const d = 0.8, y = buf(d); let ph = 0; for (let i = 0; i < y.length; i++) { const t = i / SR; ph += 2 * Math.PI * (135 + 25 * Math.sin(2 * Math.PI * 3 * t)) / SR; y[i] = ((ph / Math.PI) % 2 - 1) * Math.max(0, Math.sin(2 * Math.PI * 7 * t)); } const f = bandpass(y, (t) => 700 + 250 * Math.sin(2 * Math.PI * 4 * t), 2); return norm(f, 0.6); },
  chalk(s) { const n = noise(s), x = buf(0.85).map(n); const y = bandpass(x, (t) => 3500 + 800 * Math.sin(t * 30), 4); for (let i = 0; i < y.length; i++) y[i] *= 0.6 + 0.4 * Math.sin(i / 400); return norm(y, 0.4); },
  tap(s) { const y = partials(0.1, [[900, 1, 60], [2400, 0.5, 80]], s); return norm(env(y, 0.0005), 0.6); },
  roll(s) { const d = 3.4, y = buf(d), n = noise(s), lp = lowpass(buf(d).map(n), 300); for (let i = 0; i < y.length; i++) { const t = i / SR; y[i] = lp[i] * 4 * Math.min(1, t * 4) * Math.min(1, (d - t) * 3) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 3.2 * t)); } return norm(y, 0.55); },
  scratch(s) { const n = noise(s), x = buf(0.4).map(n); const y = bandpass(x, (t) => (t < 0.15 ? 500 + 20000 * t : 3500 - 7000 * (t - 0.15)), 5); for (let i = 0; i < y.length; i++) y[i] *= Math.sin(Math.PI * i / y.length); return norm(y, 0.8); },
};


// ---------- more effects (airplane short) ----------
Object.assign(FX, {
  chime(s) {   // two-tone cabin chime, "ding-dong"
    const a = partials(1.3, [[1318.5, 1, 3.2], [2637, 0.25, 5], [3955, 0.08, 7]], s), b = partials(1.1, [[1046.5, 1, 3.4], [2093, 0.25, 5]], s + 1);
    const y = buf(1.7); add(y, env(a, 0.002), 0, 0.8); add(y, env(b, 0.002), 0.42, 0.8); return norm(y, 0.6);
  },
  knock(s) { const y = partials(0.18, [[160, 1, 30], [420, 0.5, 45], [980, 0.25, 70]], s); const n = noise(s), lp = lowpass(buf(0.18).map(n), 1200); for (let i = 0; i < y.length; i++) y[i] += lp[i] * 2.5 * Math.exp(-60 * i / SR); return norm(env(y, 0.0008), 0.9); },
  click(s) { const y = partials(0.08, [[2400, 1, 90], [5200, 0.5, 120]], s); return norm(env(y, 0.0003), 0.6); },
  flick(s) { const n = noise(s), x = buf(0.5).map(n); const scr = bandpass(x, () => 3000, 2); const y = buf(0.5); for (let i = 0; i < y.length; i++) { const t = i / SR; y[i] = scr[i] * (t < 0.06 ? 1 : 0) + lowpass([x[i]], 600)[0] * (t > 0.05 ? 0.6 * Math.exp(-(t - 0.05) * 6) : 0); } return norm(y, 0.6); },
  crackle(s) { const d = 2.2, y = buf(d), r = mulberry32(s), n = noise(s + 3), lp = lowpass(buf(d).map(n), 500); for (let i = 0; i < y.length; i++) { y[i] = lp[i] * 1.5 + (r() < 0.0009 ? (r() * 2 - 1) * 0.9 : 0); } const k = 200; for (let i = 0; i < k; i++) { y[i] *= i / k; y[y.length - 1 - i] *= i / k; } return norm(y, 0.55); },
  hiss(s) { const d = 1.3, n = noise(s), x = buf(d).map(n); const y = bandpass(x, () => 4200, 0.7); for (let i = 0; i < y.length; i++) { const t = i / SR; y[i] *= Math.min(1, t * 30) * (t > d - 0.15 ? (d - t) / 0.15 : 1); } return norm(y, 0.6); },
  whistle() { const y = buf(0.9); let ph = 0; for (let i = 0; i < y.length; i++) { const t = i / SR; const f = (t < 0.4 ? 1568 : 1318.5) * (1 + 0.01 * Math.sin(2 * Math.PI * 6 * t)); ph += 2 * Math.PI * f / SR; y[i] = Math.sin(ph) * Math.min(1, t * 20) * (t > 0.8 ? (0.9 - t) / 0.1 : 1) * (Math.abs(t - 0.4) < 0.03 ? 0.3 : 1); } return norm(y, 0.35); },
  boom(s) { const y = sweep(2.2, 70, 34, 1.4); const n = noise(s), lp = lowpass(buf(2.2).map(n), 120); for (let i = 0; i < y.length; i++) y[i] += lp[i] * 3 * Math.exp(-2 * i / SR); return norm(env(y, 0.01), 0.9); },
  slam(s) { const a = FX.thud(s), b = FX.clunk(s + 1); const y = buf(0.45); add(y, a, 0, 1); add(y, b, 0, 0.6); return norm(y, 0.95); },
  chirp() { const y = buf(0.5); for (const at of [0, 0.22]) { const c = sweep(0.09, 3200, 3300, 10); add(y, env(c, 0.001), at, 1); } return norm(y, 0.4); },
  rustle(s) { const n = noise(s), x = buf(0.6).map(n); const y = bandpass(x, (t) => 2500 + 1500 * Math.sin(t * 40), 1.5); for (let i = 0; i < y.length; i++) y[i] *= Math.sin(Math.PI * i / y.length) * (0.6 + 0.4 * Math.sin(i / 300)); return norm(y, 0.5); },
  exhale(s) { const n = noise(s), x = buf(0.8).map(n); const y = bandpass(x, (t) => 900 - 300 * t, 0.8); for (let i = 0; i < y.length; i++) y[i] *= Math.sin(Math.PI * i / y.length) ** 1.5; return norm(y, 0.45); },
  jet(s) { const d = 2.6, n = noise(s), lp = lowpass(buf(d).map(n), 380); const y = buf(d); for (let i = 0; i < y.length; i++) { const t = i / SR; y[i] = lp[i] * Math.min(1, t * 2) * Math.min(1, (d - t) * 2); } return norm(y, 0.6); },
  cash() { const y = buf(0.8); add(y, FX.tink(7), 0, 0.8); add(y, partials(0.7, [[2637, 1, 5], [3520, 0.6, 6]], 9), 0.08, 0.6); return norm(y, 0.5); },
});

/** Plucked string (Karplus-Strong). */
export function pluck(freq, dur, seed, bright = 0.5) {
  const y = buf(dur), p = Math.max(2, Math.round(SR / freq)), line = new Float32Array(p), r = mulberry32(seed);
  for (let i = 0; i < p; i++) line[i] = r() * 2 - 1;
  let idx = 0;
  for (let i = 0; i < y.length; i++) {
    const a = line[idx], b = line[(idx + 1) % p];
    line[idx] = (a * (1 - bright) + b * bright) * 0.996; y[i] = a; idx = (idx + 1) % p;
  }
  return env(y, 0.002);
}
