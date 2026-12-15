import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { readUtf8 } from '../../../apps/web/src/read-utf8.ts';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const app = join(root, 'apps/web');
const webFix = process.argv.includes('--web-fix');
const artifacts = join(root, 'artifacts/objective-08/ux', webFix ? 'web-fix' : '');
const dist = webFix || process.argv.includes('--isolated') ? join(artifacts, 'dist') : join(app, 'dist');
const require = createRequire(join(app, 'package.json'));
const unicode = 'café 🌍 हिंदी العربية 中文 e\u0301 \uFFFD';
const malformed = {
  continuation: [0x80], truncated: [0xf0, 0x9f, 0x8c], overlong: [0xc0, 0x80],
  surrogate: [0xed, 0xa0, 0x80], outsideUnicode: [0xf4, 0x90, 0x80, 0x80], illegalLead: [0xff],
};
for (const bytes of Object.values(malformed)) {
  const file = new Blob(['{"title":"', Uint8Array.from(bytes), '"}']);
  assert.match(JSON.parse(await file.text()).title, /\uFFFD/u);
  await assert.rejects(readUtf8(file), { message: 'invalid_input' });
}
assert.equal(await readUtf8(new Blob([unicode])), unicode);
assert.equal(await readUtf8(new Blob(['\uFEFF', unicode])), unicode);
assert.equal(await readUtf8(new Blob(['x\uFEFFy'])), 'x\uFEFFy');
assert.equal(await readUtf8(new Blob()), '');
console.log('PASS strict UTF-8, six malformed sequences, BOM, empty file, Unicode and literal U+FFFD');
if (process.argv.includes('--unit')) process.exit(0);

