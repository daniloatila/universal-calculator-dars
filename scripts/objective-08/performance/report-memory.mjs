// Reduce private per-process time series to anonymous Windows process groups and reproducible same-phase decisions.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { source, publish, roleMap, phase, pages, system, median, spread, mapKeys,
  byRole, cpu, round, sum, processCounters, root } from './stats.mjs';
import { digest } from './desktop.mjs';
import { calibrate, values, pattern, counters, windows, tolerance } from './protocol.mjs';

const { read, provenance } = source(process.argv[2]);
const environment = await provenance();
const cohorts = [];
const phases = ['loaded','idle','minimized','restored'];
const build = {};
const roles = ['tree','host','helpers','browser','renderer','gpu-process','crashpad-handler','utility'];
const workloads = ['control','standard','mixed'];
const phaseColumns = ['elapsedMs','profile','workers','documentVisibility','jsUsed','jsCapacity',
  'embedderHeapUsed','storage','domNodes','domListeners','canvas','history','roleCounters'];
const seriesColumns = [...processCounters,'totalCpuMs'];

async function witness(name, config) {
  let contents;
  try {
    contents = await readFile(join(root, 'artifacts/objective-08/performance', process.argv[2], 'witness-' + name + '.jsonl'));
  } catch (err) {
    if (err.code === 'ENOENT') return null;
    throw err;
  }
  const entries = contents.toString().trim().split(/\r?\n/u).map(line => JSON.parse(line));
  const exits = entries.filter(e => e.event === 'exit');
  assert.equal(entries[0].event,'started');
  assert.equal(entries[0].count,9);
  assert.equal(entries.at(-1).event,'finished');
  assert.equal(entries.at(-1).count,0);
  assert.deepEqual(exits.map(e => e.slot).toSorted((a,b) => a-b), [1,2,3,4,5,6,7,8,9]);
  for (const e of exits) {
    assert.equal(e.code,0);
    assert(Date.parse(e.ended) >= Date.parse(config.afterIdle));
    assert(Date.parse(e.ended) <= Date.parse(config.ended));
  }
  return { hash:digest(contents), started:entries[0].utc, finished:entries.at(-1).utc,
    heartbeats:entries.filter(e => e.event === 'heartbeat').length,
    exits:exits.map(e => ({slot:e.slot,utc:e.ended,exitCode:e.code})) };
}
function runtimeRecord(ps, map) {
  const { series, runtime: r } = ps;
  const groups = roles.map(role => {
    const trees = series.map(sample => byRole(sample, map, role));
    return seriesColumns.map(key => key === 'totalCpuMs' ?
      round(cpu(series, map, role).oneLogicalPct * (series.at(-1).timeMs - series[0].timeMs) / 100) :
      median(trees.map(tree => sum(tree.map(p => p[key])))));
  });
  return [round(series.at(-1).timeMs - series[0].timeMs),r.ui.profile,r.workers,r.ui.visibility,
    r.heap.usedSize,r.heap.totalSize,r.heap.embedderHeapUsedSize,r.heap.backingStorageSize,
    r.dom.nodes,r.dom.jsEventListeners,r.ui.canvases,r.ui.historyEntries,groups];
}

function inventory(series, map) {
  const identity = p => p.pid + ':' + p.creation;
  const ids = new Set(series.flatMap(s => s.tree.map(identity)));
  return [...ids].map(id => {
    const rows = series.map(s => s.tree.find(p => identity(p) === id)).filter(Boolean);
    const first = rows[0], end = rows.at(-1);
    assert(rows.every(x => !x.error));
    return { role: map.get(first.pid) || 'unclassified', samples: rows.length,
      cpuMs: (end.cpu100ns - first.cpu100ns) / 10000,
      ...mapKeys(processCounters, key => spread(rows.map(p => p[key]))) };
  });
}

function describe(record, map) {
  const {series, runtime} = record;
  return { ...phase(series, map, roles), runtime, pages: record.pages && pages(record.pages) };
}

