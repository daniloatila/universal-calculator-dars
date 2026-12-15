import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const app = join(root, 'apps/web');
const webFix = process.argv.includes('--web-fix');
const artifacts = join(root, 'artifacts/objective-08/ux', webFix ? 'web-fix' : '');
const dist = webFix || process.argv.includes('--isolated') ? join(artifacts, 'dist') : join(app, 'dist');
const require = createRequire(join(app, 'package.json'));
const { preview } = await import(pathToFileURL(require.resolve('vite')));
const { chromium, expect } = require('@playwright/test');
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const captures = [];
const server = await preview({
  root: app, configFile: false, logLevel: 'error', build: { outDir: dist }, preview: { host: '127.0.0.1', port: 4318 },
});
async function run(locale, browser) {
  const dir = join(artifacts, 'screens', locale);
  await mkdir(dir, { recursive: true });
  const page = await browser.newPage({
    locale, viewport: { width: 1440, height: 960 }, deviceScaleFactor: 1, colorScheme: 'light',
  });
  const labels = require('./src/locales/' + locale + '.json');
  const testId = id => page.getByTestId(id);
  const button = name => page.getByRole('button', { name, exact: true });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const url = server.resolvedUrls.local[0];
  await page.goto(url);
  await expect(page.locator('html')).toHaveAttribute('lang', locale);
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');

  async function choose(module) {
    await page.locator('.module-picker select').selectOption(module);
    await expect(page.locator('main')).toHaveAttribute('data-module-id', module);
    await expect(page.locator('main')).toHaveAttribute('data-module-phase', 'active');
  }
  async function capture(module) {
    await page.mouse.click(21, 24);
    await page.evaluate(async () => { await document.fonts.ready; window.scrollTo(0, 0); });
    await expect(page.getByRole('alert')).toHaveCount(0);
    assert.deepEqual(errors, []);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth === innerWidth), true);
    const bytes = await page.screenshot({ path: join(dir, module + '.png'), fullPage: true, scale: 'css' });
    const width = bytes.readUInt32BE(16);
    const height = bytes.readUInt32BE(20);
    assert.equal(width, 1440);
    captures.push({ locale, module, width, height, sha256: sha256(bytes) });
    console.log(locale, module, width, height);
  }

  const input = page.locator('.expression-input');
  for (const [expression, answer] of [['0.1+0.2', '3/10'], ['(2+3)^2', '25'], ['200+10%', '220'], ['1/3', '1/3']]) {
    await input.fill(locale === 'pt-BR' ? expression.replaceAll('.', ',') : expression);
    await expect(page.locator('.key-equals')).toBeEnabled();
    await input.press('Enter');
    await expect(page.locator('.history-item').first().locator('.history-result'))
      .toHaveText(locale === 'pt-BR' ? answer.replaceAll('.', ',') : answer);
  }
  await capture('standard');
  await choose('graph-lab');
  await testId('science-example').click();
  await testId('science-run').click();
  await expect(testId('science-canvas')).toHaveAttribute('data-draws', /^[1-9]/);
  await expect(page.locator('.science-output > header > span')).toHaveText(labels.approximate);
  await expect(page.locator('.science-legend li')).toHaveCount(2);
  await capture('graph-lab');
  await choose('data-lab');
  await testId('data-lab-example').click();
  await testId('data-lab-run').click();
  await expect(testId('data-lab-result')).toHaveAttribute('data-canonical', /.+/);
  await expect(testId('data-lab-cell')).toHaveCount(4);
  await capture('data-lab');
  await choose('financial');
  await testId('finance-operation').selectOption('compound_interest');
  await button(labels.finance.labels.example).click();
  await button(labels.finance.labels.calculate).click();
  await expect(button(labels.finance.labels.export_result)).toBeVisible();
  await capture('financial');
  await choose('formula-studio');
  await testId('formula-pick-arithmetic-mean-1.0.0').click();
  await testId('formula-input-a').fill(locale === 'pt-BR' ? '2,25' : '2.25');
  await testId('formula-input-b').fill('3/4');
  await testId('formula-run').click();
  await expect(testId('formula-result')).toHaveAttribute('data-value', '3/2');
  await capture('formula-studio');
  await page.close();
}

try {
  let version;
  for (const locale of ['en', 'pt-BR']) {
    // Chromium's native file chooser uses the browser UI language, independent of navigator.language.
    const browser = await chromium.launch({
      channel: process.env.DARS_BROWSER_CHANNEL || undefined, args: ['--lang=' + locale],
    });
    try {
      version = browser.version();
      await run(locale, browser);
    } finally {
      await browser.close();
    }
  }
  const results = {
    version: require('./package.json').version,
    buildIndex: sha256(await readFile(join(dist, 'index.html'))),
    worker: sha256(await readFile(join(dist, 'dars-worker.js'))),
    browser: version, captures,
  };
  await writeFile(join(artifacts, 'screens/manifest.json'), JSON.stringify(results, null, 2) + '\n');
} finally {
  await server.close();
}
