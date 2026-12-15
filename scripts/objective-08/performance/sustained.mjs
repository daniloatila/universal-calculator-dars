// See evidence/objective-02/revision-02/memory-debt.md. Each slot is a separate process and WebView2 profile.
import assert from 'node:assert/strict';
import { build, digest, expect, interval, laboratory, timestamp, wait } from './desktop.mjs';
import { calibrate } from './protocol.mjs';

const pilot = process.argv[2] === 'pilot';
const diagnostic = process.argv[2] === 'renderer';
assert(pilot || diagnostic || process.argv[2] === 'study');
const executable = await build(process.argv[3] ?? (pilot ? '0.9.1' : 'candidate'));
const replicas = pilot && !process.argv.includes('--all-slots') ? 1 : 3;
const cycles = pilot && !process.argv.includes('--history-limit') ? 2 : 20;
const phases = ['loaded','idle','minimized','restored'];
const slots = [];
const workloads = ['control', 'standard', 'mixed'];
for (let replica = 0; replica < replicas; replica++) {
  for (let j = 0; j < 3; j++) slots.push({ replica, workload: workloads[(j + replica) % 3] });
}

const rows = 1024;
const input = Buffer.from(JSON.stringify(Array.from({length: rows}, (_, i) => ({ value: i + 1 }))));
const show = (locator, open) => locator.evaluate((details, flag) => { details.open = flag; }, open);
const click = async locator => {
  await expect(locator).toBeEnabled();
  await locator.evaluate(button => button.click());
};

async function standardRecord(app) {
  const { page } = app;
  const proof = page.locator('.standard-proof');
  await show(proof, true);
  const fields = proof.locator('.calculation-proof-fields');
  await expect(fields).toBeAttached();
  const proofVisibleBytes = Buffer.byteLength(await fields.textContent());
  await show(proof, false);
  // Read diagnostics for the active module only. No heap snapshots or forced garbage collection.
  const ops = page.locator('details.operations');
  await show(ops, true);
  const local = ops.locator('details.local-diagnostics');
  await show(local, true);
  const memory = local.getByTestId('wasm-memory');
  await expect(memory).toBeAttached();
  if (page.workers().length) await expect(memory).toHaveAttribute('data-bytes', /^[1-9]/u);
  const wasm = await memory.getAttribute('data-bytes');
  await show(local, false);
  await show(ops, false);
  return { proofVisibleBytes, wasmBytes: wasm === null ? null : Number(wasm), runtime: await app.metrics() };
}

async function checkedRun(app, id) {
  const action = app.page.getByTestId(id + '-run');
  const result = app.page.getByTestId(id + '-result');
  await expect(app.page.locator('[data-testid="' + id + '-result"][data-canonical]')).toHaveCount(0);
  const before = (await app.metrics()).opened;
  const t0 = performance.now();
  await click(action);
  await expect(result).toHaveAttribute('data-canonical', /.+/u, {timeout: 20000});
  const text = await result.getAttribute('data-canonical');
  const durationMs = performance.now() - t0;
  const value = JSON.parse(text);
  const saved = { durationMs, resultBytes: Buffer.byteLength(text), sha256: digest(text) };
  if (id === 'science') {
    const grid = value.grid;
    assert(grid.z.length >= 8);
    const j = Math.floor(grid.x.length / 2), i = Math.floor(grid.y.length / 2);
    assert(Math.abs(grid.z[i][j] - Math.sin(grid.x[j]) * Math.cos(grid.y[i])) <= 1e-12);
    const canvas = app.page.getByTestId('science-canvas');
    await expect(canvas).toHaveAttribute('data-draws', /^[1-9]/u);
    saved.surface = await canvas.evaluate(c => ({ pixels: c.width * c.height, draws: Number(c.dataset.draws) }));
  } else {
    assert.equal(value.rows, rows);
    assert.equal(value.profile[0].statistics.n, rows);
    assert.equal(value.profile[0].statistics.sum, String(rows * (rows + 1) / 2));
    saved.sourceBytes = input.length;
    saved.sourceSha256 = digest(input);
  }
  await expect.poll(() => app.page.workers().length).toBe(0);
  saved.runtime = await app.metrics();
  assert(saved.runtime.opened > before);
  saved.sample = await app.read();
  return saved;
}

