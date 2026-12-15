import assert from 'node:assert/strict';
import { source, publish, spread, median, round, phase, roleMap, pages, system, mapKeys } from './stats.mjs';

const mode = process.argv[2];
assert(['history','candidate','single'].includes(mode));
const {read, provenance} = source(process.argv[3]);
const env = await provenance();
const sessions = [];
const samples = [];
const builds = {};
const keys = ['totalMs','fillMs','submitMs','verifyMs','domMs','frameMs'];
const batches = ['standard','keyboard','throttled'];
const summarize = values => mapKeys(keys, key => spread(values.map(x => x[key]).filter(Number.isFinite)));
const timingValues = (version, batch) => samples.filter(s => s.version === version).flatMap(s => s[batch] || []);
const single = mode === 'single';
for (let pair = 0; pair < (single ? 3 : 6); pair++) {
  for (let position = 0; position < (single ? 1 : 2); position++) {
    const data = await read('session-' + pair + '-' + position);
    const { launch, closed, standard, keyboard, throttled, pages: observations } = data;
    const version = launch.build.exe_version;
    assert(data.finished && !launch.warmed && data.mode === mode);
    assert.equal(closed.opened, closed.closed);
    assert.equal(closed.after.tree.length, 0);
    assert.equal(closed.exitCode, 0);
    assert.equal(closed.otherRequests, 0);
    assert.equal(closed.profileBefore, 0);
    assert.equal(data.firstIdle.ui.result, '3/10');
    if (!single) {
      assert.equal(standard.length, 12);
      assert.equal(keyboard.length, 12);
      if (mode === 'candidate') {
        assert.equal(throttled.length, 12);
        assert.equal(data.limited.ui.profile, 'ultra_light');
      }
    }
    if (builds[version]) assert.deepEqual(builds[version], launch.build);
    builds[version] = launch.build;
    const map = roleMap([observations]);
    const before = system(data.before), after = system(data.afterClose);
    const visible = phase(data.standardVisible, map);
    const estimate = visible.system.physical.p50 - (before.physical.p50 + after.physical.p50) / 2;
    const closedSummary = { workers: closed.opened, exitedWorkers: closed.closed, exitCode: closed.exitCode,
      residual: closed.after.tree.length, residualWaitMs: round(closed.residualWaitMs), otherRequests: closed.otherRequests,
      profileBefore: closed.profileBefore, profileAfter: closed.profileAfter };
    const measurements = { version, standard, keyboard, throttled };
    samples.push(measurements);
    sessions.push({
      pair: pair + 1, position: position + 1, version, webview: launch.webview,
      began: data.began, finished: data.finished,
      portMs: round(launch.portMs), visibleMs: round(launch.visibleMs), checkedMs: round(launch.firstMs),
      before, startup: phase([launch.startup], map), checked: phase([launch.firstResult], map),
      visible, baseline: data.firstIdle, graphics:data.graphics, pages: pages(observations), ambientDeltaBytes: estimate,
      postBatch: data.standardIdle && phase(data.standardIdle, map), afterRuntime: data.after,
      throttle: data.limited, status: data.status, closed: closedSummary, after,
      // Keep sample order and overlapping component measurements, without PID, path, expression or clock origin.
      samples: mapKeys(batches, k => measurements[k]?.map(row => keys.map(key => round(row[key])))),
    });
  }
}
const versions = Object.keys(builds);
const summary = mapKeys(versions, version => {
  const list = sessions.filter(x => x.version === version);
  const standard = timingValues(version, 'standard');
  const group = filter => summarize(standard.filter(filter));
  return {
    checkedMs: spread(list.map(s => s.checkedMs)),
    checkedOver1s: list.filter(s => s.checkedMs > 1000).length,
    interactionCount:batches.reduce((n,key)=>n+timingValues(version,key).length,0),
    atOrAbove100ms:batches.reduce((n,key)=>n+timingValues(version,key).filter(s=>s.totalMs>=100).length,0),
    sessionMedianMs: !single ? spread(list.map(s=>median(s.samples.standard.map(row=>row[0])))) : undefined,
    measured: mapKeys(batches, key => timingValues(version,key).length ?
      summarize(timingValues(version,key)) : undefined),
    standardAtOrAbove100ms: standard.filter(s => s.totalMs >= 100).length,
    verifyShorterThan20ms: !single ? group(s => s.verifyMs < 20) : undefined,
    verifyAtLeast20ms: !single ? group(s => s.verifyMs >= 20) : undefined,
    medianPerPositionMs: !single ? [1,2].map(pos => spread(list.filter(s => s.position === pos)
      .flatMap(s => s.samples.standard.map(r => r[0])))).map(d => d.p50) : undefined,
    privateVisibleBytes: spread(list.map(s => s.visible.tree.privateWorkingSetBytes)),
    privateGpuBytes: spread(list.map(s => s.visible['gpu-process'].privateWorkingSetBytes)),
    ambientDeltaBytes: spread(list.map(s => s.ambientDeltaBytes)),
    singleLaunchAccounting: single ? {
      targetBytes:100000000, isolatedIncrementalPhysicalBytes:null,
      proportionalLower:spread(list.map(s=>s.pages.proportionalLower).filter(Number.isFinite)),
      proportionalUpper:spread(list.map(s=>s.pages.proportionalUpper).filter(Number.isFinite)),
      targetStatus:'unverified',
    } : undefined,
    totalSystemCpuDuringVisiblePct: spread(list.map(s => s.visible.system.totalCpuPct)),
    visibleCpuOneLogicalPct: spread(list.map(s => s.visible.tree.oneLogicalPct)),
    postBatchCpuOneLogicalPct: !single ? spread(list.map(s => s.postBatch.tree.oneLogicalPct)) : undefined,
  };
});
const pairs = [];
if (!single) for (let i = 0; i < 6; i++) {
  const list = sessions.filter(x => x.pair === i + 1);
  assert.deepEqual(list.map(s => s.version), i % 2 ? versions.toReversed() : versions);
  const metrics = mapKeys(versions, v => {
    const data = list.find(s => s.version === v);
    return mapKeys(keys, key => round(median(data.samples.standard.map(row => row[keys.indexOf(key)]).filter(Number.isFinite))));
  });
  const [a,b] = versions;
  pairs.push({ pair: i + 1, order: list.map(s => s.version), medians: metrics,
    deltaTotalMs: round(metrics[b].totalMs - metrics[a].totalMs), deltaDomMs: round(metrics[b].domMs - metrics[a].domMs),
    deltaVerificationMs: round(metrics[b].verifyMs - metrics[a].verifyMs) });
}
const delta = pairs.length ? { secondMinusFirst: versions, totalMs: spread(pairs.map(p => p.deltaTotalMs)),
  domMs: spread(pairs.map(p => p.deltaDomMs)), verifyMs: spread(pairs.map(p => p.deltaVerificationMs)) } : undefined;
assert.equal(new Set(sessions.map(s => s.webview)).size, 1);
const evidence = { mode, protocol: 'pairs.mjs ' + mode, builds, environment: env, sampleColumns: keys,
  summary, delta, pairs, sessions };
await publish('performance', mode, evidence);
for (const [version, stats] of Object.entries(summary)) {
  console.log(version, { checked:stats.checkedMs, click:stats.measured.standard?.totalMs, dom:stats.measured.standard?.domMs,
    verifyLong:stats.verifyAtLeast20ms?.totalMs, verifyShort: stats.verifyShorterThan20ms?.totalMs,
    gpuBytes:stats.privateGpuBytes, visibleBytes:stats.privateVisibleBytes, cpu:stats.postBatchCpuOneLogicalPct });
}
console.log(delta);