const { preview } = await import(pathToFileURL(require.resolve('vite')));
const { chromium, expect } = require('@playwright/test');
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const receipt = {
  version: require('./package.json').version,
  buildIndex: sha256(await readFile(join(dist, 'index.html'))),
  worker: sha256(await readFile(join(dist, 'dars-worker.js'))),
  invalidSequencesRejected: Object.keys(malformed), validCases: ['UTF-8', 'BOM', 'interior BOM', 'empty', 'literal U+FFFD'],
  imports: [], retainedAfterFailure: [], externalRequests: 0, simulation: [], probability: [],
};
const marker = 'DARS-UTF8';
const title = marker + ' café';
const notebook = { format: 'dars-notebook', version: 1, title, cells: [] };
const formula = { ...require('../../evidence/objective-06/formula-studio/formula-run.json').definition, name: title };
const flow = structuredClone(require('./src/automation-examples/finance.json'));
flow.inputs.note = title;
const recipe = { schema: 1, kind: 'question', text: title };
const file = (doc, corrupt = false) => {
  const buffer = Buffer.from('\uFEFF' + JSON.stringify(doc));
  const index = buffer.indexOf(marker);
  assert.ok(index > 0);
  if (corrupt) buffer[index] = 0xff;
  return { name: 'local.json', mimeType: 'application/json', buffer };
};
const server = await preview({
  root: app, configFile: false, logLevel: 'error', build: { outDir: dist }, preview: { host: '127.0.0.1', port: 4319 },
});
let browser;
try {
  browser = await chromium.launch({ channel: process.env.DARS_BROWSER_CHANNEL || undefined });
  receipt.browser = browser.version();
  const page = await browser.newPage({ locale: 'en', serviceWorkers: 'block' });
  const url = server.resolvedUrls.local[0];
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route(/^https?:/, route => {
    if (new URL(route.request().url()).origin === new URL(url).origin) return route.continue();
    receipt.externalRequests++;
    return route.abort();
  });
  const id = key => page.getByTestId(key);
  async function open(module) {
    await page.goto(url);
    await page.locator('.module-picker select').selectOption(module);
    await expect(page.locator('main')).toHaveAttribute('data-module-id', module);
    await expect(page.locator('main')).toHaveAttribute('data-module-phase', 'active');
  }
  const alert = page.getByRole('alert');
  await open('math-notebook');
  const initial = await id('notebook-title').inputValue();
  await id('notebook-import').setInputFiles(file(notebook, true));
  await expect(alert).toBeVisible();
  await expect(id('notebook-title')).toHaveValue(initial);
  await id('notebook-import').setInputFiles(file(notebook));
  await expect(id('notebook-title')).toHaveValue(title);
  await expect(alert).toHaveCount(0);
  receipt.imports.push('math-notebook');
  const embedded = page.locator('input[accept=".json,.darsformula"]');
  await embedded.setInputFiles(file(formula, true));
  await expect(alert).toBeVisible();
  await embedded.setInputFiles(file(formula));
  await expect(alert).toHaveCount(0);
  await expect(id('notebook-executed')).toHaveCount(0);
  receipt.imports.push('math-notebook.embedded-formula');
  await open('formula-studio');
  const draft = await id('formula-definition').inputValue();
  await id('formula-file').setInputFiles(file(formula, true));
  await expect(alert).toContainText('invalid_input');
  await expect(id('formula-definition')).toHaveValue(draft);
  await id('formula-file').setInputFiles(file(formula));
  await expect(id('formula-definition')).toHaveValue(/DARS-UTF8 café/);
  await expect(id('formula-result')).toHaveCount(0);
  receipt.imports.push('formula-studio');
  await open('automation-studio');
  const editor = await id('flow-editor').inputValue();
  const picker = page.locator('input[accept=".darsflow,.json"]');
  await picker.setInputFiles(file(flow, true));
  await expect(id('flow-status')).toContainText('invalid_input');
  await expect(id('flow-editor')).toHaveValue(editor);
  await picker.setInputFiles(file(flow));
  await expect(id('flow-status')).toContainText('open for review');
  await expect(id('flow-editor')).toHaveValue(/DARS-UTF8 café/);
  receipt.imports.push('automation-studio');
  const sample = { format: 'dars-flow', version: 2, id: 'example', inputs: { note: title },
    steps: [{ id: 'x', op: 'let', value: '9' }], outputs: ['x'] };
  const historical = { format: 'dars-flow-proof', flow: sample, values: {}, trace: [],
    outputs: { x: 'historical' }, sourceHashes: [] };
  const invalid = { name: 'local.json', mimeType: 'application/json', buffer: Buffer.from('{}') };
  for (const version of [1, 2, 3]) {
    await picker.setInputFiles(file({ ...historical, version }));
    await expect(id('flow-status')).toContainText('open for review');
    const before = await id('flow-editor').inputValue();
    await picker.setInputFiles(version === 2 ? file(flow, true) : invalid);
    await expect(id('flow-status')).toContainText('Failed');
    await expect(id('flow-editor')).toHaveValue(before);
    if (version < 3) {
      await expect(id('flow-run')).toBeDisabled();
      await expect(id('flow-migrate')).toBeVisible();
      await expect(id('automation-studio').locator('details pre')).toContainText('historical');
      await id('flow-migrate').click();
      await expect(id('flow-run')).toBeEnabled();
    } else {
      await id('flow-run').click();
      await expect(id('flow-status')).toContainText('replay_mismatch');
      await expect(id('flow-results')).toHaveCount(0);
    }
    receipt.retainedAfterFailure.push('automation-proof-v' + version);
  }
  await picker.setInputFiles(file(sample));
  await expect(id('flow-status')).toContainText('open for review');
  await id('flow-run').click();
  await expect(id('flow-results')).toBeVisible();
  const current = await id('flow-results').textContent();
  await picker.setInputFiles(invalid);
  await expect(id('flow-status')).toContainText('Failed');
  await expect(id('flow-proof')).toBeVisible();
  await expect(id('flow-results')).toHaveText(current);
  receipt.retainedAfterFailure.push('automation-verified-result');
  await page.goto(url);
  await page.locator('.operations > summary').click();
  await id('open-intelligence').click();
  await id('intelligence-import').setInputFiles(file(recipe, true));
  await expect(id('intelligence-status')).toContainText('Failed');
  await id('intelligence-import').setInputFiles(file(recipe));
  await expect(id('intelligence-panel')).toContainText(title);
  await expect(id('intelligence-result')).toHaveCount(0);
  await id('intelligence-example').click();
  await id('intelligence-validate').click();
  await id('intelligence-run').click();
  await expect(id('intelligence-status')).toHaveText('Verified by Rust');
  const proposal = await id('intelligence-input').textContent();
  const verified = await id('intelligence-result').textContent();
  for (const bad of [file(recipe, true), invalid, { ...invalid, buffer: Buffer.alloc(131073) }]) {
    await id('intelligence-import').setInputFiles(bad);
    await expect(id('intelligence-status')).toContainText('Failed');
    await expect(id('intelligence-input')).toHaveText(proposal);
    await expect(id('intelligence-result')).toHaveText(verified);
    await expect(id('intelligence-run')).toBeDisabled();
    await id('intelligence-validate').click();
    await expect(id('intelligence-run')).toBeEnabled();
  }
  receipt.retainedAfterFailure.push('intelligence-proposal-and-verified-result');
  await id('intelligence-import').setInputFiles(file(recipe));
  await expect(id('intelligence-panel')).toContainText(title);
  await expect(id('intelligence-result')).toHaveCount(0);
  receipt.imports.push('intelligence-panel');
  console.log('PASS strict browser imports', receipt.imports);
  if (!process.argv.includes('--imports-only')) {
    for (const locale of ['en', 'pt-BR', 'es', 'fr', 'ar', 'hi', 'zh-CN']) {
      await open('simulation');
      const settings = page.locator('details.settings');
      await settings.locator('summary').click();
      await settings.locator('select').first().selectOption(locale);
      await expect(page.locator('html')).toHaveAttribute('lang', locale);
      await settings.locator('summary').click();
      const catalog = require('./src/locales/' + locale + '.json');
      const labels = catalog.science.labels;
      await id('science-example').click();
      await page.locator('[data-science-field="samples"]').fill('64');
      await page.locator('.science-advanced summary').click();
      const decimal = ({ 'pt-BR': ',', es: ',', fr: ',', ar: '٫' })[locale] ?? '.';
      const exact = '0.100000000000000001';
      await page.locator('[data-science-field="threshold"]').fill(exact.replace('.', decimal));
      await id('science-run').click();
      const result = id('science-result');
      const reading = key => result.locator('[data-science-reading="' + key + '"]');
      await expect(reading('threshold_exact')).toHaveText(labels.threshold_exact);
      assert.equal(JSON.parse(await result.getAttribute('data-canonical')).event.threshold_exact, exact);
      for (const key of ['event', 'comparison', 'threshold', 'count', 'quantiles', 'standard_error', 'termination']) {
        await expect(reading(key)).toHaveText(labels[key]);
      }
      const localized = await reading('threshold_exact').locator('+ dd').innerText();
      const digits = localized.replace(/[٠-٩]/gu, d => String(d.codePointAt(0) - 0x660))
        .replace(/[०-९]/gu, d => String(d.codePointAt(0) - 0x966));
      assert.equal(digits, exact.replace('.', decimal));
      receipt.simulation.push({ locale, threshold: localized, label: labels.threshold_exact });
      await page.locator('.module-picker select').selectOption('probability');
      await id('science-operation').selectOption('events');
      await id('science-example').click();
      for (const [joint, independent] of [['0.3', true], ['0.300000000000000001', false]]) {
        await page.locator('[data-science-field="p_ab"]').fill(joint.replace('.', decimal));
        await id('science-run').click();
        for (const key of ['intersection', 'union', 'independent', 'a_given_b', 'b_given_a',
          'bayes_a_given_b', 'complement_a', 'complement_b']) {
          await expect(reading(key)).toHaveText(labels[key]);
        }
        const verdict = reading('independent').locator('+ dd');
        await expect(verdict).toHaveText(catalog.finance.labels[String(independent)]);
        assert.equal(JSON.parse(await result.getAttribute('data-canonical')).independent, independent);
        receipt.probability.push({ locale, p_a: '0.6', p_b: '0.5', p_ab: joint, independent,
          label: labels.independent, verdict: await verdict.innerText() });
      }
    }
  }
  assert.deepEqual(errors, []);
  assert.equal(receipt.externalRequests, 0);
  await mkdir(artifacts, { recursive: true });
  const name = process.argv.includes('--imports-only') ? 'imports-only.json' : 'imports.json';
  await writeFile(join(artifacts, name), JSON.stringify(receipt, null, 2) + '\n');
  if (receipt.simulation.length) {
    console.log('PASS', receipt.simulation.length, 'localized high-precision thresholds,',
      receipt.probability.length, 'localized event probabilities');
  }
} finally {
  await browser?.close();
  await server.close();
}