async function load(app, workload) {
  const { page } = app;
  const batch = {};
  if (workload === 'mixed') {
    const menu = page.locator('nav.module-navigation select');
    await menu.selectOption('graph-lab');
    await page.getByTestId('science-operation').selectOption('surface');
    await click(page.getByTestId('science-example'));
    batch.graph = await checkedRun(app, 'science');
    await menu.selectOption('data-lab');
    // Seed the built-in decimal column named "value", then replace the example with the checked synthetic file.
    await click(page.getByTestId('data-lab-example'));
    await page.getByTestId('data-lab-file').setInputFiles({
      name: 'synthetic.json', mimeType: 'application/json', buffer: input,
    });
    batch.data = await checkedRun(app, 'data-lab');
    await menu.selectOption('standard');
  }
  if (workload !== 'control') {
    batch.first = await app.interact('17*3', '51', 'dom');
    batch.second = await app.interact('27*3', '81', 'dom');
  }
  batch.record = await standardRecord(app);
  assert.equal(batch.record.runtime.ui.result, workload === 'control' ? '3/10' : '81');
  assert.equal(batch.record.runtime.ui.canvases, 0);
  assert(batch.record.runtime.ui.historyEntries <= 32);
  return batch;
}

async function phase(apps, name, inspect = false) {
  const hidden = name === 'minimized';
  const start = timestamp();
  const runtime = await Promise.all(apps.map(app => app.metrics()));
  const window = await interval(() => Promise.all(apps.map(app => app.read())), pilot ? 300 : 1000, pilot ? 2 : 6);
  const records = [];
  for (const [i, app] of apps.entries()) {
    const series = window.map(row => row[i]);
    for (const value of series) {
      assert.equal(value.window.state, hidden ? 'minimized' : 'visible');
      assert(value.tree.some(p => p.host));
    }
    const ui = runtime[i].ui;
    assert.equal(ui.moduleId, 'standard');
    assert.equal(ui.modulePhase, hidden ? 'suspended' : 'active');
    // A WebView2 document can remain "visible" while the native host is iconic. Check both actual
    // IsIconic and the host's bridge flag. The consumer must suspend and release its worker.
    assert.equal(ui.nativeMinimized, hidden);
    if (!hidden) assert.equal(ui.visibility, 'visible');
    if (hidden) assert.equal(runtime[i].workers, 0);
    records.push({ start, series, runtime: runtime[i] });
  }
  if (inspect) await Promise.all(records.map(async (record, i) => {
    record.pages = await apps[i].inspect(record.series.at(-1));
  }));
  return records;
}

async function change(apps, name) {
  const hidden = name === 'minimize';
  const statuses = await Promise.all(apps.map(app => app.action(name)));
  for (const status of statuses) assert.equal(status.state, hidden ? 'minimized' : 'visible');
  await Promise.all(apps.map(async app => {
    try {
      await expect(app.page.locator('main')).toHaveAttribute('data-module-phase',
        hidden ? 'suspended' : 'active', { timeout: 8000 });
    } catch (err) {
      console.error(name, (await app.metrics()).ui, (await app.read()).window);
      throw err;
    }
    if (hidden) await expect.poll(() => app.page.workers().length).toBe(0);
    else await expect(app.page.getByTestId('result')).toHaveAttribute('data-canonical', /.+/u);
  }));
}

