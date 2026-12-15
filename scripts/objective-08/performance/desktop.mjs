// Objective 08. Private local measurements only, using native Windows counters and checked desktop binaries.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, readFile, readdir, stat, unlink, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { cpus, release, totalmem } from 'node:os';
import { basename, join } from 'node:path';
import { createInterface } from 'node:readline';
import { setTimeout as wait } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const here = fileURLToPath(new URL('.', import.meta.url));
const requireWeb = createRequire(join(root, 'apps/web/package.json'));
const { chromium, expect } = requireWeb('@playwright/test');
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const sampler = join(root, 'benchmarks/windows-process-sampler.ps1');
const observer = join(here, 'observe.ps1');
export { expect, wait, digest };
export const timestamp = () => new Date().toISOString();

export async function build(version) {
  const old = ['0.9.0', '0.9.1'].includes(version);
  assert(old || version === 'candidate');
  const objective = old ? 'objective-07' : 'objective-08';
  const revision = version === '0.9.1' ? 'revision-01' : '';
  const receipt = !old && process.env.DARS_RECEIPT ||
    join(root, 'evidence', objective, revision, 'windows/hosted-executable.json');
  const info = JSON.parse(await readFile(receipt, 'utf8'));
  const file = !old && process.env.DARS_EXE || join(root, 'artifacts', objective,
    'windows-review-' + info.artifact_id, 'package/dars-desktop.exe');
  assert.equal(basename(file), 'dars-desktop.exe');
  assert.equal(info.target, 'windows-x64');
  assert.equal(info.repository, 'daniloatila/universal-calculator-dars');
  assert.equal(info.windows_job_conclusion, 'success');
  if (old) assert.equal(info.exe_version, version);
  const verify = async () => assert.equal(digest(await readFile(file)), info.exe_sha256);
  await verify();
  const { commit, run_id, artifact_id, exe_version, exe_sha256, exe_bytes } = info;
  return { file, verify, metadata: { commit, run_id, artifact_id, exe_version, exe_sha256, exe_bytes } };
}

async function instrument(path) {
  let id = 0;
  const proc = spawn('pwsh.exe', ['-NoLogo','-NoProfile','-NonInteractive','-File',path],
    { windowsHide: true, stdio: ['pipe','pipe','inherit'] });
  const lines = createInterface({ input: proc.stdout, crlfDelay: Infinity });
  const pending = new Map();
  const ticket = key => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Sampler timeout: ' + key)), 30000);
    pending.set(key, result => {
      pending.delete(key);
      clearTimeout(timer);
      if (result.error) reject(new Error(result.error));
      else resolve(result.result ?? result.ready);
    });
  });
  const ready = ticket(0);
  lines.on('line', line => {
    const result = JSON.parse(line);
    pending.get(result.id ?? 0)?.(result);
  });
  proc.on('exit', () => { for (const f of pending.values()) f({error: 'Sampler ended'}); });
  assert(await ready);
  function invoke(action, pid, data) {
    const out = ticket(++id);
    proc.stdin.write(JSON.stringify({id, action, pid, ...data}) + '\n');
    return out;
  }
  invoke.end = () => proc.stdin.end();
  return invoke;
}

export async function directoryBytes(path) {
  let bytes = 0;
  for (const e of await readdir(path, { recursive: true, withFileTypes: true })) {
    if (e.isFile()) {
      try { bytes += (await stat(join(e.parentPath, e.name))).size; }
      catch (err) { if (err.code !== 'ENOENT') throw err; }
    }
  }
  return bytes;
}

// Schedule from start time, rather than accumulating the duration of each Windows query.
export async function interval(read, periodMs, count) {
  const start = performance.now();
  const out = [];
  for (let i = 0; i < count; ++i) {
    const remaining = start + i * periodMs - performance.now();
    if (remaining > 0) await wait(Math.ceil(remaining));
    out.push(await read(i));
  }
  return out;
}

