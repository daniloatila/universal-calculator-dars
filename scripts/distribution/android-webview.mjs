import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { writeFile } from 'node:fs/promises';

const require = createRequire(new URL('../../apps/web/package.json', import.meta.url));
const { _android: android } = require('@playwright/test');
const [output] = process.argv.slice(2);
assert.equal(process.env.ANDROID_SERIAL, 'emulator-5554');
// Only the already running review APK is inspected. An Android WebView
// cannot implement browser-wide context and download management commands.
const devices = await android.devices({ host: '127.0.0.1', omitDriverInstall: true });
const device = devices.find(candidate => candidate.serial() === process.env.ANDROID_SERIAL);
assert(device, 'The isolated Android emulator was not discovered');
try {
  const view = await device.webView({ pkg: 'io.github.daniloatila.dars', timeout: 30_000 });
  const page = await view.page();
  await page.waitForURL(url => ['http:', 'https:'].includes(url.protocol) && url.hostname === 'tauri.localhost');
  const expression = page.locator('input[name="expression"]');
  await expression.fill('6*7');
  await expression.press('Enter');
  await page.waitForFunction(() => /\b42\b/.test(document.querySelector('[data-testid=result]')?.textContent || ''));
  const version = await page.evaluate(() => navigator.userAgent.match(/Chrome\/([\d.]+)/)?.[1]);
  assert(version, 'The installed System WebView should report a Chromium version');
  const geometry = await expression.evaluate(field => {
    const rect = field.getBoundingClientRect();
    return {width: innerWidth, height: innerHeight, pixel_ratio: devicePixelRatio,
      tap_x_css: rect.left + rect.width / 2, tap_y_css: rect.top + rect.height / 2};
  });
  assert(geometry.tap_x_css > 0 && geometry.tap_x_css < geometry.width);
  assert(geometry.tap_y_css > 0 && geometry.tap_y_css < geometry.height);
  await writeFile(output, JSON.stringify({engine:'Android System WebView',version,
    origin:new URL(page.url()).origin,expression:'6*7',result:'42',viewport_css:geometry,
    execution:'installed APK in Android emulator'}, null, 2)+'\n');
} finally {
  await device.close();
}