// Separate helper roles for the same five-cycle windows as the primary test.
// Heap, DOM and input-derived values are point observations per cycle, not per Windows sample.
function roleWindows(runs,index,map) {
  return mapKeys(phases,p => [5,10,15].map(start => {
    const window = runs.slice(start,start+5).map(c => c[p][index]);
    const groups = ['renderer','gpu-process','browser','utility'];
    const medians = phase(window.flatMap(x=>x.series),map,groups);
    return { firstCycle:start+1,lastCycle:start+5,
      commitBytes:mapKeys(groups,group => medians[group].privateBytes),
      privateResidentBytes:mapKeys(groups,group => medians[group].privateWorkingSetBytes),
      heapUsedBytes:median(window.map(x=>x.runtime.heap.usedSize)),
      backingStorageBytes:median(window.map(x=>x.runtime.heap.backingStorageSize)),
      nodes:median(window.map(x=>x.runtime.dom.nodes)),
      listeners:median(window.map(x=>x.runtime.dom.jsEventListeners)),
      history:median(window.map(x=>x.runtime.ui.historyEntries)) };
  }));
}

function batch(work) {
  const tool = entry => entry && {
    durationMs:round(entry.durationMs), resultBytes:entry.resultBytes, resultSha256:entry.sha256,
    sourceBytes:entry.sourceBytes, sourceSha256:entry.sourceSha256, surface:entry.surface,
    idleWorkers:entry.runtime.workers, heap:entry.runtime.heap,
    tree:values([entry.sample])['tree.privateBytes'],
  };
  return { proofVisibleBytes: work.record.proofVisibleBytes, wasmBytes:work.record.wasmBytes,
    readiness:[work.first,work.second].filter(Boolean).map(x => ({
      disabledBefore:x.disabledBefore, readyMs:round(x.readyMs) })),
    graph:tool(work.graph), data:tool(work.data) };
}

