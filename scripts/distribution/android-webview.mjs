import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { writeFile } from 'node:fs/promises';

const require = createRequire(new URL('../../apps/web/package.json', import.meta.url));
const { chromium } = require('@playwright/test');
const [port, output] = process.argv.slice(2);
assert(/^\d{1,5}$/.test(port));
const endpoint = `http://127.0.0.1:${port}`;
const until = Date.now() + 30_000;
while (Date.now() < until) {
  const reply = await fetch(endpoint + '/json/version', { signal: AbortSignal.timeout(1_000) }).catch(() => null);
  if (reply?.ok) break;
  await new Promise(resolve => setTimeout(resolve, 250));
}
const browser = await chromium.connectOverCDP(endpoint, { timeout: 10_000 });
try {
  const pages = browser.contexts().flatMap(context => context.pages());
  const page = pages.find(p => {
    const u = new URL(p.url());
    return ['http:', 'https:'].includes(u.protocol) && u.hostname === 'tauri.localhost';
  });
  assert(page, 'No local packaged DARS Android WebView found');
  const expression = page.locator('input[name="expression"]');
  await expression.fill('6*7');
  await expression.press('Enter');
  await page.waitForFunction(() => /\b42\b/.test(document.querySelector('[data-testid=result]')?.textContent || ''));
  await writeFile(output, JSON.stringify({engine:'Android System WebView',version:browser.version(),
    origin:new URL(page.url()).origin,expression:'6*7',result:'42',execution:'installed APK in Android emulator'}, null, 2)+'\n');
} finally {
  await browser.close();
}
