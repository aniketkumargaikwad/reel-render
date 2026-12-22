// Check that everything the pipeline needs is present.   npm run check
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, findBrowser } from './lib.mjs';

const results = [];
const check = (name, fn) => {
  try { results.push([true, name, fn() || '']); } catch (e) { results.push([false, name, e.message.split('\n')[0]]); }
};
const run = (cmd, args) => execFileSync(cmd, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).split('\n')[0].trim();
const exists = (rel) => { if (!fs.existsSync(path.join(ROOT, rel))) throw new Error(`missing ${rel}`); return rel; };
const py = path.join(ROOT, '.venv/Scripts/python.exe');

check('node >= 22.12', () => { const [a, b] = process.versions.node.split('.').map(Number); if (a < 22 || (a === 22 && b < 12)) throw new Error(process.version); return process.version; });
check('ffmpeg', () => run('ffmpeg', ['-version']));
check('ffmpeg has libx264', () => { const e = execFileSync('ffmpeg', ['-hide_banner', '-encoders'], { encoding: 'utf8' }); if (!e.includes('libx264')) throw new Error('no libx264'); return 'yes'; });
check('headless browser', () => findBrowser());
check('puppeteer-core', () => JSON.parse(fs.readFileSync(path.join(ROOT, 'node_modules/puppeteer-core/package.json'))).version);
check('three.js (local copy)', () => exists('coded-short/assets/vendor/three.module.js'));
check('Poppins font (local copy)', () => exists('coded-short/assets/fonts/Poppins-ExtraBold.ttf'));
check('python venv', () => run(py, ['--version']));
check('edge-tts', () => run(py, ['-I', '-c', 'import edge_tts; print(edge_tts.__version__)']));
check('Pillow', () => run(py, ['-I', '-c', 'import PIL; print(PIL.__version__)']));

for (const [ok, name, info] of results) console.log(`${ok ? 'OK  ' : 'FAIL'}  ${name.padEnd(26)} ${info}`);
if (results.some(([ok]) => !ok)) process.exitCode = 1;
