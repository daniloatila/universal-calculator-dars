// Replay the checked Pages tree locally. Separate viewport scrolling from touch delivery.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { extname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = new URL('../../../', import.meta.url);
const evidence = new URL('evidence/objective-08/', root);
const require = createRequire(new URL('apps/web/package.json', root));
const { webkit, chromium, expect } = require('@playwright/test');
const original = process.argv.includes('--original');
const receipt = JSON.parse(await readFile(new URL(original
  ? 'updater/web-pwa/public-publish.json' : 'updater/web-fix/pages-preflight.json', evidence)));
const tree = receipt.runtime.candidate_tree;
assert.match(tree, /^[a-f0-9]{40}$/);
function git(args, input) {
  return execFileSync('git', args, { cwd: fileURLToPath(root), input, maxBuffer: 32 * 1024 * 1024 });
}
const entries = git(['ls-tree', '-rz', tree]).toString().split('\0').filter(Boolean).map(line => {
  const [meta, file] = line.split('\t');
  const [mode, kind, id] = meta.split(' ');
  assert(mode === '100644' && kind === 'blob');
  return { id, file };
});
const packed = git(['cat-file', '--batch'], entries.map(e => e.id + '\n').join(''));
const files = new Map();
let pos = 0;
for (const entry of entries) {
  const index = packed.indexOf(10, pos);
  const [id, kind, bytes] = packed.subarray(pos, index).toString().split(' ');
  assert(id === entry.id && kind === 'blob');
  pos = index + 1 + Number(bytes);
  files.set(entry.file, packed.subarray(index + 1, pos++));
}
assert.equal(pos, packed.length);
assert.equal(JSON.parse(files.get('source.json')).commit, receipt.source);
files.delete('source.json');
assert.equal(files.size, 114);
const names = [...files.keys()].sort((a,b) => a.toLowerCase() < b.toLowerCase() ? -1 : 1);
const digest = createHash('sha256');
for (const name of names) {
  digest.update(name + '\0').update(createHash('sha256').update(files.get(name)).digest());
}
const sha = digest.digest('hex');
assert.equal(sha, receipt.runtime.sorted_path_nul_raw_sha256_set_sha256);
const types = {'.js':'text/javascript', '.css':'text/css', '.wasm':'application/wasm',
  '.html':'text/html', '.png':'image/png', '.svg':'image/svg+xml', '.webmanifest':'application/manifest+json'};
const server = createServer((req, res) => {
  const key = new URL(req.url, 'http://127.0.0.1').pathname.slice(1) || 'index.html';
  if (!files.has(key)) return res.writeHead(404).end();
  res.writeHead(200, {'Content-Type': types[extname(key)]}).end(files.get(key));
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const url = 'http://127.0.0.1:' + server.address().port + '/';
const report = {source:receipt.source, tree, runtime_sha256:sha, platform:process.platform,
  playwright:require('@playwright/test/package.json').version,
  method:'Mobile viewports at 2x. Scroll with synthetic touch drags in Chrome and by script in WebKit, then tap viewport coordinates. The optional toolbar margin only constrains the accepted hit area. No locator click or automatic tap scrolling.',
  physical:false, mobile_safari:false, subjects:[]};

async function exercise(browser, viewport, toolbar) {
  const page = await browser.newPage({viewport, isMobile:true, hasTouch:true, deviceScaleFactor:2, locale:'en-US'});
  const external = [];
  await page.route('**/*', route => {
    const target = route.request().url();
    if (target.startsWith(url)) return route.continue();
    external.push(new URL(target).origin);
    return route.abort();
  });
  try {
    await page.goto(url);
    const equals = page.locator('.key-equals');
    await expect(equals).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await page.waitForFunction(() => navigator.serviceWorker.controller?.state === 'activated');
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done()))));
    const waiting = await page.evaluate(async () => Boolean((await navigator.serviceWorker.ready).waiting));
    const notice = await page.getByTestId('update-panel').isVisible();
    assert(!waiting);
    if (!original) assert(!notice, 'Cold page is reporting an update');
    const cdp = browser.browserType() === chromium ? await page.context().newCDPSession(page) : null;
    const result = {viewport, toolbar, waiting, notice, swipes:0, keys:[]};
    const key = label => page.locator('.keypad button[aria-label="' + label + '"]');
    const geometry = button => button.evaluate((el, edge) => {
      const {left, top, width, height} = el.getBoundingClientRect();
      const x = Math.round(left + width/2), y = Math.round(top + height/2);
      const hit = document.elementFromPoint(x,y);
      return {x, y, height:Math.round(height), scrollY:Math.round(scrollY),
        inside:top >= 0 && top + height <= innerHeight - edge,
        hit:!!hit && el.contains(hit)};
    }, toolbar);
    for (const [label, text] of [['6','6'], ['Multiply','6*'], ['7','6*7'], ['Calculate','42']]) {
      const button = key(label);
      await expect(button).toBeEnabled();
      const initial = await geometry(button);
      if (!initial.inside || !initial.hit) {
        if (!cdp) {
          await button.evaluate(el => el.scrollIntoView({block:'center', behavior:'instant'}));
        } else {
          for (let round = 0; round < 6; ++round) {
            const here = await geometry(button);
            if (here.inside && here.hit) break;
            const distance = Math.max(-viewport.height * 0.6,
              Math.min(viewport.height * 0.6, here.y - viewport.height * 0.5));
            const start = viewport.height * (distance > 0 ? 0.8 : 0.2);
            const move = (type, y) => cdp.send('Input.dispatchTouchEvent', {
              type, touchPoints:type === 'touchEnd' ? [] : [{x:8, y:Math.round(y)}]
            });
            await move('touchStart', start);
            for (let j = 1; j <= 10; ++j) {
              await move('touchMove', start - distance * j / 10);
              await page.waitForTimeout(20);
            }
            await page.waitForTimeout(125);
            await move('touchEnd');
            await page.waitForTimeout(200);
            result.swipes++;
          }
        }
      }
      await expect.poll(async () => {
        const now = await geometry(button);
        return now.inside && now.hit;
      }).toBe(true);
      const atTap = await geometry(button);
      assert(atTap.height >= 44);
      await page.touchscreen.tap(atTap.x, atTap.y);
      if (label === 'Calculate') {
        await expect(page.getByTestId('result')).toHaveText(text);
        await expect(page.getByTestId('result')).toHaveAttribute('data-canonical',text);
      } else {
        await expect(page.locator('input[name=expression]')).toHaveValue(text);
      }
      result.keys.push({label, initial, atTap, text});
    }
    assert.deepEqual(external, []);
    return result;
  } finally {
    await page.close();
  }
}

try {
  for (const [name, engine, options] of [['Playwright WebKit',webkit,{}], ['Chrome',chromium,{channel:'chrome'}]]) {
    const browser = await engine.launch(options);
    try {
      for (const [width,height,toolbar] of [[375,667,0],[375,667,88],[375,548,0],[375,480,0],[320,460,0],[667,303,0]]) {
        const row = await exercise(browser, {width,height}, toolbar);
        report.subjects.push({name,version:browser.version(), ...row});
        console.log(name, width,height,toolbar, row.keys[0].initial.y, row.keys[0].atTap.y, row.keys[3].text);
      }
    } finally {
      await browser.close();
    }
  }
  assert.equal(report.subjects.length, 12);
  await writeFile(new URL(original ? 'accessibility/short-screen-original.json'
    : 'accessibility/short-screen.json',evidence), JSON.stringify(report,null,2) + '\n');
} finally {
  server.closeAllConnections();
  server.close();
}
