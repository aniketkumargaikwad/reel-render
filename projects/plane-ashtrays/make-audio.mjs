// Sound for "Why plane bathrooms need ashtrays": synthesized effects on word cues + a pizzicato
// score that follows the story, ducked under the ElevenLabs voice, normalised to -14 LUFS (48 kHz stereo).
//   node projects/plane-ashtrays/make-audio.mjs
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { SR, FX, add, buf, pluck, readWav, writeWav } from '../../tools/synth.mjs';

const dir = decodeURIComponent(path.dirname(new URL(import.meta.url).pathname).replace(/^\/([A-Za-z]:)/, '$1'));
const P = (...p) => path.join(dir, ...p);
const vo = JSON.parse(fs.readFileSync(P('vo', 'take2.json'), 'utf8'));
const norm = (w) => w.toLowerCase().replace(/[^a-z0-9$'%]/g, '');
const W = (si, word, n = 1) => {
  let k = 0;
  for (const x of vo.sentences[si].words) if (norm(x.w) === norm(word) && ++k === n) return x.s;
  throw new Error(`no ${word} #${n} in ${si}`);
};
const S = (si) => vo.sentences[si].start;
const END = vo.duration + 0.65;
const N = Math.ceil(END * SR);

// voice: mp3 -> 48 kHz mono wav
const voWav = P('audio', 'vo48.wav');
fs.mkdirSync(P('audio'), { recursive: true });
spawnSync('ffmpeg', ['-y', '-v', 'error', '-i', P('vo', 'take2.mp3'), '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', voWav]);

// ---------------------------------------------------------------- effects on cues
const tb = W(7, 'bin'), tf = W(8, 'fire'), te = W(9, 'empties');
const EV = [
  [0.05, 'whoosh', 0.25],
  [W(0, 'ashtrays') + 0.02, 'click', 0.6], [W(0, 'ashtrays') + 0.08, 'clunk', 0.35],
  [W(0, "smoking's") - 0.15, 'jet', 0.5], [W(0, "smoking's") - 0.1, 'whoosh', 0.35],
  [S(1) - 0.1, 'whoosh', 0.3],
  [W(2, 'off'), 'chime', 0.75],
  [S(3) - 0.05, 'whoosh', 0.25], [W(3, 'locked'), 'click', 0.8], [W(3, 'locked') + 0.05, 'clunk', 0.4],
  [W(4, 'lights') - 0.05, 'flick', 0.8], [W(4, 'anyway'), 'exhale', 0.4],
  [W(5, 'knocks'), 'knock', 0.95], [W(5, 'knocks') + 0.2, 'knock', 0.9], [W(5, 'knocks') + 0.4, 'knock', 0.95],
  [S(6) - 0.05, 'boing', 0.45], [S(6) + 0.3, 'whoosh', 0.35], [S(6) + 1.1, 'whoosh', 0.3],
  [W(6, 'at') - 0.15, 'jet', 0.5],
  [tb - 0.05, 'scrape', 0.4], [tb + 0.08, 'clunk', 0.5], [W(7, 'paper'), 'rustle', 0.5],
  [S(8) - 0.1, 'scratch', 0.35], [tf - 0.1, 'crackle', 0.7], [tf + 1.9, 'crackle', 0.6],
  [te - 0.05, 'hiss', 0.75], [te + 0.9, 'hiss', 0.55],
  [W(9, 'while') - 0.05, 'whistle', 0.6],
  [S(10) - 0.1, 'boom', 0.9],
  [W(11, 'tougher'), 'slam', 1.0],
  [W(12, 'bigger'), 'pop', 0.55], [W(12, 'signs'), 'pop', 0.5], [W(12, 'signs') + 0.12, 'pop', 0.5],
  [W(12, 'detectors') + 0.1, 'pop', 0.5], [W(12, 'detectors') + 0.35, 'chirp', 0.55],
  [W(12, '$2000'), 'cash', 0.5],
  [W(13, 'anyway'), 'exhale', 0.45], [W(13, 'hank', 2), 'bonk', 0.35],
  [S(14) - 0.1, 'whoosh', 0.3], [S(14) + 0.2, 'grumble', 0.55], [S(14) + 0.9, 'grumble', 0.45], [W(14, 'dot') - 0.1, 'whoosh', 0.35], [W(14, 'says'), 'pop', 0.4],
  [W(15, 'ashtray') + 0.05, 'pop', 0.55], [W(15, 'ashtray') + 0.12, 'tink', 0.45],
  [S(16) - 0.05, 'scratch', 0.7],
  [W(16, 'on') - 0.1, 'whoosh', 0.3],
  [W(17, 'going') - 0.05, 'flick', 0.7],
  [W(18, 'drops') + 0.2, 'tink', 0.5], [W(18, 'box'), 'clunk', 0.8], [W(18, 'box') + 0.02, 'click', 0.5],
  [W(18, 'than') - 0.1, 'crackle', 0.45],
  [S(19) - 0.1, 'whoosh', 0.3], [S(20) - 0.1, 'whoosh', 0.25], [W(20, "it's") - 0.1, 'whoosh', 0.3],
  [END - 1.4, 'chime', 0.55],
];
const sfx = new Float32Array(N);
EV.forEach(([t, kind, gain], k) => add(sfx, FX[kind](300 + k), t, gain));

// ---------------------------------------------------------------- score
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
const beat = 60 / 110;
const PLAY = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]];       // C Am F G
const TENSE = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]];      // Am F G E
const SECTIONS = [
  [0.0, S(8) - 0.1, PLAY, 1.0],
  [S(8) - 0.1, S(10) - 0.1, TENSE, 1.15],
  [S(11) - 0.15, S(16) - 0.05, PLAY, 1.0],
  [W(16, 'on') - 0.1, END - 1.3, PLAY, 0.9],
];
const music = new Float32Array(N);
let seed = 1;
for (const [t0, t1, chords, energy] of SECTIONS) {
  const pattern = [0, 1, 2, 1, 0, 2, 1, 2];
  for (let bar = 0; t0 + bar * 4 * beat < t1; bar++) {
    const ch = chords[bar % chords.length], bt = t0 + bar * 4 * beat;
    for (let e = 0; e < 8; e++) {
      const t = bt + e * beat / 2; if (t >= t1) break;
      add(music, pluck(mtof(ch[pattern[e]] + 12), 0.5, seed++, 0.5), t, (e % 2 ? 0.2 : 0.28) * energy);
    }
    for (const b of [0, 2]) { const t = bt + b * beat; if (t < t1) add(music, pluck(mtof(ch[0] - 12), 0.8, seed++, 0.35), t, 0.5 * energy); }
    for (let e = 1; e < 8; e += 2) { const t = bt + e * beat / 2; if (t < t1) add(music, FX.tap(900 + seed++).map((v) => v * 0.22), t, 0.3 * energy); }
  }
  // short fade at each section end
  const i1 = Math.min(N, Math.round(t1 * SR));
  for (let i = Math.max(0, i1 - 0.04 * SR); i < i1; i++) music[i] *= (i1 - i) / (0.04 * SR);
}

