// Preserve the interrupted predecessor independently. It cannot satisfy the release-candidate criteria.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {source,publish,phase,roleMap,system,mapKeys,spread,root} from './stats.mjs';
import {calibrate,windows,pattern,counters} from './protocol.mjs';

const {read} = source(process.argv[2]);
const environment = await read('environment');
delete environment.label;
assert(!environment.finished);
const launches = await read('fresh-launches');
const initial = await read('fresh-initial');
const tolerance = await read('fresh-tolerance');
const controls = await read('fresh-controls');
assert.deepEqual(calibrate(controls,true),tolerance);
const series = await read('fresh-quiet');
const missing = series.findIndex(row => row.some(s => !s.tree.length));
assert(missing > 0 && series.slice(missing).every(row => row.every(s => !s.tree.length)));
const build = launches[0].launch.build;
assert.equal(build.commit,'22526c69ef15e8ea82a4176870950d91fea3c8eb');
const runs = [];
const phases = ['loaded','idle','minimized','restored'];
const unavailable = [];
for (let n = 1; n <= 20; n++) {
  const data = await read('fresh-cycle-' + n);
  for (const p of phases) data[p].forEach((session, slot) => {
    session.series = session.series.filter((sample, idx) => {
      const errors = sample.tree.filter(item => item.error);
      if (!errors.length) return true;
      unavailable.push({ slot:slot + 1, cycle:n, phase:p, ordinal:idx+1, records:sample.tree.length,
        errors:errors.map(item => ({role:item.host ? 'host' : 'helper', code:item.error})) });
      return false;
    });
    assert(session.series.length >= 5);
  });
  runs.push(data);
}
const sessions = launches.map(({replica,workload,launch},index) => {
  assert.deepEqual(launch.build,build);
  const map = roleMap([initial[index].pages, ...runs.flatMap(r => phases.map(p => r[p][index].pages))]);
  const valid = series.slice(0,missing).map(row => row[index]);
  const visible = phase(valid,map);
  const work = runs.map(c => c.work[index]);
  const cycleGroups = mapKeys(phases,p=>windows(runs.map(run => run[p][index])));
  const results = mapKeys(phases,p=>mapKeys(counters,key =>
    pattern(cycleGroups[p].map(v => v[key]), tolerance[key].toleranceBytes)));
  return { slot:index+1, workload, replica:replica+1, webview:launch.webview, checkedMs:launch.firstMs,
    pre:phase(controls.flatMap(row => row[index].series),map),
    work:{ proofVisibleBytes:spread(work.map(x=>x.record.proofVisibleBytes)),
      wasmBytes:spread(work.map(x=>x.record.wasmBytes).filter(Number.isFinite)),
      maxMinimizedWorkers:Math.max(...runs.map(c=>c.minimized[index].runtime.workers)),
      restoredHistory:runs.map(c=>c.restored[index].runtime.ui.historyEntries) },
    results, visible, firstAbsentMs:series[missing][index].timeMs-series[0][index].timeMs,
    recovery:null, exitCode:null, finalWorkers:null };
});
const result = { status:'interrupted_before_final_idle_observation', qualification:false,
  build, environment, ambient:system(await read('fresh-ambient')), tolerance, unavailable,
  simultaneousAbsence:{ firstMissingSample:missing+1, emptySamples:series.length-missing,
    systemAfterLoss:system(series.slice(missing).map(row=>row[0])), cause:'undetermined' },
  sessions };
await publish('memory','preliminary',result);
console.log({ n:sessions.length,visible:missing,absent:series.length-missing, unavailable });

// A later attempt stopped during the first Standard action of cycle 19. Its raw cycles
// and independently recorded process exits belong to that attempt only.
if (process.argv[3]) {
  const {read: next} = source(process.argv[3]);
  const metadata = await next('environment');
  delete metadata.label;
  assert(!metadata.finished);
  const launches = await next('fresh-launches');
  const build = launches[0].launch.build;
  assert.equal(build.commit,'11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8');
  const runs = [];
  for (let i = 1; i <= 18; ++i) runs.push(await next('fresh-cycle-' + i));
  await assert.rejects(next('fresh-cycle-19'), {code:'ENOENT'});
  const folder = join(root,'artifacts/objective-08/performance',process.argv[3]);
  const witness = (await readFile(join(folder,'witness-fresh.jsonl'),'utf8')).trim()
    .split(/\r?\n/u).map(s=>JSON.parse(s));
  const exits = witness.filter(e=>e.event==='exit');
  assert.equal(exits.length,9);
  assert(exits.every(e=>e.code===0));
  const perSlot = launches.map(({workload,replica},i)=>({
    slot:i+1,workload,replica:replica+1,closedExitCode:exits.find(e=>e.slot===i+1).code,
    ended:exits.find(e=>e.slot===i+1).ended,
    restoredEntries:runs.map(c=>c.restored[i].runtime.ui.historyEntries),
    minimizedWorkers:runs.map(c=>c.minimized[i].runtime.workers),
  }));
  await publish('memory','attempt-01',{status:'interrupted_during_cycle_19',qualification:false,
    build,environment:metadata,completedCyclesPerSession:runs.length,perSlot,
    assertion:{action:'first Standard calculation',expected:'51',observedDisplay:'0',
      canonicalPresent:false,timeoutMs:5000, buttonStateRecorded:false},
    interpretation:'No canonical result appeared. Worker readiness at direct DOM dispatch was not observed.'});
}