async function pass(lab, reuse) {
  const name = reuse ? 'warm' : 'fresh';
  const cohort = { name, slots, phases, cycles, pilot, started: timestamp() };
  const save = (section, data) => lab.save(name + '-' + section, data);
  const ambient = async () => { await lab.checkPaused(); return lab.ambient(); };
  const before = await interval(ambient, 1000, pilot ? 2 : 62);
  await save('ambient', before);
  const apps = [];
  const launches = [];
  for (const [i, slot] of slots.entries()) {
    await lab.checkPaused();
    const app = await lab.desktop(executable, reuse?.[i]);
    apps.push(app);
    const window = await app.place(i, slots.length);
    launches.push({ ...slot, window, launch: app.launch });
    console.log(timestamp(), name, slot.workload, i, Math.round(app.launch.firstMs));
  }
  await save('launches', launches);
  const postLaunch = await phase(apps, 'first', true);
  cohort.graphics = await Promise.all(apps.map(app => app.graphics()));
  const ids = postLaunch.flatMap(r => r.series[0].tree.map(p => p.pid));
  assert.equal(new Set(ids).size, ids.length, 'Process trees must not overlap');
  await save('initial', postLaunch);
  // Apply a common suspend/restore transition before settling. New Standard workers can idle out.
  await change(apps, 'minimize');
  await wait(2000);
  await change(apps, 'restore');
  await wait(pilot ? 200 : 15000);
  const controls = [];
  for (let i = 0; i < (pilot ? 1 : 6); i++) controls.push(await phase(apps, 'baseline'));
  await save('controls', controls);
  await save('tolerance', calibrate(controls));
  cohort.beforeCycles = timestamp();

  for (let cycle = 1; cycle <= cycles; cycle++) {
    await lab.checkPaused();
    const data = { cycle, began: timestamp() };
    data.work = await Promise.all(apps.map((app, i) => load(app, slots[i].workload)));
    data.loaded = await phase(apps, 'loaded');
    data.idle = await phase(apps, 'idle');
    await change(apps, 'minimize');
    data.minimized = await phase(apps, 'minimized', cycle % 5 === 0);
    await change(apps, 'restore');
    data.restored = await phase(apps, 'restored', cycle % 5 === 0);
    data.restored.forEach(({ runtime }, i) => {
      assert.equal(runtime.ui.result, data.work[i].record.runtime.ui.result);
      assert.equal(runtime.ui.historyEntries, data.work[i].record.runtime.ui.historyEntries);
    });
    await save('cycle-' + cycle, data);
    console.log(timestamp(), name, cycle, 'restored',
      data.restored.map(r => [r.runtime.workers, r.runtime.ui.historyEntries]));
  }

  cohort.beforeIdle = timestamp();
  // No page/DOM/CDP probes throughout the unloaded interval, only Windows counters.
  const observed = [];
  const idle = await interval(async i => {
    await lab.checkPaused();
    const readings = await Promise.all(apps.map(app => app.read()));
    observed.push(readings);
    if (!readings.every(r => r.window.state === 'visible' && r.tree.some(p => p.host))) {
      await save('interrupted-idle', observed);
      throw new Error('A monitored host left the visible idle state. Inspect the saved idle records.');
    }
    if (!pilot && i % 20 === 0) {
      await save('idle-part-' + i, observed.slice(-20));
      console.log(timestamp(), name, 'idle', i * 15, 'seconds');
    }
    return readings;
  }, pilot ? 1000 : 15000, pilot ? (cycles === 20 ? 16 : 4) : 122);
  await save('quiet', idle);
  cohort.afterIdle = timestamp();
  const final = await phase(apps, 'final', true);
  await save('final', final);
  const closed = [];
  for (const app of apps) closed.push(await app.close());
  await save('close', closed);
  await save('after', await interval(ambient, 1000, pilot ? 2 : 62));
  for (const record of closed) {
    assert.equal(record.after.tree.length, 0);
    assert.equal(record.exitCode, 0);
    assert.equal(record.opened, record.closed);
    assert.equal(record.otherRequests, 0);
  }
  await executable.verify();
  cohort.ended = timestamp();
  await save('complete', cohort);
  console.log(cohort.ended, name, 'complete');
  return apps.map(app => app.profile);
}

await laboratory(pilot ? 'cohort-pilot' : diagnostic ? 'renderer' : 'sustained', async lab => {
  if (diagnostic) {
    const { diagnose } = await import('./renderer.mjs');
    return diagnose(lab, executable, load, change);
  }
  const profiles = await pass(lab);
  await pass(lab, profiles);
});
