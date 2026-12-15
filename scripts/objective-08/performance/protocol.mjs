// Precommitted decision rule. Use raw sample medians within each phase and retain every cycle.
import assert from 'node:assert/strict';
import { mad, mapKeys, median, processCounters, round, sum } from './stats.mjs';

export const primary = ['tree', 'host', 'helpers'];
export const counters = primary.flatMap(group => processCounters.map(key => group + '.' + key));
export const tolerance = values => Math.max(5 * 1024 * 1024, 3 * mad(values));

export function values(series) {
  assert(series.length > 0);
  return mapKeys(counters, name => {
    const [group, key] = name.split('.');
    return median(series.map(record => {
      const tree = record.tree.filter(p => group === 'tree' || p.host === (group === 'host'));
      assert(tree.length && tree.every(p => !p.error));
      return sum(tree.map(p => p[key]));
    }));
  });
}

export function calibrate(controls, preliminary = false) {
  // All participants have completed the identical baseline calculation and reset.
  // Keep both the pooled estimate and a sensitivity check for within-session variation.
  const sessions = controls[0].map((_, i) => controls.map(repeat => values(repeat[i].series)));
  return mapKeys(counters, key => {
    const residuals = sessions.flatMap(windows => {
      const measurements = windows.map(x => x[key]);
      const center = median(measurements);
      return measurements.map(x => x - center);
    });
    if (preliminary) return { n:residuals.length, madBytes:mad(residuals), toleranceBytes:tolerance(residuals) };
    const raw = sessions.flatMap(windows => windows.map(x => x[key]));
    return { n:raw.length, madBytes:mad(raw), toleranceBytes:tolerance(raw),
      centeredMadBytes:mad(residuals), centeredToleranceBytes:tolerance(residuals) };
  });
}

export function windows(cycles) {
  assert.equal(cycles.length, 20);
  return [5, 10, 15].map(start => values(cycles.slice(start, start + 5).flatMap(x => x.series)));
}

export function pattern(v, threshold) {
  assert.equal(v.length, 3);
  const range = Math.max(...v) - Math.min(...v);
  return { valuesBytes: v, deltaBytes: round(v[2] - v[0]), bounded: range <= threshold,
    increasing: v[2] > v[1] && v[1] > v[0] && v[2] - v[0] > threshold };
}
