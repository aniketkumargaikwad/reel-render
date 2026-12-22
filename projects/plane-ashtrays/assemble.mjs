// Final export: rendered frames + mixed audio + burned-in captions -> out/plane-ashtrays.mp4 (reel spec)
//   node projects/plane-ashtrays/assemble.mjs [--draft] [--frames <dir>] [--out <name.mp4>]
// Frames smaller than 1080x1920 (previews) are scaled up; audio is cut to the frames' length.
// 1080x1920, 30 fps, H.264 High, yuv420p, BT.709 tagged, limited range, AAC 48 kHz, +faststart.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const dir = decodeURIComponent(path.dirname(new URL(import.meta.url).pathname).replace(/^\/([A-Za-z]:)/, '$1'));
const argv = process.argv.slice(2);
const opt = (k, d) => (argv.includes(k) ? argv[argv.indexOf(k) + 1] : d);
const draft = argv.includes('--draft');
const fdir = opt('--frames', 'frames');
const frames = fs.readdirSync(path.join(dir, fdir)).filter((f) => /^\d{4}\.(png|jpg)$/.test(f)).sort();
if (!frames.length) throw new Error('no frames rendered yet');
const ext = frames[0].slice(-3);
const missing = [];
for (let i = 1; i <= Number(frames.at(-1).slice(0, 4)); i++) if (!frames.includes(`${String(i).padStart(4, '0')}.${ext}`)) missing.push(i);
if (missing.length) throw new Error(`missing frames: ${missing.slice(0, 10).join(', ')}${missing.length > 10 ? '...' : ''}`);
fs.mkdirSync(path.join(dir, 'out'), { recursive: true });
const out = path.join('out', opt('--out', draft ? 'plane-ashtrays-draft.mp4' : 'plane-ashtrays.mp4'));
// lift the storm shot (15) so the aircraft reads between lightning flashes
const [s0, s1] = JSON.parse(fs.readFileSync(path.join(dir, 'shots.json'), 'utf8'))['15'].map((t) => Math.round(t * 30));
const vf = ['scale=1080:1920:flags=lanczos', `eq=gamma=1.55:contrast=1.06:saturation=1.08:enable='between(n,${s0},${s1 - 1})'`, 'subtitles=captions.ass:fontsdir=../../coded-short/assets/fonts',
  'scale=out_color_matrix=bt709:out_range=tv', 'format=yuv420p',
  'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv'].join(',');
const args = ['-y', '-hide_banner', '-loglevel', 'error', '-framerate', '30', '-i', `${fdir}/%04d.${ext}`, '-i', 'audio/mix.wav',
  '-vf', vf, '-c:v', 'libx264', '-profile:v', 'high', '-preset', draft ? 'veryfast' : 'slow', '-crf', draft ? '23' : '17',
  '-pix_fmt', 'yuv420p', '-r', '30', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
  '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out];
const r = spawnSync('ffmpeg', args, { cwd: dir, encoding: 'utf8' });
if (r.status) throw new Error(r.stderr);
const probe = spawnSync('ffprobe', ['-v', 'error', '-show_entries',
  'stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,color_space,color_transfer,color_primaries,color_range,sample_rate,channels:format=duration',
  '-of', 'compact', out], { cwd: dir, encoding: 'utf8' });
const loud = spawnSync('ffmpeg', ['-hide_banner', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], { cwd: dir, encoding: 'utf8' });
console.log(probe.stdout.trim());
console.log((loud.stderr.match(/^\s+(I:|Peak:).*$/gm) || []).join('\n'));
console.log(`-> ${path.join(dir, out)}`);
