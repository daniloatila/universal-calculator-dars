// Diagnostic crossover. The two branches differ only in how Node confirms the exact expected text.
import assert from 'node:assert/strict';
import { build, expect, laboratory } from './desktop.mjs';
import { source, spread, publish, round } from './stats.mjs';

async function measure(page, observation, number) {
  const input = page.getByRole('textbox', {name: 'Expression', exact: true});
  const calculate = page.getByRole('button', {name: 'Calculate', exact: true});
  const result = page.getByTestId('result');
  const expected = String(number * 3);
  const start = performance.now();
  await input.fill(number + '*3');
  await calculate.click();
  const afterClick = performance.now();
  if (observation === 'expect') {
    await expect(result).toHaveText(expected);
  } else {
    const found = await result.evaluate((el, wanted) => {
      if (el.textContent === wanted) return el.textContent;
      return new Promise((resolve, reject) => {
        const watcher = new MutationObserver(() => {
          if (el.textContent !== wanted) return;
          watcher.disconnect();
          clearTimeout(timeout);
          resolve(el.textContent);
        });
        const timeout = setTimeout(() => {
          watcher.disconnect();
          reject(new Error('Result was never presented'));
        }, 5000);
        watcher.observe(el, {childList: true, characterData: true, subtree: true});
      });
    }, expected);
    assert.equal(found, expected);
  }
  const end = performance.now();
  return { observation, totalMs: round(end - start), verifyMs: round(end - afterClick),
    throughClickMs: round(afterClick - start) };
}

async function run() {
  const a = await build('0.9.0'), b = await build('0.9.1');
  await laboratory('verification', async ({save,desktop}) => {
    for (let pair = 0; pair < 6; pair++) {
      for (const [index, binary] of (pair % 2 ? [b,a] : [a,b]).entries()) {
        const app = await desktop(binary);
        const readings = [];
        await new Promise(resolve => setTimeout(resolve, 4000));
        const before = await app.read();
        for (let i = 0; i < 24; i++) {
          readings.push(await measure(app.page, (i + pair) % 2 ? 'observer' : 'expect', i + 7));
        }
        const after = await app.read();
        const runtime = await app.metrics();
        const closed = await app.close();
        await binary.verify();
        await save('session-' + pair + '-' + index, { launch: app.launch, before, readings, after, runtime, closed });
        console.log(pair+1, binary.metadata.exe_version, runtime.ui.result);
      }
    }
  });
}

async function report(run) {
  const { read, provenance } = source(run);
  const environment = await provenance();
  const builds = {};
  const sessions = [];
  const summary = [];
  for (let pair = 0; pair < 6; pair++) {
    for (const index of [0,1]) {
      const data = await read('session-' + pair + '-' + index);
      const {launch, runtime, closed, readings} = data;
      const version = launch.build.exe_version;
      builds[version] = launch.build;
      assert.equal(runtime.ui.result, '90');
      assert.equal(runtime.ui.historyEntries, 25);
      assert.equal(closed.exitCode, 0);
      assert.equal(closed.after.tree.length, 0);
      assert.equal(closed.otherRequests, 0);
      assert.equal(closed.opened, closed.closed);
      assert.equal(readings.length, 24);
      sessions.push({ pair: pair + 1, position: index + 1, version, webview: launch.webview,
        profile: runtime.ui.profile, readings });
    }
  }
  for (const version of Object.keys(builds)) for (const observation of ['expect','observer']) {
    const rows = sessions.filter(s => s.version === version)
      .flatMap(s => s.readings.filter(x => x.observation === observation));
    assert.equal(rows.length, 72);
    summary.push({ version, observation, totalMs: spread(rows.map(r => r.totalMs)),
      throughClickMs: spread(rows.map(r => r.throughClickMs)), verifyMs: spread(rows.map(r => r.verifyMs)),
      verificationAtLeast20ms: rows.filter(x => x.verifyMs >= 20).length });
  }
  await publish('performance', 'verification', { protocol: 'verification.mjs', builds, environment, summary, sessions });
  console.log(summary);
}

if (process.argv[2]) await report(process.argv[2]);
else await run();
