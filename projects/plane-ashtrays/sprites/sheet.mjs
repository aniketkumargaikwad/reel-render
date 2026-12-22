// Character check sheets: node sprites/sheet.mjs cast|hank|fx -> ../check/sheet-<name>.png
import fs from 'node:fs'; import path from 'node:path'; import puppeteer from 'puppeteer-core';
import { startServer, findBrowser } from '../../../tools/lib.mjs';
const here = decodeURIComponent(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')));
const SETS = {
  cast: [['hank', { expr: 'smug', pupil: [8, 0], armR: [1.0, 1.7], handR: 'cigarette', smoke: 1 }], ['dot', { expr: 'calm' }], ['attendant', { expr: 'determined', armR: [1.0, 0.3], handR: 'extinguisher', light: 'fire' }], ['eng1', { expr: 'serious', crossed: true, light: 'office' }],
    ['eng2', { expr: 'angry', armR: [2.4, 0.3], handR: 'point', anger: 1, light: 'office' }], ['eng3', { expr: 'yelling', armL: [2.0, 0.6], armR: [2.0, 0.6], light: 'office' }], ['p1', { expr: 'neutral' }], ['p2', { expr: 'calm' }], ['p3', { expr: 'happy' }], ['p4', { expr: 'relaxed' }], ['p5', { expr: 'confused' }], ['p6', { expr: 'sleep' }]],
  extra: [['p7', { expr: 'serious', handR: 'phone', armR: [0.75, 2.0] }], ['p8', { expr: 'calm', handL: 'book', armL: [0.5, 1.7] }], ['p9', { expr: 'yelling', armR: [1.5, 0.9] }], ['p10', { expr: 'happy', armL: [2.0, 0.6], armR: [2.0, 0.6] }], ['p11', { expr: 'angry', crossed: true, pupil: [14, 0] }], ['p12', { expr: 'sleep' }]],
  hank: [['hank', { expr: 'smug', pupil: [8, 0] }, 1, [0.18, 0, 0.64]], ['hank', { expr: 'panic', sweat: 1, light: 'lav' }, 1, [0.18, 0, 0.64]], ['hank', { expr: 'shock', light: 'fire' }, 1, [0.18, 0, 0.64]], ['hank', { expr: 'deflated', light: 'night' }, 1, [0.18, 0, 0.64]]],
  fx: [['flames', { k: 1 }], ['smokefx', { k: 1 }], ['spray', { k: 1 }], ['hank', { expr: 'determined', armR: [1.0, 1.7], handR: 'lighter', flame: 1, light: 'lav' }]],
};
const name = process.argv[2] || 'cast', server = await startServer(), b = await puppeteer.launch({ executablePath: findBrowser(), headless: true });
const pg = await b.newPage(); pg.on('pageerror', (e) => console.error('ERR', e.message)); pg.on('console', (m) => m.type() === 'error' && console.error(m.text()));
await pg.goto(`${server.url}/projects/plane-ashtrays/sprites/sheet.html`); await pg.evaluate(() => window.ready);
const t0 = Date.now(), png = await pg.evaluate((i, c, w, bg) => window.sheet(i, c, w, bg), SETS[name], ['cast', 'extra'].includes(name) ? 6 : 4, ['cast', 'extra'].includes(name) ? 330 : 480, ['#c9a878', '#b98a5e', '#9aa9bd']);
fs.writeFileSync(path.join(here, '..', 'check', `sheet-${name}.png`), Buffer.from(png, 'base64')); console.log(name, `${Date.now() - t0} ms for ${SETS[name].length}`); await b.close(); server.close();
