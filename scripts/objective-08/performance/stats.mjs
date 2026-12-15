// Shared descriptive statistics for experiments. Never subtract private commit from physical memory.
import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { digest } from './desktop.mjs';

export const root = fileURLToPath(new URL('../../../', import.meta.url));
export const mean = xs => xs.reduce((s, x) => s + x, 0) / xs.length;
export const sum = xs => xs.reduce((s, x) => s + x, 0);
export const round = n => n == null ? null : Math.round(n * 1000) / 1000;
export function median(xs) {
  if (!xs.length) return null;
  assert(xs.every(Number.isFinite));
  const a = xs.toSorted((a, b) => a - b);
  return (a[(a.length - 1) >> 1] + a[a.length >> 1]) / 2;
}
export const mad = xs => median(xs.map(value => Math.abs(value - median(xs))));
export function spread(xs) {
  if (!xs.length) return null;
  const a = xs.toSorted((a, b) => a - b);
  return { n: xs.length, min: round(a[0]), p50: round(median(a)),
    p95: round(a[Math.ceil(0.95 * a.length) - 1]), max: round(a.at(-1)) };
}
export const mapKeys = (keys, fn) => Object.fromEntries(keys.map(key => [key, fn(key)]));
export function source(run) {
  assert(/^[a-zA-Z0-9-]+$/u.test(run));
  const files = {};
  const read = async key => {
    const content = await readFile(join(root, 'artifacts/objective-08/performance', run, key + '.json'));
    files[key] = digest(content);
    return JSON.parse(content);
  };
  const provenance = async () => {
    const {label, ...environment} = await read('environment');
    assert(environment.finished, 'Incomplete laboratory run');
    return { ...environment, rawDigests: files };
  };
  return { read, provenance };
}

export async function publish(section, name, value) {
  assert(['memory', 'performance'].includes(section));
  const folder = join(root, 'evidence/objective-08', section);
  await mkdir(folder, {recursive: true});
  // Make one JSON line per cycle. Keep the decision records readable without expanding every numeric vector.
  let body;
  if (section === 'memory' && Array.isArray(value.sessions?.[0]?.summary)) {
    const {sessions, ...header} = value;
    const parts = sessions.map(({summary,...item}) => {
      const start = JSON.stringify(item, null, 2).slice(0,-2);
      return start + ',\n  "summary": [\n' + summary.map(x => '    ' + JSON.stringify(x)).join(',\n') + '\n  ]\n}';
    });
    body = JSON.stringify(header, null, 2).slice(0,-2) + ',\n  "sessions": [\n' +
      parts.map(x => x.replace(/^/gmu, '    ')).join(',\n') + '\n  ]\n}';
    assert.equal(JSON.stringify(JSON.parse(body)), JSON.stringify(value));
  } else body = JSON.stringify(value, null, 2);
  await writeFile(join(folder, name + '.json'), body + '\n');
}

export const processCounters = ['privateWorkingSetBytes','privateBytes','workingSetBytes','sharedCommitBytes'];
export function roleMap(views) {
  const map = new Map();
  for (const view of views.filter(Boolean)) {
    for (const item of view.items) if (item.role !== 'auxiliary') map.set(item.pid, item.role);
  }
  return map;
}

export function byRole(sample, map, group) {
  return sample.tree.filter(proc => group === 'tree' || (group === 'host' && proc.host) ||
    (group === 'helpers' && !proc.host) || map.get(proc.pid) === group);
}
export function counters(sample, map, group) {
  const list = byRole(sample, map, group);
  assert(list.every(p => !p.error));
  return mapKeys(processCounters, key => sum(list.map(p => p[key])));
}
export function cpu(series, map, group) {
  let cpu = 0, missing = 0;
  for (let i = 1; i < series.length; ++i) {
    const start = byRole(series[i-1], map, group), end = byRole(series[i], map, group);
    for (const proc of end) {
      const old = start.find(prev => prev.pid === proc.pid && prev.creation === proc.creation);
      if (old && !proc.error && !old.error) cpu += proc.cpu100ns - old.cpu100ns;
      else ++missing;
    }
    missing += start.filter(prev => !end.some(proc => prev.pid === proc.pid && prev.creation === proc.creation)).length;
  }
  const span = series.at(-1).timeMs - series[0].timeMs;
  return { oneLogicalPct: span > 0 ? round(cpu / span / 100) : null, unmatched: missing };
}
export function system(series) {
  const a = series[0].system, b = series.at(-1).system;
  const ticks = b.kernel100ns - a.kernel100ns + b.user100ns - a.user100ns;
  return { elapsedMs: round(series.at(-1).timeMs - series[0].timeMs),
    totalCpuPct: ticks > 0 ? round(100 * (1 - (b.idle100ns - a.idle100ns) / ticks)) : null,
    physical: spread(series.map(x => x.system.physicalInUseBytes)),
    committed: spread(series.map(x => x.system.committedBytes)) };
}
export function phase(series, map, groups = ['tree','host','helpers','gpu-process','renderer']) {
  const readings = mapKeys(groups, group => {
    const values = series.map(sample => counters(sample, map, group));
    return { ...mapKeys(processCounters, key => median(values.map(r => r[key]))),
      ...cpu(series, map, group) };
  });
  return { ...readings, system: system(series), samples: series.length,
    visible: series.filter(s => s.window.state === 'visible').length,
    foreground: series.filter(s => s.window.foreground).length };
}

export function pages(view) {
  const metrics = view.items.map(x => x.metrics);
  const unavailable = metrics.filter(m => m.unavailable).length;
  if (unavailable) return { unavailable };
  // ShareCount saturates at seven. Give upper and lower allocation estimates, not an incremental footprint.
  const bytes = Array.from({length: 8}, (_, n) => sum(metrics.map(m => m.shared[n] * m.pageSize)));
  const exclusive = sum(metrics.map(m => m.privatePages * m.pageSize));
  const uncensored = sum(bytes.slice(1, 7).map((n, i) => n / (i+1)));
  return { exclusive, shareable: sum(bytes), shareCountZero: bytes[0], shareCountSeven: bytes[7],
    proportionalLower: Math.floor(exclusive + uncensored),
    proportionalUpper: Math.ceil(exclusive + uncensored + bytes[0] + bytes[7]/7),
    io: { read: sum(metrics.map(m => m.io?.read ?? 0)), write: sum(metrics.map(m => m.io?.write ?? 0)),
      missing: metrics.filter(m => !m.io).length } };
}