async function cohort(name) {
  const get = key => read(name + '-' + key);
  const config = await get('complete');
  const {cycles, slots} = config;
  assert.equal(cycles, 20);
  assert.equal(config.pilot, false);
  assert.equal(slots.length, 9);
  assert.deepEqual(config.phases, phases);
  const baseline = await get('controls');
  const precommitted = await get('tolerance');
  assert.deepEqual(calibrate(baseline), precommitted);
  const initial = await get('initial');
  const launch = await get('launches');
  const runs = [];
  for (let i = 1; i <= cycles; i++) runs.push(await get('cycle-' + i));
  const unavailable = [];
  function noteMissing(sample, label) {
    if (!sample.tree.some(p => p.error)) return;
    unavailable.push({ ...label, processes: sample.tree.length,
      failures:sample.tree.filter(p => p.error).map(p => ({group:p.host?'host':'helpers',win32:p.error})) });
  }
  for (const c of runs) for (const phase of phases) {
    for (const [slot, snapshot] of c[phase].entries()) {
      snapshot.series = snapshot.series.filter((sample, i) => {
        const label = {cycle:c.cycle,slot:slot+1,phase,ordinal:i+1};
        for (const lost of sample.interrupted ?? []) noteMissing(lost, {...label, retried:true});
        noteMissing(sample, {...label,retried:false});
        return !sample.tree.some(p => p.error);
      });
      // A missing helper has unknown usage. Never fill it with a zero or substitute a different phase.
      assert.equal(snapshot.series.length, 6);
    }
  }
  const quiet = await get('quiet');
  const final = await get('final');
  const closed = await get('close');
  const ambient = system(await get('ambient'));
  const after = system(await get('after'));
  assert(ambient.elapsedMs >= 60000 && after.elapsedMs >= 60000);
  const windowsBySession = slots.map((_, i) =>
    mapKeys(phases, p => windows(runs.map(c => c[p][i]))));
  const matchedTolerance = mapKeys(phases, p => mapKeys(counters, key => {
    const control = slots.flatMap(({workload}, i) => {
      if (workload !== 'control') return [];
      const values = windowsBySession[i][p].map(v => v[key]);
      return values;
    });
    assert.equal(control.length, 9);
    return tolerance(control);
  }));
  const sessions = slots.map(({workload,replica}, i) => {
    const start = launch[i].launch;
    if (!build.commit) Object.assign(build, start.build);
    assert.deepEqual(build, start.build);
    assert.equal(start.warmed, name === 'warm');
    assert.equal(closed[i].profileBefore > 0, name === 'warm');
    const records = runs.flatMap(c => phases.map(p => c[p][i]));
    const map = roleMap([initial[i].pages, ...records.map(r => r.pages), final[i].pages]);
    const idle = quiet.map(row => row[i]);
    const stable = baseline.flatMap(group => group[i].series);
    const span = idle.at(-1).timeMs - idle[0].timeMs;
    assert(span >= 1800000);
    assert(idle.every(row => row.window.state === 'visible'));
    assert.equal(final[i].runtime.workers, 0);
    assert.equal(final[i].runtime.opened, final[i].runtime.closed);
    assert.equal(closed[i].after.tree.length, 0);
    assert.equal(closed[i].opened, closed[i].closed);
    const sampleRows = [start.startup,start.firstResult,...initial[i].series,...stable,
      ...records.flatMap(record => record.series),...idle,...final[i].series];
    const ref = values(stable);
    const finalValues = values(final[i].series);
    const decisions = mapKeys(counters, key => {
      const threshold = precommitted[key].toleranceBytes;
      const delta = finalValues[key] - ref[key];
      return { baselineBytes:ref[key], finalIdleBytes:finalValues[key], deltaBytes:delta, recovered:delta <= threshold,
        ...mapKeys(phases, phase => {
          const values = windowsBySession[i][phase].map(w => w[key]);
          const test = pattern(values, threshold);
          const sensitivity = pattern(values, matchedTolerance[phase][key]);
          const centered = pattern(values, precommitted[key].centeredToleranceBytes ?? threshold);
          return { ...test, boundedMatched:sensitivity.bounded, increasingMatched:sensitivity.increasing,
            increasingCentered:centered.increasing };
        }) };
    });

    const {opened, closed:exited, exitCode, otherRequests, after, profileBefore, profileAfter, residualWaitMs} = closed[i];
    const summary = runs.map(c => {
      const work = c.work[i];
      assert.equal(work.record.runtime.ui.canvases, 0);
      assert.equal(c.minimized[i].runtime.workers, 0);
      assert.equal(c.minimized[i].runtime.ui.modulePhase, 'suspended');
      assert.equal(c.restored[i].runtime.ui.modulePhase, 'active');
      assert.equal(c.restored[i].runtime.ui.result, workload === 'control' ? '3/10' : '81');
      const expectedEntries = workload === 'control' ? 1 : Math.min(1 + 2 * c.cycle, 32);
      assert.equal(c.restored[i].runtime.ui.historyEntries, expectedEntries);
      if (workload === 'mixed') {
        assert.equal(work.graph.runtime.workers, 0);
        assert.equal(work.data.runtime.workers, 0);
      }
      return { cycle:c.cycle, began:c.began, batch:batch(work),
        ...mapKeys(phases, p => runtimeRecord(c[p][i], map)) };
    });
    return { slot:i+1, workload, replica:replica+1, webview:start.webview, size:launch[i].window,
      startup:phase([start.startup], map, roles), firstResult:phase([start.firstResult],map,roles),
      initial:describe(initial[i],map), stable:phase(stable,map,roles),
      idle:phase(idle,map,roles), final:describe(final[i],map),
      closed:{opened,exited,exitCode,otherRequests,residual:after.tree.length,profileBefore,profileAfter,
        residualWaitMs:round(residualWaitMs)},
      processes:inventory(sampleRows,map), foregroundSamples:sampleRows.filter(x=>x.window.foreground).length,
      sampleCount: sampleRows.length, decisions,roleWindows:roleWindows(runs,i,map),
      transitionPages:runs.flatMap(c => phases.filter(p => c[p][i].pages)
        .map(p => ({cycle:c.cycle,phase:p,...pages(c[p][i].pages)}))),
      summary };
  });
  const conclusions = mapKeys(workloads, workload => {
    const selected = sessions.filter(s => s.workload === workload);
    assert.equal(selected.length, 3);
    const repeat = [];
    const repeatMatched = [];
    const repeatCentered = [];
    const results = mapKeys(counters, key => {
      const v = selected.map(s => s.decisions[key]);
      return { recovered:v.filter(d => d.recovered).length,
        deltaMB:v.map(d => round(d.deltaBytes / 1e6)),
        ...mapKeys(phases,p => {
          const a = v.map(d => d[p]);
          if (a.every(m => m.increasing)) repeat.push([key,p]);
          if (a.every(m => m.increasingMatched)) repeatMatched.push([key,p]);
          if (a.every(m => m.increasingCentered)) repeatCentered.push([key,p]);
          return { bounded:a.filter(m => m.bounded).length, increasing:a.filter(m => m.increasing).length,
            increasingMatched:a.filter(m => m.increasingMatched).length };
        }) };
    });
    const batches = selected.flatMap(s => s.summary.map(c => c.batch));
    const checks = batches.flatMap(b => b.readiness);
    return { repeated:repeat, repeatedMatched:repeatMatched, repeatedCentered:repeatCentered, results,
      verifiedStandardCalculations:checks.length, initiallyDisabled:checks.filter(x=>x.disabledBefore).length,
      quietCpuOneLogicalPct:spread(selected.map(s => s.idle.tree.oneLogicalPct)),
      proofDisplayBytes:spread(batches.map(b => b.proofVisibleBytes)),
      linearBytes:spread(batches.map(b => b.wasmBytes).filter(Number.isFinite)),
      historyCap:Math.max(...selected.flatMap(s => s.summary.map(c => c.restored[11]))),
      graphResultBytes:spread(batches.filter(b => b.graph).map(b => b.graph.resultBytes)),
      dataResultBytes:spread(batches.filter(b => b.data).map(b => b.data.resultBytes)),
      graphs: new Set(batches.filter(b => b.graph).map(b => b.graph.resultSha256)).size,
      datasets: new Set(batches.filter(b => b.data).map(b => b.data.resultSha256)).size,
    };
  });
  const quietWindows = sessions.map(s => s.idle.system.elapsedMs);
  const validation = { sessions:slots.length, cycles:slots.length * cycles,
    workers:sum(sessions.map(s => s.closed.opened)), exited:sum(sessions.map(s => s.closed.exited)),
    residual:sum(sessions.map(s => s.closed.residual)), externalRequests:sum(sessions.map(s => s.closed.otherRequests)),
    shortestIdleMs:Math.min(...quietWindows), longestIdleMs:Math.max(...quietWindows),
    counters:sum(sessions.map(s => s.sampleCount)),
    dynamicProfiles:[...new Set(sessions.flatMap(s => s.summary.flatMap(c => phases.map(p => c[p][1]))))],
    documentsStillVisibleWhenNativeMinimized:sum(sessions.map(s => s.summary.filter(c => c.minimized[3] === 'visible').length)),
  };
  await publish('memory', name, {build, config, unavailable, roles, phaseColumns, seriesColumns, sessions});
  return { name, webview: [...new Set(sessions.map(s=>s.webview))], config, validation, unavailable,
    witness:await witness(name,config), ambient, after,
    precommitted, matchedTolerance, conclusions };
}

for (const name of ['fresh','warm']) {
  const result = await cohort(name);
  console.log(name, result.validation, mapKeys(workloads, w => ({
    repeated:result.conclusions[w].repeated, recovered:result.conclusions[w].results['tree.privateBytes'].recovered,
    deltaMB:result.conclusions[w].results['tree.privateBytes'].deltaMB })));
  cohorts.push(result);
}
await publish('memory','retention',{build,environment,protocol:'sustained.mjs study',cohorts});
