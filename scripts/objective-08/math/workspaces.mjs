/** Scope-only TypeScript tests and direct Automation Studio plans against the release CLI. */
import { registerHooks } from 'node:module';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = new URL('../../../', import.meta.url);
const web = new URL('apps/web/', root);
const cli = fileURLToPath(new URL('target/release/dars' + (process.platform === 'win32' ? '.exe' : ''), root));
assert(process.argv[2], 'Pass the JSON receipt path');
const tests = ['tests/formula-studio.test.mts', 'tests/notebook.test.mts'];
const tap = execFileSync(process.execPath, ['--experimental-strip-types', '--test', '--test-reporter=tap', ...tests],
  { cwd: web, timeout: 60000, encoding: 'utf8' });
const unit = [...tap.matchAll(/^ok \d+ - (.*)$/gmu)].map((m) => m[1]);
assert(unit.length >= 14 && /^# skipped 0$/mu.test(tap));

const source = new URL('src/', web);
registerHooks({
  resolve(specifier, context, next) {
    if (context.parentURL?.startsWith(source.href) && specifier.startsWith('.') && !/\.[a-z0-9]+$/iu.test(specifier)) {
      return next(specifier + '.ts', context);
    }
    return next(specifier, context);
  },
});
const { runFlow } = await import(new URL('automation-flow.ts', source));
const session = {
  getBudget: () => 4 * 1024 * 1024,
  async run(request, signal) {
    signal.throwIfAborted();
    const args = request.module === 'standard' ? ['standard-record', request.input, '{}'] : ['tool', JSON.stringify(request)];
    const response = spawnSync(cli, args, { encoding: 'utf8', timeout: 8000 });
    assert([0, 1].includes(response.status), response.stdout);
    const body = JSON.parse(response.stdout);
    if (!body.ok) throw new Error(body.code);
    return body.proof;
  },
};
const auto = [];
const ref = (path) => ({ ref: path });
async function flow(name, steps, expected, error = null) {
  const document = { format: 'dars-flow', version: 2, id: 'audit', inputs: {}, steps, outputs: ['answer'] };
  const receipt = await runFlow(document, session, undefined, new AbortController().signal);
  if (error) {
    assert.equal(receipt.error, error, name);
    assert.equal(receipt.status, 'failed');
    assert.deepEqual(receipt.outputs, {});
  } else {
    assert.equal(receipt.status, 'verified', receipt.error);
    assert.deepEqual(receipt.outputs.answer, expected);
  }
  auto.push(name);
  return receipt;
}
for (const [distance, seconds] of [[7, 3], [11, 5], [13, 7], [17, 2]]) {
  const speed = { id: 'speed', op: 'formula', formula: 'constant-speed', version: '1.0.0',
    arguments: { distance: { value: String(distance), unit: 'm' }, time: { value: String(seconds), unit: 's' } } };
  const square = { id: 'answer', op: 'arithmetic', left: ref('speed'), operator: '^', right: '2', unit: 'm^2/s^2' };
  const value = [distance ** 2, seconds ** 2].join('/');
  const proof = await flow('speed-squared-' + distance, [speed, square], { value, unit: square.unit });
  assert.equal(proof.values['/answer/value'].transfer.canonical, value);
  await flow('reject-acceleration-' + distance, [speed, { ...square, unit: 'm/s^2' }], null, 'unit');
}
const principal = (id, currency, operation = 'compound_interest') => ({
  id, op: 'call', module: 'financial', operation,
  input: { principal: '120.25', rate: '0.06', periods: 1 }, options: { currency, rounding: 'half_even' },
});
const sum = { id: 'answer', op: 'arithmetic', left: ref('a.amount_exact'), operator: '+', right: ref('b.amount_exact') };
await flow('equal-currencies', [principal('a', 'BRL'), principal('b', 'BRL'), sum], '25493/100');
await flow('reject-opaque-projection', [principal('a', 'BRL', 'simple_interest'), principal('b', 'BRL'), sum], null, 'semantic_mismatch');
await flow('reject-mixed-currencies', [principal('a', 'BRL'), principal('b', 'USD'), sum], null, 'semantic_mismatch');
const branch = (value) => [{ op: 'let', id: 'decision', value }];
for (const n of [2, 3, 5, 7]) {
  const result = await flow('uncertain-root-' + n, [
    { id: 'x', op: 'call', module: 'standard', operation: 'evaluate', input: 'sqrt(' + n + ')' },
    { id: 'square', op: 'arithmetic', left: ref('x'), operator: '^', right: '2' },
    { id: 'answer', op: 'choose', left: ref('square'), compare: 'eq', right: String(n),
      then: branch('equal'), else: branch('different'), indeterminate: branch('uncertain'), result: 'decision' },
  ], 'uncertain');
  assert.equal(result.includesApproximation, true);
}
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
const receipt = {
  commit: git('rev-parse', 'HEAD'),
  runner_lf_sha256: hash((await readFile(new URL(import.meta.url), 'utf8')).replaceAll('\r\n', '\n')),
  environment: { os: process.platform, architecture: process.arch, node: process.version },
  cli_sha256: hash(await readFile(cli)), tests, unit, automation: auto, passed: unit.length + auto.length,
};
await writeFile(process.argv[2], JSON.stringify(receipt, null, 2) + '\n');
console.log('Passed ' + receipt.passed + ' checks across Math Notebook, Formula Studio and Automation Studio.');
