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
const output = webFix || process.argv.includes('--isolated') ? join(artifacts, 'dist') : join(app, 'dist');
const quick = process.argv.includes('--quick');
const require = createRequire(join(app, 'package.json'));
const { preview } = await import(pathToFileURL(require.resolve('vite')));
const { chromium, expect } = require('@playwright/test');
const { AxeBuilder } = require('@axe-core/playwright');
const languages = ['en', 'pt-BR', 'zh-CN', 'hi', 'es', 'ar', 'fr'];
const graphLabels = {
  en: 'Approximate', 'pt-BR': 'Aproximado', 'zh-CN': '近似', hi: 'अनुमानित',
  es: 'Aproximado', ar: 'تقريبي', fr: 'Approximatif',
};
const tags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const catalogs = Object.fromEntries(languages.map(locale => [locale, require('./src/locales/' + locale + '.json')]));
const receipt = {
  version: require('./package.json').version,
  buildIndex: sha256(await readFile(join(output, 'index.html'))),
  worker: sha256(await readFile(join(output, 'dars-worker.js'))),
  playwright: require('@playwright/test/package.json').version,
  tags, scans: [], surfaces: [], themes: [], journeys: [], manualReview: {},
};
const problems = [];
await mkdir(artifacts, { recursive: true });

function flatten(node, prefix = '', result = {}) {
  for (const [key, value] of Object.entries(node)) {
    if (typeof value === 'string') result[prefix + key] = value;
    else flatten(value, prefix + key + '.', result);
  }
  return result;
}

const tokens = text => (text.match(/\{[a-zA-Z][a-zA-Z0-9_]*\}/g) ?? []).sort();
const source = flatten(catalogs.en);
const catalogReport = {};
for (const [language, catalog] of Object.entries(catalogs)) {
  const entries = flatten(catalog);
  const marks = [];
  const shared = [];
  assert.deepEqual(Object.keys(entries).sort(), Object.keys(source).sort());
  for (const [key, value] of Object.entries(entries)) {
    assert.ok(value.length && value === value.trim() && value.normalize('NFC') === value, language + '/' + key);
    assert.deepEqual(tokens(value), tokens(source[key]), language + '/' + key);
    assert.doesNotMatch(value, /[\u202a-\u202e\u2066-\u2069\ufffd]/u);
    if (/[\u200e\u200f]/u.test(value)) marks.push(key);
    if (language !== 'en' && value === source[key] && /[A-Za-z]+ [A-Za-z]+/.test(value)) shared.push(key);
  }
  catalogReport[language] = {
    entries: Object.keys(entries).length,
    sha256: sha256(await readFile(join(app, 'src/locales/' + language + '.json'))),
    placeholders: Object.values(entries).flatMap(tokens).length,
    directionMarks: marks, identicalEnglishPhrases: shared,
  };
}
await writeFile(join(artifacts, 'catalogs.json'), JSON.stringify(catalogReport, null, 2) + '\n');

async function scan(page, state) {
  const result = await new AxeBuilder({ page }).withTags(tags).analyze();
  receipt.axe = result.testEngine.version;
  for (const rule of result.incomplete) {
    const reasons = receipt.manualReview[rule.id] ??= {};
    for (const node of rule.nodes) {
      const reason = (node.failureSummary ?? 'No summary').split('\n').at(-1).trim();
      reasons[reason] = (reasons[reason] ?? 0) + 1;
    }
  }
  if (result.violations.length) {
    const failures = result.violations.map(({ id, nodes }) => [id, nodes.map(n => [n.target, n.failureSummary])]);
    problems.push({ state, failures });
    console.log(state, JSON.stringify(result.violations.map(v => [v.id, v.nodes.map(n => n.target)])).slice(0, 400));
  }
  receipt.scans.push({
    state, passedRules: result.passes.length, violations: result.violations.length,
    review: result.incomplete.map(({ id }) => id),
  });
}

const active = async (page, module) => {
  await expect(page.locator('main')).toHaveAttribute('data-module-id', module);
  await expect(page.locator('main')).toHaveAttribute('data-module-phase', 'active');
  await expect(page.locator('.module-content').locator('button, input, select, textarea').first()).toBeAttached();
};
const picker = page => page.locator('.module-navigation-picker select');
const open = async (page, module) => {
  await picker(page).selectOption(module);
  await active(page, module);
};
async function reflow(page, state) {
  const metrics = await page.evaluate(() => {
    const doc = document.documentElement;
    const beyond = [...document.querySelectorAll('main *, header *')].filter(node => {
      const rect = node.getBoundingClientRect();
      return rect.width > 1 && (rect.left < -1 || rect.right > innerWidth + 1) &&
        !node.parentElement.closest('[hidden]') && !node.closest('[aria-hidden=true]');
    });
    return {
      overflow: Math.max(doc.scrollWidth - innerWidth, 0),
      content: beyond.slice(0, 5).map(n => [n.tagName, n.className, n.getBoundingClientRect().x]),
      width: innerWidth, heading: document.querySelector('h1').textContent,
    };
  });
  if (metrics.overflow) {
    console.log(state, metrics.overflow, JSON.stringify(metrics.content).slice(0, 160));
    problems.push({ state, metrics });
  }
  return metrics;
}

