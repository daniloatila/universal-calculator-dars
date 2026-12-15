import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

// Compare two captures without rescaling or re-encoding either screenshot.
const root = fileURLToPath(new URL('../../../', import.meta.url));
const require = createRequire(join(root, 'apps/web/package.json'));
const { chromium } = require('@playwright/test');
const prior = join(root, 'evidence/objective-08');
const next = join(root, 'artifacts/objective-08/ux/web-fix');
const json = async (dir, file) => JSON.parse(await readFile(join(dir, file), 'utf8'));
const binding = await json(next, 'binding.json');
const preflight = await json(prior, 'updater/web-fix/pages-preflight.json');
assert.equal(binding.source, preflight.source);
assert.equal(binding.worker, preflight.service_worker_sha256);
for (const key of ['runtime_files', 'sorted_path_nul_raw_sha256_set_sha256']) {
  assert.equal(binding[key], preflight.runtime[key]);
}

const baseline = await json(prior, 'accessibility/screens.json');
const updated = await json(next, 'screens/manifest.json');
for (const [file, before] of [['audit.json', 'accessibility/audit.json'],
  ['imports.json', 'internationalization/imports.json'], ['catalogs.json', 'internationalization/catalogs.json']]) {
  const { buildIndex, worker, ...checks } = await json(prior, before);
  const { buildIndex: index, worker: script, ...observed } = await json(next, file);
  assert.deepEqual(observed, checks, file);
  if (file !== 'catalogs.json') {
    assert.equal(buildIndex, baseline.buildIndex);
    assert.equal(worker, baseline.worker);
    assert.equal(index, binding.buildIndex);
    assert.equal(script, binding.worker);
  }
}
assert.equal(updated.buildIndex, binding.buildIndex);
assert.equal(updated.worker, binding.worker);
assert.equal(updated.captures.length, baseline.captures.length);
const browser = await chromium.launch({ channel: process.env.DARS_BROWSER_CHANNEL || undefined });
const comparison = { priorWorker: baseline.worker, worker: binding.worker, browser: browser.version(),
  sameAuditImportsAndCatalogsExcludingBuildIdentifiers: true, captures: [] };
try {
  const page = await browser.newPage();
  for (const { locale, module, width, height, sha256 } of updated.captures) {
    const original = baseline.captures.find(c => c.locale === locale && c.module === module);
    const images = [];
    for (const [dir, hash] of [[join(root, 'docs/images/objective-08'), original.sha256], [join(next, 'screens'), sha256]]) {
      const bytes = await readFile(join(dir, locale, module + '.png'));
      assert.equal(createHash('sha256').update(bytes).digest('hex'), hash);
      images.push('data:image/png;base64,' + bytes.toString('base64'));
    }
    const result = await page.evaluate(async ({ images, width, height }) => {
      const pixels = [];
      for (const url of images) {
        const img = new Image();
        img.src = url;
        await img.decode();
        if (img.width !== width || img.height !== height) throw new Error('Screenshot dimensions differ');
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0);
        pixels.push(ctx.getImageData(0, 0, width, height).data);
      }
      const [a, b] = pixels;
      let changedPixels = 0, maxChannelDifference = 0;
      for (let i = 0; i < a.length; i += 4) {
        let difference = 0;
        for (let k = i; k < i + 4; k++) difference = Math.max(difference, Math.abs(a[k] - b[k]));
        if (difference) changedPixels++;
        maxChannelDifference = Math.max(maxChannelDifference, difference);
      }
      return { changedPixels, maxChannelDifference };
    }, { images, width, height });
    comparison.captures.push({ locale, module, sameBytes: original.sha256 === sha256, ...result });
  }
} finally {
  await browser.close();
}
await writeFile(join(next, 'comparison.json'), JSON.stringify(comparison, null, 2) + '\n');
console.log('Verified both sets of receipts. Largest RGBA difference:',
  Math.max(...comparison.captures.map(c => c.maxChannelDifference)));
