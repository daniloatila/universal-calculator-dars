// Supplemental experiment only. It neither contributes samples nor changes thresholds in the retention study.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { digest, expect, interval, timestamp, wait } from './desktop.mjs';
import { phase, publish, roleMap, source, spread } from './stats.mjs';

async function listeners(page) {
  const remote = await page.context().newCDPSession(page);
  const objectGroup = 'dars-observation';
  const counts = {};
  try {
    for (const expression of ['window','document']) {
      const {result} = await remote.send('Runtime.evaluate', {expression,objectGroup,silent:true});
      const {listeners} = await remote.send('DOMDebugger.getEventListeners', {
        objectId:result.objectId, depth:expression === 'document' ? -1 : 1,
      });
      counts[expression] = listeners.length;
    }
    await remote.send('Runtime.releaseObjectGroup',{objectGroup});
    return {...counts, released:true};
  } catch {
    return {unavailable:true};
  } finally { await remote.detach(); }
}

async function observe(apps) {
  const runtime = await Promise.all(apps.map(async app => {
    // Count attached nodes locally, including text nodes. Do not capture text, object references or snapshots.
    const attached = await app.page.evaluate(() => {
      const walker = document.createTreeWalker(document, NodeFilter.SHOW_ALL);
      let n = 1;
      while (walker.nextNode()) n++;
      return n;
    });
    const reading = await app.metrics();
    const handlers = await listeners(app.page);
    return { attached, ...reading, handlers };
  }));
  const records = await interval(() => Promise.all(apps.map(app => app.read())), 500, 5);
  return Promise.all(apps.map(async (app, i) => {
    const series = records.map(group => group[i]);
    const roles = await app.inspect(series.at(-1));
    return { runtime: runtime[i], roles, series };
  }));
}

export async function diagnose(lab, executable, load, change) {
  const crossover = process.argv[4] === 'observer';
  const split = [true,false,false,true,true,false];
  const metadata = { build: executable.metadata, scriptSha256:digest(await readFile(new URL(import.meta.url))),
    crossover, cycles:crossover ? 20 : 40, disconnectFirst:crossover ? split : split.map(()=>true),
    requestedCollection:crossover ? split.map(()=>true) : split };
  await lab.save('probe',metadata);
  const profiles = [];
  // Prewarm with one complete mixed batch. Fresh and warm Windows processes remain distinct.
  for (let i = 0; i < metadata.requestedCollection.length; i++) {
    await lab.checkPaused();
    const app = await lab.desktop(executable);
    await load(app,'mixed');
    profiles.push(app.profile);
    const closed = await app.close();
    assert.equal(closed.exitCode,0);
    assert.equal(closed.after.tree.length,0);
  }
  const apps = [];
  for (const [i,profile] of profiles.entries()) {
    const app = await lab.desktop(executable,profile);
    await app.place(i,profiles.length);
    apps.push(app);
  }
  await lab.save('launches',apps.map(app=>app.launch));
  await wait(15000);
  await lab.save('start',await observe(apps));
  for (let cycle = 1; cycle <= metadata.cycles; ++cycle) {
    await lab.checkPaused();
    const records = await Promise.all(apps.map(app => load(app,'mixed')));
    await wait(250);
    await change(apps,'minimize');
    await wait(250);
    await change(apps,'restore');
    const statuses = await Promise.all(apps.map(app => app.metrics()));
    assert(statuses.every(r => r.ui.result === '81' && r.ui.historyEntries === Math.min(1+2*cycle,32)));
    await lab.save('cycle-'+cycle,{ records,statuses });
    if (cycle % 5 === 0) console.log(timestamp(),'supplementary cycle',cycle);
    if (cycle % 20 === 0) {
      // Stop input and let the Standard worker idle out in both arms before collecting either reading.
      await wait(15000);
      await expect.poll(() => apps.every(app => app.page.workers().length === 0),{timeout:125000}).toBe(true);
      const before = await observe(apps);
      assert(before.every(o => o.runtime.workers === 0));
      await lab.save('before-'+cycle,before);
      await Promise.all(apps.map((app,i) => metadata.requestedCollection[i] ?
        app.cdp.send('HeapProfiler.collectGarbage') : Promise.resolve()));
      await wait(1500);
      const after = await observe(apps);
      assert(after.every(o => o.runtime.workers === 0));
      await lab.save('after-'+cycle,after);
    }
  }
  // An independent CDP client session can itself hold references. Drop the entire connection
  // before a final controlled collection. No input, reload or application cache reset occurs here.
  for (const [i,app] of apps.entries()) if (metadata.disconnectFirst[i]) await app.reconnect();
  await wait(1500);
  await lab.save('reconnected',await observe(apps));
  await Promise.all(apps.map(app=>app.cdp.send('HeapProfiler.collectGarbage')));
  await wait(1500);
  await lab.save('collected',await observe(apps));
  if (crossover) {
    // Both arms get a third identical collection. This time only the previously
    // connected arm releases its Playwright transport before the collection.
    for (const [i,app] of apps.entries()) if (!metadata.disconnectFirst[i]) await app.reconnect();
    await wait(1500);
    await Promise.all(apps.map(app=>app.cdp.send('HeapProfiler.collectGarbage')));
    await wait(1500);
    await lab.save('all-reconnected',await observe(apps));
  }
  const exits = [];
  for (const app of apps) exits.push(await app.close());
  await lab.save('exits',exits);
  await executable.verify();
}

