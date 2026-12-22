// Render the film: headless browser draws each frame, ffmpeg encodes to the reel spec
// (1080x1920, H.264 High, yuv420p, BT.709 tagged, limited range, AAC 48 kHz, +faststart).
//
//   node tools/render.mjs [--page coded-short/index.html] [--out coded-short/out/film.mp4]
//                         [--fps 30] [--from 0] [--to <DURATION>] [--audio coded-short/audio/mix.wav]
//                         [--draft]   (JPEG frames + faster x264 preset, for quick checks)
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, openPage, frameAt, parseArgs } from './lib.mjs';

const args = parseArgs();
const fps = Number(args.fps || 30);
const out = path.resolve(ROOT, args.out || 'coded-short/out/film.mp4');
const draft = Boolean(args.draft);
fs.mkdirSync(path.dirname(out), { recursive: true });

const { page, duration, errors, close } = await openPage(args.page || 'coded-short/index.html');
const from = Number(args.from || 0);
const to = Number(args.to ?? duration);
const total = Math.round((to - from) * fps);
console.log(`rendering ${total} frames (${from}-${to}s @ ${fps}fps) -> ${path.relative(ROOT, out)}`);

const ff = [
  '-y', '-hide_banner', '-loglevel', 'error',
  '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
];
if (args.audio) ff.push('-ss', String(from), '-i', path.resolve(ROOT, args.audio));
ff.push(
  '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv',
  '-c:v', 'libx264', '-profile:v', 'high', '-preset', draft ? 'veryfast' : 'slow', '-crf', draft ? '23' : '17',
  '-pix_fmt', 'yuv420p', '-r', String(fps),
  '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
);
if (args.audio) ff.push('-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-shortest');
ff.push('-movflags', '+faststart', out);

const enc = spawn('ffmpeg', ff, { stdio: ['pipe', 'inherit', 'inherit'] });
const encDone = new Promise((res, rej) => enc.on('close', (c) => (c === 0 ? res() : rej(new Error(`ffmpeg exited ${c}`)))));

const t0 = Date.now();
for (let i = 0; i < total; i++) {
  const buf = await frameAt(page, from + i / fps, draft ? 'image/jpeg' : 'image/png');
  if (!enc.stdin.write(buf)) await new Promise((r) => enc.stdin.once('drain', r));
  if (i % fps === 0) process.stdout.write(`\r  ${i}/${total} frames  ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
enc.stdin.end();
await encDone;
await close();
console.log(`\ndone in ${((Date.now() - t0) / 1000).toFixed(1)}s${errors.length ? `  (${errors.length} page errors!)` : ''}`);
if (errors.length) process.exitCode = 1;
