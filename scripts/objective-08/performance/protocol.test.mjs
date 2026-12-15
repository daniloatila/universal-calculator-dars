// Unit checks for the reduction logic only. These synthetic values are never written to benchmark evidence.
import assert from 'node:assert/strict';
import test from 'node:test';
import { cpu, median, pages, processCounters } from './stats.mjs';
import { calibrate, pattern, tolerance, windows } from './protocol.mjs';

const MiB = 1024 * 1024;
const processSample = (host, value) => ({host, ...Object.fromEntries(processCounters.map(k => [k,value]))});
const series = value => ({ series: Array.from({length:6}, () =>
  ({tree:[processSample(true,value),processSample(false,2 * value)]})) });

test('noise threshold uses a five MiB floor and the median absolute deviation', () => {
  assert.equal(median([1,8,3,2]), 2.5);
  assert.equal(tolerance([0,0,0,100 * MiB]), 5 * MiB);
  assert.equal(tolerance([0,4 * MiB,8 * MiB]), 12 * MiB);
  const baselines = [1,5,9].map(x => [series(x * MiB),series((x+400) * MiB)]);
  const out = calibrate(baselines);
  assert.equal(out['host.privateBytes'].toleranceBytes,600 * MiB);
  assert.equal(out['helpers.privateWorkingSetBytes'].toleranceBytes,1200 * MiB);
  assert.equal(out['tree.workingSetBytes'].toleranceBytes,1800 * MiB);
  assert.equal(out['host.privateBytes'].centeredToleranceBytes,12 * MiB);
  assert.equal(out['helpers.privateWorkingSetBytes'].centeredToleranceBytes,24 * MiB);
  assert.equal(out['tree.workingSetBytes'].centeredToleranceBytes,36 * MiB);
});

test('same-phase windows include cycles 6–10, 11–15 and 16–20', () => {
  const ordered = Array.from({length:20}, (_, n) => series(n + 1));
  assert.deepEqual(windows(ordered).map(x=>x['tree.privateBytes']),[24,39,54]);
  // Outlier in a single cycle does not define a window median.
  ordered[19] = series(300000);
  assert.deepEqual(windows(ordered).map(x=>x['host.privateBytes']),[8,13,18]);
  assert.throws(() => windows(ordered.slice(1)));
});

test('growth must be strictly increasing and exceed the threshold', () => {
  assert(pattern([0,1,5],5).bounded);
  assert(!pattern([0,1,5],5).increasing);
  assert(!pattern([0,7,6],5).increasing);
  assert(!pattern([0,6,6],5).increasing);
  assert(pattern([0,4,6],5).increasing);
});

test('CPU follows matching process identities and reports unmatched lifetimes', () => {
  const s = (timeMs, cpu100ns, creation) => ({timeMs,tree:[{pid:1,host:true,cpu100ns,creation}]});
  const samples = [s(0,0,'a'),s(1000,100000,'a'),s(2000,4000000,'b')];
  assert.deepEqual(cpu(samples,new Map(),'tree'),{oneLogicalPct:0.5,unmatched:2});
});

test('shared page counts of seven give a range rather than exact attribution', () => {
  const view = {items:[{metrics:{pageSize:4096, privatePages:5, shared:[0,0,2,0,0,0,0,14]}}]};
  const result = pages(view);
  assert.equal(result.proportionalLower,6 * 4096);
  assert.equal(result.proportionalUpper,8 * 4096);
  assert.equal(result.shareable,16 * 4096);
});