if (process.argv[2] === 'report') {
  const {read,provenance} = source(process.argv[3]);
  const env = await provenance();
  const probe = await read('probe');
  const starts = await read('launches');
  const exits = await read('exits');
  const sections = probe.crossover ?
    ['start','before-20','after-20','reconnected','collected','all-reconnected'] :
    ['start','before-20','after-20','before-40','after-40','reconnected','collected'];
  const observations = Object.fromEntries(await Promise.all(sections.map(async key => [key,await read(key)])));
  const batches=[];
  for (let n=1; n<=(probe.cycles ?? 40); ++n) {
    const {records,statuses} = await read('cycle-'+n);
    assert.equal(records.length,6);
    assert(records.every(r => r.graph.runtime.workers===0 && r.data.runtime.workers===0));
    assert(statuses.every(r => r.ui.result==='81' && r.ui.historyEntries===Math.min(1+2*n,32)));
    batches.push(...records);
  }
  const sessions = starts.map((launch,i) => {
    assert(launch.warmed && launch.build.exe_sha256 === probe.build.exe_sha256);
    const closed = exits[i];
    assert.equal(closed.exitCode,0);
    assert.equal(closed.opened,closed.closed);
    assert.equal(closed.after.tree.length,0);
    assert.equal(closed.otherRequests,0);
    const points = Object.fromEntries(sections.map(key => {
      const {runtime,roles,series} = observations[key][i];
      const p = phase(series,roleMap([roles]));
      if (key!=='start') {
        assert.equal(runtime.ui.result,'81');
        assert.equal(runtime.ui.historyEntries,32);
      }
      return [key,{attached:runtime.attached,handlers:runtime.handlers,history:runtime.ui.historyEntries,profile:runtime.ui.profile,
        workers:runtime.workers,heap:runtime.heap,dom:runtime.dom, tree:p.tree, renderer:p.renderer,
        graphics:p['gpu-process']}];
    }));
    return {slot:i+1,requestedCollection:probe.requestedCollection[i],
      disconnectFirst:probe.disconnectFirst?.[i] ?? true,webview:launch.webview,
      closedWorkers:closed.closed, residual:closed.after.tree.length, points};
  });
  const sizes = {linearWasmBytes:spread(batches.map(b=>b.record.wasmBytes)),
    proofDisplayBytes:spread(batches.map(b=>b.record.proofVisibleBytes)),
    graphBytes:spread(batches.map(b=>b.graph.resultBytes)),dataBytes:spread(batches.map(b=>b.data.resultBytes))};
  await publish('memory',probe.crossover ? 'observer' : 'renderer',{environment:env,...probe,sizes,sessions});
  for (const s of sessions) console.log(s.slot,s.requestedCollection,
    sections.map(key=>s.points[key].dom.nodes),sections.map(key=>Math.round(s.points[key].renderer.privateBytes/1e6)));
}
