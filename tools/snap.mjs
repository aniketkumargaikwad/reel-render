// Save stills at given times and print any page error with its stack.
//   node tools/snap.mjs 0.5 1.2 3            -> coded-short/out/stills/t0000.50.png ...
//   node tools/snap.mjs --every 0.5           -> a still every 0.5 s over the whole film
//   node tools/snap.mjs --times-from coded-short/out/shot-mids.json   (JSON array of seconds)
//   options: --page <html>  --dir <folder>  --clean (empty the folder first)
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, openPage, frameAt, parseArgs } from './lib.mjs';

const args = parseArgs();
const dir = path.resolve(ROOT, args.dir || 'coded-short/out/stills');
if (args.clean) fs.rmSync(dir, { recursive: true, force: true });
fs.mkdirSync(dir, { recursive: true });

const { page, duration, errors, close } = await openPage(args.page || 'coded-short/index.html');
let times = args._.map(Number);
if (args['times-from']) times = JSON.parse(fs.readFileSync(path.resolve(ROOT, args['times-from']), 'utf8'));
if (args.every) for (let t = 0; t < duration; t += Number(args.every)) times.push(+t.toFixed(3));
if (!times.length) times = [0, duration / 2, Math.max(0, duration - 0.01)];

for (const t of times) {
  const file = path.join(dir, `t${t.toFixed(2).padStart(7, '0')}.png`);
  fs.writeFileSync(file, await frameAt(page, t));
}
await close();
console.log(`${times.length} stills -> ${path.relative(ROOT, dir)}${errors.length ? `  (${errors.length} page errors!)` : ''}`);
if (errors.length) process.exitCode = 1;