// ---------------------------------------------------------------- mix
const voice = new Float32Array(N); voice.set(readWav(voWav).subarray(0, N));
const L = new Float32Array(N), R = new Float32Array(N);
let envv = 0;
const att = Math.exp(-1 / (0.01 * SR)), rel = Math.exp(-1 / (0.25 * SR));
for (let i = 0; i < N; i++) {
  const a = Math.abs(voice[i]); envv = a > envv ? att * envv + (1 - att) * a : rel * envv + (1 - rel) * a;
  const duck = 1 - 0.5 * Math.min(1, envv * 10);
  const m = music[i] * 0.17 * duck, f = sfx[i] * 0.45, v = voice[i];
  L[i] = v + f + m; R[i] = v + f + m;
}
const raw = P('audio', 'mix-raw.wav'), out = P('audio', 'mix.wav');
writeWav(raw, L, R);
const p1 = spawnSync('ffmpeg', ['-hide_banner', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], { encoding: 'utf8' });
const m = JSON.parse(p1.stderr.match(/\{[^{}]*"target_offset"[^{}]*\}/)[0]);
const af = `loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true,aresample=48000`;
const p2 = spawnSync('ffmpeg', ['-y', '-hide_banner', '-loglevel', 'error', '-i', raw, '-af', af, '-ar', '48000', '-c:a', 'pcm_s16le', out], { encoding: 'utf8' });
if (p2.status) throw new Error(p2.stderr);
console.log(`mix ${END.toFixed(2)} s, ${EV.length} effects, voice in at ${m.input_i} LUFS -> audio/mix.wav (-14 LUFS)`);