async function screen(page, name) {
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: join(artifacts, name + '.png') });
}

async function createPage(locale, options = {}) {
  const context = await browser.newContext({
    locale, colorScheme: 'light', reducedMotion: 'reduce', viewport: { width: 1280, height: 800 }, ...options,
  });
  const page = await context.newPage();
  page.setDefaultTimeout(9000);
  page.on('pageerror', error => problems.push({ locale, error: error.message }));
  await page.goto(url);
  await active(page, 'standard');
  await expect(page.locator('html')).toHaveAttribute('lang', locale);
  await expect(page.locator('html')).toHaveAttribute('dir', locale === 'ar' ? 'rtl' : 'ltr');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(10, 20, 39)');
  return page;
}

async function inspectSurfaces(language) {
  const page = await createPage(language);
  try {
    const menu = picker(page);
    const labels = catalogs[language];
    await expect(menu).toHaveAccessibleName(labels.operations.modulePicker);
    await expect(page.getByRole('searchbox')).toHaveAccessibleName(labels.tools.search);
    const options = await menu.locator('option').evaluateAll(nodes => nodes.map(n => [n.value, n.textContent]));
    assert.equal(new Set(options.map(([id]) => id)).size, 25);
    assert.equal(new Set(options.map(([, title]) => title)).size, 25);
    await expect(menu.locator('optgroup')).toHaveCount(4);
    const rows = [];
    for (const [module, title] of options) {
      await open(page, module);
      await expect(page.locator('h1')).toHaveText(title);
      const row = { language, module, widths: [] };
      for (const [width, textSize] of [[1280, 100], [640, 200], [320, 100]]) {
        await page.setViewportSize({ width, height: 800 });
        await page.evaluate(size => { document.documentElement.style.fontSize = size + '%'; }, textSize);
        await expect(page.locator('html')).toHaveCSS('font-size', textSize === 100 ? '16px' : '32px');
        const key = [language, module, width, textSize].join('/');
        const { overflow } = await reflow(page, key);
        row.widths.push([width, textSize, overflow]);
        if (language === 'en' && module === 'standard' && width === 1280) {
          const bounds = await page.locator('.keypad').boundingBox();
          assert.ok(bounds && bounds.y + bounds.height <= 800);
        }
        if (module === 'standard' && width !== 640) await screen(page, [language, module, width].join('-'));
        if (!quick && width !== 640 && (language === 'en' || module === 'standard')) await scan(page, key);
      }
      if (module === 'graph-lab') {
        await page.getByTestId('science-example').click();
        await page.getByTestId('science-run').click();
        await expect(page.locator('.science-output > header > span')).toHaveText(graphLabels[language]);
        await expect(page.locator('.science-legend li')).toHaveCount(2);
        row.graphExactness = graphLabels[language];
      }
      rows.push(row);
    }
    receipt.surfaces.push(...rows);
    console.log(language, rows.length, 'modules inspected');
  } finally { await page.context().close(); }
}