export async function laboratory(name, task) {
  assert.equal(process.platform, 'win32');
  assert.equal(process.arch, 'x64');
  const base = join(root, 'artifacts/objective-08/performance');
  await mkdir(base, { recursive: true });
  const run = await mkdtemp(join(base, name + '-'));
  const environment = {
    began: timestamp(), label: basename(run), platform: 'Windows x64', os: release(),
    node: process.version, playwright: requireWeb('@playwright/test/package.json').version,
    cpu: cpus()[0].model, logical: cpus().length,
    totalBytes: totalmem(), sourceHashes: {},
  };
  for (const file of [sampler, observer, fileURLToPath(import.meta.url),
    join(here, 'protocol.mjs'), join(here, 'stats.mjs'), process.argv[1]]) {
    if (!file || file === '-') continue;
    environment.sourceHashes[basename(file)] = digest(await readFile(file));
  }
  const save = async (label, data) => writeFile(join(run, label + '.json'), JSON.stringify(data));
  async function checkPaused() {
    try { await stat(join(run, 'STOP')); }
    catch (err) { if (err.code === 'ENOENT') return; throw err; }
    await save('paused', { time: timestamp() });
    throw new Error('Stopped at a safe checkpoint. This run is incomplete.');
  }
  await save('environment', environment);
  console.log(environment.began, environment.label);
  const [native, observe] = await Promise.all([instrument(sampler), instrument(observer)]);
  const active = new Set();
  const ambient = () => native('sample', 0);

  async function desktop(binary, reuse) {
    const profile = reuse ?? await mkdtemp(join(run, 'profile-'));
    const portFile = join(profile, 'EBWebView/DevToolsActivePort');
    if (reuse) {
      assert(reuse.startsWith(join(run, 'profile-')));
      try { await unlink(portFile); } catch (err) { if (err.code !== 'ENOENT') throw err; }
    }
    const profileBefore = await directoryBytes(profile);
    const begin = performance.now();
    const proc = spawn(binary.file, [], {
      cwd: run, stdio: 'ignore',
      env: { ...process.env, WEBVIEW2_USER_DATA_FOLDER: profile,
        WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: '--remote-debugging-port=0 --lang=en-US' },
    });
    const pid = proc.pid;
    assert(pid);
    let browser;
    let placed = false;
    const action = name => (placed ? observe : native)(name, pid);
    const tracked = { opened: 0, closed: 0, otherRequests: 0 };
    const read = async () => {
      let sample = await native('sample', pid);
      const interrupted = [];
      // A short-lived helper may leave the process snapshot before Windows opens its handle.
      // Keep the failed observation and immediately acquire a complete contemporaneous tree.
      while (sample.tree.some(p => p.error) && interrupted.length < 2) {
        interrupted.push(sample);
        sample = await native('sample', pid);
      }
      if (interrupted.length) sample.interrupted = interrupted;
      if (placed && sample.tree.some(p => p.host)) {
        sample.inferredWindow = sample.window;
        sample.window = await action('window');
      }
      return sample;
    };
    async function close() {
      if (proc.exitCode === null) await action('close');
      await expect.poll(() => proc.exitCode, {timeout: 12000}).not.toBeNull();
      const exit = performance.now();
      await expect.poll(async () => (await read()).tree.length, {timeout: 12000}).toBe(0);
      const after = await read();
      const residualWaitMs = performance.now() - exit;
      await browser?.close().catch(() => {});
      active.delete(close);
      return { exitCode: proc.exitCode, residualWaitMs, after, ...tracked, profileBefore,
        profileAfter: await directoryBytes(profile) };
    }
    active.add(close);
    let port;
    while (performance.now() - begin < 15000 && proc.exitCode === null && !port) {
      try {
        const first = (await readFile(portFile, 'utf8')).split(/\s+/u)[0];
        if (/^\d{1,5}$/u.test(first) && Number(first) > 0 && Number(first) <= 65535) port = first;
      } catch (err) { if (!['ENOENT','EBUSY'].includes(err.code)) throw err; }
      if (!port) await wait(35);
    }
    assert(port, 'No isolated WebView2 session');
    const portMs = performance.now() - begin;
    browser = await chromium.connectOverCDP('http://127.0.0.1:' + port);
    const [context] = browser.contexts();
    const trackRequest = req => {
      const url = new URL(req.url());
      if (/^https?:$/u.test(url.protocol) && url.hostname !== 'tauri.localhost') ++tracked.otherRequests;
    };
    context.on('request', trackRequest);
    let page = context.pages()[0] ?? await context.waitForEvent('page');
    const watch = w => { ++tracked.opened; w.once('close', () => ++tracked.closed); };
    page.workers().forEach(watch);
    page.on('worker', watch);
    const input = page.getByRole('textbox', { name: 'Expression', exact: true });
    const calculate = page.getByRole('button', { name: 'Calculate', exact: true });
    const result = page.getByTestId('result');
    await expect(input).toBeVisible({timeout: 12000});
    assert.equal(new URL(page.url()).hostname, 'tauri.localhost');
    const visibleMs = performance.now() - begin;
    const startup = await read();
    const checked = await interact('0.1+0.2', '0.3');
    const firstMs = performance.now() - begin;
    const firstResult = await read();
    let cdp = await context.newCDPSession(page);
    async function reconnect() {
      // Supplemental diagnostic only. Disconnect the observer from an idle test host, then
      // independently confirm that both the native process and its original document survived.
      assert(!page.workers().length);
      const origin = await page.evaluate(() => performance.timeOrigin);
      await browser.close();
      await wait(500);
      assert.equal(proc.exitCode, null);
      browser = await chromium.connectOverCDP('http://127.0.0.1:' + port);
      const [next] = browser.contexts();
      next.on('request', trackRequest);
      page = next.pages()[0] ?? await next.waitForEvent('page');
      assert.equal(new URL(page.url()).hostname, 'tauri.localhost');
      assert.equal(await page.evaluate(() => performance.timeOrigin), origin);
      assert(!page.workers().length);
      page.on('worker', watch);
      cdp = await next.newCDPSession(page);
    }
    const launch = { build: binary.metadata, portMs, visibleMs, checked, firstMs,
      webview: browser.version(), startup, firstResult, warmed: Boolean(reuse) };
    async function interact(expression, expected, method = 'click') {
      const t0 = performance.now();
      await input.fill(expression);
      const t1 = performance.now();
      let disabledBefore, readyMs;
      if (method === 'click') await calculate.click();
      else if (method === 'enter') await input.press('Enter');
      else if (method === 'dom') {
        // Returning from a tool can remount Standard before its worker is ready.
        // DOM .click() on a disabled button is a no-op. Do not count that as a submitted calculation.
        disabledBefore = await calculate.isDisabled();
        await expect(input).toHaveValue(expression);
        await expect(calculate).toBeEnabled({ timeout:15000 });
        readyMs = performance.now() - t1;
        await calculate.evaluate(button => {
          if (button.disabled) throw new Error('Calculator became unavailable before dispatch');
          button.click();
        });
      }
      else throw new Error('Unknown action');
      const t2 = performance.now();
      await expect(result).toHaveText(expected);
      const end = performance.now();
      if (method === 'dom') await expect(result).toHaveAttribute('data-canonical',expected);
      return { fillMs: t1 - t0, submitMs: t2 - t1, verifyMs: end - t2, totalMs: end - t0,
        disabledBefore, readyMs };
    }
    const identities = new Map();
    async function inspect(sample) {
      const keys = new Map(sample.tree.map(p => [p.pid, p.pid + ':' + p.creation]));
      const roles = [...keys.values()].some(key => !identities.has(key));
      const scan = await observe('inspect', pid, { ids: [...keys.keys()], roles, pages: true });
      for (const item of scan.items) {
        const key = keys.get(item.pid);
        if (item.role !== 'auxiliary') identities.set(key, item.role);
        else item.role = identities.get(key) ?? item.role;
      }
      return scan;
    }
    const place = async (index, count) => {
      const value = await observe('place', pid, {index, count});
      placed = true;
      return value;
    };
    async function metrics() {
      const ui = await page.evaluate(() => ({
        ...document.querySelector('main').dataset, visibility: document.visibilityState,
        nativeMinimized: window.__DARS_WINDOW_MINIMIZED__,
        historyEntries: document.querySelectorAll('.history-entry').length,
        result: document.querySelector('[data-testid="result"]')?.dataset.canonical ?? null,
        canvases: document.querySelectorAll('canvas').length,
        width: innerWidth, height: innerHeight, scale: devicePixelRatio,
      }));
      return { ui, workers: page.workers().length, ...tracked,
        heap: await cdp.send('Runtime.getHeapUsage'), dom: await cdp.send('Memory.getDOMCounters') };
    }
    async function graphics() {
      const remote = await browser.newBrowserCDPSession();
      try {
        const { gpu } = await remote.send('SystemInfo.getInfo');
        const renderer = gpu.auxAttributes?.glRenderer || '';
        return { vendor: renderer.match(/Intel|NVIDIA|AMD|SwiftShader|Microsoft/u)?.[0] ?? 'other',
          api: renderer.match(/Direct3D\d+|Vulkan|OpenGL/u)?.[0] ?? 'other',
          compositing: gpu.featureStatus?.gpu_compositing, rasterization: gpu.featureStatus?.rasterization,
          canvas: gpu.featureStatus?.['2d_canvas'] };
      } finally { await remote.detach(); }
    }
    return { profile, get page() { return page; }, get cdp() { return cdp; },
      read, launch, interact, inspect, place, action, metrics, graphics, reconnect, close };
  }
  try {
    await task({ save, ambient, desktop, environment, checkPaused });
    environment.finished = timestamp();
    await save('environment', environment);
  } catch (err) {
    await save('interrupted', {utc:timestamp(), error:err.name, openHosts:active.size});
    throw err;
  } finally {
    for (const close of active) await close().catch(err => console.error(err.message));
    native.end();
    observe.end();
  }
}
