// Render character tracks (tracks.json) to PNG sequences: sprites/out/<id>/<id>_0001.png ...
//   node sprites/render.mjs                      everything that is missing or stale
//   node sprites/render.mjs --frames 1-60        only what film frames 1-60 need (also 5,90,200)
//   node sprites/render.mjs --only id1,id2 --force
// A track's folder is thrown away when its poses or any drawing code change.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import puppeteer from 'puppeteer-core';
import { startServer, findBrowser, parseArgs } from '../../../tools/lib.mjs';

const args = parseArgs();
const here = decodeURIComponent(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')));
const tracks = JSON.parse(fs.readFileSync(path.join(here, 'tracks.json'), 'utf8'));
const code = crypto.createHash('sha1'); for (const f of ['draw.js', 'paint.js', 'cast.js', 'render.html']) code.update(fs.readFileSync(path.join(here, f), 'utf8').replace(/\r\n/g, '\n'));
const ver = code.digest('hex').slice(0, 10), only = args.only ? String(args.only).split(',') : null;
const film = args.frames ? String(args.frames).split(',').flatMap((r) => { const [a, b = a] = r.split('-').map(Number); return Array.from({ length: b - a + 1 }, (_, i) => a + i); }) : null;

const jobs = [];
for (const tr of tracks) {
  if (only && !only.includes(tr.id)) continue;
  const dir = path.join(here, 'out', tr.id), stamp = `${tr.hash}-${ver}`, hf = path.join(dir, 'hash.txt');
  if (args.force || !fs.existsSync(hf) || fs.readFileSync(hf, 'utf8') !== stamp) { fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(hf, stamp); }
  const n = tr.still ? 1 : tr.f1 - tr.f0 + 1, loop = tr.id.startsWith('pass_');
  const want = new Set([1, n]);                                   // Blender needs the first file to load a sequence
  if (!film) for (let i = 1; i <= n; i++) want.add(i);
  else for (const f of film) { if (loop) want.add(((f - 1) % n) + 1); else if (f >= tr.f0 && f <= tr.f1) want.add(f - tr.f0 + 1); }
  const todo = [...want].filter((i) => !fs.existsSync(path.join(dir, `${tr.id}_${String(i).padStart(4, '0')}.png`)));
  if (todo.length) jobs.push([tr, dir, todo]);
}
if (!jobs.length) { console.log('sprites up to date'); process.exit(0); }
const server = await startServer(), t0 = Date.now(); let n = 0;
const browser = await puppeteer.launch({ executablePath: findBrowser(), headless: true, args: process.platform === 'linux' ? ['--no-sandbox'] : [] });
const page = await browser.newPage(); let bad = 0;
page.on('pageerror', (e) => { bad++; console.error('[pageerror]', e.message); });
await page.goto(`${server.url}/projects/plane-ashtrays/sprites/render.html`);
await page.evaluate(() => window.ready);
for (const [tr, dir, todo] of jobs) {
  await page.evaluate((t) => window.setTrack(t), tr);
  for (const i of todo) { fs.writeFileSync(path.join(dir, `${tr.id}_${String(i).padStart(4, '0')}.png`), Buffer.from(await page.evaluate((f) => window.frame(f), tr.f0 + i - 1), 'base64')); n++; }
}
await browser.close(); server.close();
console.log(`${n} sprite frames in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
process.exit(bad ? 1 : 0);