async function keyboard() {
  const page = await createPage('en');
  const labels = catalogs.en;
  const key = code => page.keyboard.press(code);
  const focused = async selector => {
    const locator = page.locator(selector);
    await expect(locator).toBeFocused();
    await expect(locator).toHaveCSS('outline-style', 'solid');
    assert.equal(await locator.evaluate(node => {
      const rect = node.getBoundingClientRect();
      const y = Math.min(innerHeight - 1, Math.max(0, rect.top) + 7);
      return node.contains(document.elementFromPoint(rect.left + rect.width / 2, y));
    }), true, 'Focus obscured at ' + selector);
  };
  try {
    await key('Tab');
    await focused('.skip-navigation');
    await key('Enter');
    await focused('.module-content');
    await key('Shift+Tab');
    await focused('.module-navigation-actions button:last-child');
    await key('Enter');
    await expect(page.locator('main')).toHaveAttribute('data-module-phase', 'terminated');
    await focused('.module-content [role=status] button');
    await key('Enter');
    await active(page, 'standard');
    await focused('.module-content');
    const search = page.getByRole('searchbox');
    await key('Control+k');
    await focused('input[type=search]');
    await key('Shift+Tab');
    await focused('details.settings summary');
    await key('Enter');
    await key('Tab');
    await focused('details.settings label:first-child select');
    await key('Escape');
    await focused('details.settings summary');
    await key('Enter');
    await key('Tab');
    await key('Tab');
    await key('Tab');
    await expect(page.locator('.settings[open]')).toHaveCount(0);
    await focused('input[type=search]');
    await search.fill('zzzz-no-such-module');
    await expect(page.locator('.module-matches [role=status]')).toHaveText(labels.tools.noMatches);
    await key('Enter');
    await active(page, 'standard');
    await key('Escape');
    await expect(search).toHaveValue('');
    await search.fill('algebra');
    await key('ArrowDown');
    await focused('.module-options button:first-child');
    await key('ArrowDown');
    await focused('.module-options button:nth-child(2)');
    await key('ArrowUp');
    await key('Enter');
    await active(page, 'algebra');
    await focused('.module-navigation-picker select');
    await key('Control+k');
    await search.fill('standard');
    await search.dispatchEvent('keydown', { key: 'Enter', isComposing: true });
    await active(page, 'algebra');
    await key('Enter');
    await active(page, 'standard');
    const input = page.locator('.expression-input');
    await input.fill('2/0');
    await expect(page.locator('.key-equals')).toBeEnabled();
    await key('Enter');
    await expect(input).toHaveAttribute('aria-invalid', 'true');
    await expect(input).toHaveAttribute('aria-describedby', /feedback/);
    await expect(input).toHaveAccessibleDescription(await page.locator('#feedback').innerText());
    if (!quick) await scan(page, 'standard/error');
    await input.fill('6*7');
    await key('Enter');
    await expect(page.getByTestId('result')).toHaveText('42');
    await expect(page.getByTestId('result')).toHaveAttribute('aria-live', 'polite');
    await expect(input).toHaveAttribute('aria-invalid', 'false');
    if (!quick) await scan(page, 'standard/keyboard-and-history');
    const remembered = page.getByRole('button', { name: 'Use history expression: 6*7', exact: true });
    await expect(remembered).toHaveAccessibleDescription('42');
    await input.fill('412');
    await remembered.press('Enter');
    await expect(input).toHaveValue('6*7');
    await expect(input).toBeFocused();
    await key('Enter');
    await expect(page.getByTestId('result')).toHaveText('42');
    const tree = await page.locator('.calculator-panel').ariaSnapshot();
    assert.ok(tree.includes(labels.result) && tree.includes(labels.expression) && tree.includes('42'));
    const cdp = await page.context().newCDPSession(page);
    const { nodes } = await cdp.send('Accessibility.getFullAXTree');
    assert.ok(nodes.some(node => node.role.value === 'status' && node.name.value === labels.result &&
      node.properties.some(prop => prop.name === 'live' && prop.value.value === 'polite')));
    receipt.journeys.push('skip-focus', 'end-resume', 'settings-escape-tab', 'search-shortcut-arrows-ime', 'history-recall',
      'error-recovery', 'browser-AX-tree-live-output');
    await open(page, 'graph-lab');
    await page.locator('[data-science-field=expressions]').fill('sin(x)\ncos(x)');
    await page.getByTestId('science-run').click();
    const inspector = page.locator('.science-inspector input');
    await expect(inspector).toHaveAttribute('aria-valuetext', /x .*y /);
    const before = await inspector.getAttribute('aria-valuetext');
    await inspector.press('ArrowRight');
    await expect(inspector).not.toHaveAttribute('aria-valuetext', before);
    const patterns = await page.locator('.science-legend path').evaluateAll(lines =>
      lines.map(line => line.getAttribute('stroke-dasharray')));
    assert.equal(new Set(patterns).size, 2);
    await page.getByTestId('science-chart').screenshot({ path: join(artifacts, 'graph-lab.png') });
    if (!quick) await scan(page, 'graph-lab/two-series');
    receipt.journeys.push('chart-keyboard-inspector', 'series-line-patterns');
  } finally { await page.context().close(); }
}

