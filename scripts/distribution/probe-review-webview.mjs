import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';

const require = createRequire(new URL('../../apps/web/package.json', import.meta.url));
const { chromium } = require('@playwright/test');
const [directory, mode] = process.argv.slice(2);
assert(['before', 'after', 'reinstalled'].includes(mode));
const profile = join(directory, 'isolated-webview');
const deadline = Date.now() + 30_000;
let browser;
let announcedPort = false;
while (!browser && Date.now() < deadline) {
  try {
    const value = (await readFile(join(profile, 'EBWebView', 'DevToolsActivePort'), 'utf8')).split(/\r?\n/)[0];
    if (/^\d{1,5}$/.test(value) && Number(value) > 0 && Number(value) <= 65535) {
      announcedPort = true;
      browser = await chromium.connectOverCDP('http://127.0.0.1:' + Number(value), {timeout: 900});
    }
  } catch {}
  if (!browser) await delay(100);
}
if (!browser && !announcedPort && process.env.GITHUB_ACTIONS === 'true' && process.env.DARS_REVIEW_HOSTED_MODE === 'gui-diagnostic') {
  console.error('DARS_REVIEW_CDP_UNAVAILABLE: no debugging port advertised within 30 seconds.');
  process.exit(72);
}
assert(browser, 'The isolated packaged WebView did not accept the CDP connection');
try {
  const [context] = browser.contexts();
  const page = context.pages()[0] || await context.waitForEvent('page');
  await page.waitForURL(url => url.hostname === 'tauri.localhost' || url.protocol === 'tauri:');
  await page.locator('details.settings > summary').waitFor();
  const origin = new URL(page.url()).origin;
  const remote = [];
  await context.route('**/*', route => {
    const url = new URL(route.request().url());
    if (['http:', 'https:'].includes(url.protocol) && url.origin !== origin && url.hostname !== 'ipc.localhost') {
      remote.push(url.origin);
      return route.abort();
    }
    return route.continue();
  });
  const appearance = page.locator('details.settings select').nth(1);
  await page.locator('details.settings > summary').click();
  if (mode === 'before') await appearance.selectOption('oled');
  assert.equal(await appearance.inputValue(), 'oled');
  await page.locator('details.settings > summary').click();
  const expression = page.getByRole('textbox', {name:'Expression',exact:true});
  await expression.fill('0.1+0.2');
  await page.getByRole('button', {name:'Calculate',exact:true}).click();
  await page.waitForFunction(() => document.querySelector('[data-testid=result]')?.getAttribute('data-canonical') === '3/10'
    || document.querySelector('[data-testid=result]')?.textContent?.trim() === '0.3');
  assert.equal(await page.getByTestId('result').textContent(), '0.3');
  assert.equal(remote.length, 0);
  const statusProbe = await page.evaluate(async () => {
    const ms = [];
    let state;
    for (let i = 0; i < 11; i++) {
      const start = performance.now();
      state = await window.__TAURI_INTERNALS__.invoke('dars_update', {action:'status', offline:true});
      ms.push(performance.now() - start);
    }
    return {medianMs:[...ms].sort((a,b) => a-b)[5], samplesMs:ms, state};
  });
  assert.equal(statusProbe.state.reason, 'trustUnavailable');
  assert.equal(statusProbe.state.package, 'nsis');
  assert.equal(statusProbe.state.installed, mode === 'before' ? '0.8.99' : '0.9.0');
  if(mode === 'after') await page.screenshot({path:join(directory, 'updated-dars.png')});
  await writeFile(join(directory, 'webview-' + mode + '.json'), JSON.stringify({
    webview:browser.version(), phase:mode, preference:'oled', offlineMath:'0.1+0.2 = 0.3',
    externalRequestsDuringCalculation:remote.length, statusProbe
  },null,2));
} finally {
  await browser.close();
}
