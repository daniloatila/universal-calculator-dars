// Run with Node on Windows x64. One visible executable at a time. Pilot outputs never enter the analysis.
import assert from 'node:assert/strict';
import { build, interval, laboratory, timestamp, wait } from './desktop.mjs';

const mode = process.argv[2];
assert(['pilot', 'history', 'candidate', 'single'].includes(mode));
const pilot = mode === 'pilot';
const long = mode === 'single';
const review = mode === 'candidate' || long;
const left = await build(review ? '0.9.1' : '0.9.0');
const right = await build(review ? 'candidate' : '0.9.1');
const count = pilot ? 1 : long ? 3 : 6;
const ambientCount = long ? 62 : pilot ? 2 : 6;

async function instrument(page) {
  await page.evaluate(() => {
    const events = [];
    let pending;
    const start = () => { pending = { start: performance.now() }; };
    document.addEventListener('click', e => { if (e.target.closest('.key-equals')) start(); }, true);
    document.addEventListener('keydown', e => { if (e.key === 'Enter') start(); }, true);
    const output = document.querySelector('[data-testid="result"]');
    const observer = new MutationObserver(() => {
      if (!pending || !output.dataset.canonical) return;
      const event = pending;
      event.value = output.dataset.canonical;
      event.domMs = performance.now() - event.start;
      pending = undefined;
      events.push(event);
      requestAnimationFrame(() => { event.frameMs = performance.now() - event.start; });
    });
    observer.observe(output, {attributes: true, attributeFilter: ['data-canonical']});
    window.takeBatch = () => events.splice(0);
  });
}

async function batch(app, method, offset) {
  const timings = [];
  for (let i = 0; i < 12; i++) {
    const n = 7 + offset + i;
    timings.push(await app.interact(n + '*3', String(n * 3), method));
  }
  await wait(75);
  const events = await app.page.evaluate(() => window.takeBatch());
  assert.deepEqual(events.map(e => e.value), timings.map((_, i) => String((7 + offset + i) * 3)));
  return timings.map((row, i) => ({...row, ...events[i]}));
}

async function run(app, data) {
  const { read, metrics, inspect, page } = app;
  data.launch = app.launch;
  data.standardVisible = await interval(read, 1000, pilot ? 2 : long ? 62 : 6);
  data.firstIdle = await metrics();
  data.pages = await inspect(data.standardVisible.at(-1));
  if (long) {
    data.graphics = await app.graphics();
    return;
  }
  await instrument(page);
  data.standard = await batch(app, 'click', 0);
  data.standardIdle = await interval(read, 1000, pilot ? 2 : 6);
  data.after = await metrics();
  data.keyboard = await batch(app, 'enter', 12);
  data.status = await page.evaluate(async () => {
    const {state, reason} = await window.__TAURI_INTERNALS__.invoke('dars_update', {action: 'status', offline: true});
    return { state, reason };
  });
  if (review || pilot) {
    const ops = page.locator('details.operations > summary');
    await ops.click();
    await page.locator('.operations-profile select').selectOption('ultra_light');
    await ops.click();
    await app.cdp.send('Emulation.setCPUThrottlingRate', {rate: 4});
    data.limited = await metrics();
    data.throttled = await batch(app, 'click', 24);
    await app.cdp.send('Emulation.setCPUThrottlingRate', {rate: 1});
  }
}

await laboratory(mode, async ({ save, ambient, desktop, checkPaused }) => {
  const backdrop = async () => { await checkPaused(); return ambient(); };
  for (let pair = 0; pair < count; pair++) {
    const order = long ? [right] : pair % 2 ? [right, left] : [left, right];
    for (const [position, binary] of order.entries()) {
      const label = 'session-' + pair + '-' + position;
      const data = { began: timestamp(), mode, pair, position };
      try {
        data.before = await interval(backdrop, 1000, ambientCount);
        const app = await desktop(binary);
        try { await run(app, data); }
        finally { data.closed = await app.close(); }
        data.afterClose = await interval(backdrop, 1000, ambientCount);
        assert.equal(data.closed.exitCode, 0);
        assert.equal(data.closed.after.tree.length, 0);
        await binary.verify();
        data.finished = timestamp();
        console.log(label, binary.metadata.exe_version, Math.round(data.launch.firstMs),
          ...(data.standard ?? []).map(r => Math.round(r.totalMs)));
      } finally { await save(label, data); }
    }
  }
});