async function touch() {
  const page = await createPage('pt-BR', { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true });
  try {
    await screen(page, 'pt-BR-touch');
    const bounds = await page.locator('.keypad').boundingBox();
    assert.ok(bounds && bounds.y + bounds.height <= 812);
    const key = name => page.locator('.keypad button[aria-label="' + name + '"]');
    for (const label of ['6', catalogs['pt-BR'].multiply, '7']) await key(label).tap();
    await expect(page.locator('.key-equals')).toBeEnabled();
    await key(catalogs['pt-BR'].calculate).tap();
    await expect(page.getByTestId('result')).toHaveText('42');
    const minHeight = await page.locator('.keypad button, .module-navigation-actions button')
      .evaluateAll(nodes => Math.min(...nodes.map(node => node.getBoundingClientRect().height)));
    assert.ok(minHeight >= 44);
    const search = page.getByRole('searchbox');
    await search.tap();
    await search.fill('algebra');
    await page.locator('.module-options button').first().tap();
    await active(page, 'algebra');
    await search.fill('   DATA   LAB  ');
    await page.locator('.module-options button').first().tap();
    await active(page, 'data-lab');
    receipt.journeys.push('touch-calculation', 'touch-targets-keypad-lifecycle', 'accent-and-space-folding');
  } finally { await page.context().close(); }
}

function ratio(first, second) {
  function light(color) {
    const [r, g, b] = color.match(/[\da-f]{2}/gi).map(v => parseInt(v, 16) / 255)
      .map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.05 + 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  return Math.max(light(first) / light(second), light(second) / light(first));
}

async function themes() {
  const page = await createPage('en');
  try {
    const settings = page.locator('details.settings');
    for (const [theme, os, expected] of [['light', 'dark', '#eff4fb'], ['dark', 'light', '#0a1427'],
      ['oled', 'light', '#000000'], ['system', 'light', '#eff4fb'], ['system', 'dark', '#0a1427']]) {
      await page.emulateMedia({ colorScheme: os });
      await settings.locator('summary').click();
      await settings.locator('select').last().selectOption(theme);
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
      const tokens = await page.evaluate(() => {
        const rootStyle = getComputedStyle(document.documentElement);
        const names = ['background', 'ambient', 'panel', 'display', 'raised', 'key', 'key-hover', 'tint', 'text', 'accent',
          'muted', 'dim', 'error', 'line-prominent', 'ring'];
        return Object.fromEntries(names.map(n => [n, rootStyle.getPropertyValue('--' + n).trim().toLowerCase()
          .replace(/^#(.)(.)(.)$/, '#$1$1$2$2$3$3')]));
      });
      assert.equal(tokens.background, expected);
      const cases = {};
      for (const [name, role, minimum] of [['text', 'text', 4.5], ['secondary', 'muted', 4.5],
        ['focus', 'ring', 3], ['fieldBorders', 'line-prominent', 3], ['error', 'error', 4.5]]) {
        const surfaces = name === 'error' ? ['panel', 'display'] :
          ['background', 'ambient', 'panel', 'display', 'raised', 'key', 'key-hover', 'tint'];
        const value = Math.min(...surfaces.map(bg => ratio(tokens[role], tokens[bg])));
        assert.ok(value >= minimum, [theme, role, value].join('/'));
        cases[name] = Number(value.toFixed(2));
      }
      assert.equal(await page.evaluate(() => [...document.querySelectorAll('*')].every(node => {
        const style = getComputedStyle(node);
        return style.animationName === 'none' && style.transitionDuration === '0s';
      })), true);
      receipt.themes.push({ theme, os, background: tokens.background, minimumContrast: cases });
      if (!quick) await scan(page, theme + '/' + os + '/settings');
      await settings.locator('summary').click();
      if (!quick) await scan(page, theme + '/' + os + '/workspace');
      await screen(page, 'theme-' + theme + '-' + os);
    }
    await page.emulateMedia({ forcedColors: 'active' });
    await page.keyboard.press('Control+k');
    await expect(page.getByRole('searchbox')).toHaveCSS('outline-style', 'solid');
    receipt.journeys.push('system-theme-switch', 'reduced-motion', 'forced-color-focus');
  } finally { await page.context().close(); }
}

const server = await preview({
  root: app, configFile: false, logLevel: 'error', build: { outDir: output }, preview: { host: '127.0.0.1', port: 4318 },
});
const url = server.resolvedUrls.local[0];
let browser;
try {
  browser = await chromium.launch({ channel: process.env.DARS_BROWSER_CHANNEL || undefined });
  receipt.browser = browser.version();
  await keyboard();
  await touch();
  await themes();
  for (const language of languages) await inspectSurfaces(language);
  if (problems.length) await writeFile(join(artifacts, 'failures.json'), JSON.stringify(problems, null, 2));
  assert.equal(problems.length, 0, 'Unexpected findings in the UX matrix');
  const file = join(artifacts, quick ? 'quick.json' : 'audit.json');
  await writeFile(file, JSON.stringify(receipt, null, 2) + '\n');
  console.log('PASS', receipt.scans.length, 'axe scans,', receipt.surfaces.length, 'localized surfaces');
} finally {
  await browser?.close();
  await server.close();
}
