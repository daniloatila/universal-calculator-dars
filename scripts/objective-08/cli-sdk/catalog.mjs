/** Validate a concrete request for every operation through the local CLI and SDK input contract. */
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { registerHooks } from 'node:module';
import { fileURLToPath } from 'node:url';
const root = new URL('../../../', import.meta.url);
const source = new URL('apps/web/src/', root);
const cli = fileURLToPath(new URL('target/release/dars' + (process.platform === 'win32' ? '.exe' : ''), root));
registerHooks({
  resolve(specifier, context, next) {
    if (context.parentURL?.startsWith(source.href) && specifier.startsWith('.') && !/\.[a-z0-9]+$/iu.test(specifier)) {
      return next(specifier + '.ts', context);
    }
    return next(specifier, context);
  },
});
const { capabilities, validateCapability } = await import(new URL('capability-catalog.ts', source));
const { scienceOperations, exampleField, fieldId, visibleFields, scienceRequest } =
  await import(new URL('science-forms.ts', source));
const { operations, exampleDraft, canonicalDraft } = await import(new URL('tool-finance-input.ts', source));
const catalog = JSON.parse(execFileSync(cli, ['capabilities']));
assert.deepEqual(catalog, JSON.parse(await readFile(new URL('schemas/cli-capabilities-v1.json', root), 'utf8')));
const keys = Object.entries(catalog.modules).flatMap(([m, names]) => names.map((n) => m + '/' + n));
assert.equal(new Set(keys).size, 191);
assert.deepEqual(capabilities.map((c) => c.module + '/' + c.operation).sort(), [...keys].sort());
const examples = new Map();
function add(module, operation, payload, options = {}) {
  const input = typeof payload === 'string' ? payload : JSON.stringify(payload);
  const id = module + '/' + operation;
  assert(!examples.has(id), id);
  examples.set(id, { schema: 1, module, operation, input, options });
}
function group(module, samples, options = {}) {
  for (const [operation, payload] of Object.entries(samples)) add(module, operation, payload, options);
}

add('standard', 'evaluate', '9007199254740993+1/3');
add('scientific', 'evaluate', 'cos(60°)');
group('algebra', {
  simplify: '(x^2-1)/(x-1)', expand: '(x+2)^3', factor: 'x^2-16', polynomial: 'x^2-4*x+3',
  solve: '5*x=11', inequality: 'x^2>9', system: 'x+y=5;x-y=3', substitute: 'x^2+y;x=3', verify: 'x^2=9;x=-3',
});
group('calculus', { derivative: 'x^4', antiderivative: 'x^3' });
add('calculus', 'integral', 'x^2', { lower: '1', upper: '2' });
add('calculus', 'numerical_integral', 'x^2', { lower: '1', upper: '2' });
add('calculus', 'limit', 'sin(x)/x', { point: '0', side: 'both' });
add('calculus', 'series', 'exp(x)', { point: '0', terms: 4 });
const square = '2 1;1 2';
const pair = square + '|3 1;2 2';
group('linear_algebra', {
  add: pair, subtract: pair, multiply: pair, transpose: square, determinant: square, inverse: square, rank: square,
  dot: '1 2 3|4;5;6', cross: '1 2 3|4 5 6', solve: square + '|3;6', eigenvalues: square, eigenvectors: square,
  lu: square, qr: '1 0;1 1;1 2',
});
group('geometry', {
  rectangle: '2 5', circle: '3', triangle: '5 12 13', polygon: '0 0;4 0;0 3', sphere: '3', cylinder: '2 4',
  cone: '3 4', prism: '0 0;4 0;0 3|5', distance: '0 0;5 12', angle: '0 0;1 0;1 1', segments: '0 0;4 4;0 4;4 0',
});
const sets = 'a b | b c';
group('discrete-mathematics', {
  permutations: '5', arrangements: '7 2', combinations: '10 4', set_union: sets, set_intersection: sets,
  set_difference: sets, set_symmetric_difference: sets, set_subset: sets, logic: 'A && !B | A=1 B=0',
  truth_table: 'A -> B', prime: '101', factor: '84', gcd: '40 24', lcm: '12 15', modular: '-8 5', sequence: '10',
});
group('programmer', {
  convert: '42', and: '12 7', or: '12 7', xor: '12 7', not: '42', shift_left: '3 2',
  shift_right_logical: '12 1', shift_right_arithmetic: '12 1', rotate_left: '12 2', rotate_right: '12 2', twos_complement: '5',
}, { width: 8 });
add('converter', 'convert', '1/3', { from: 'm', to: 'mm' });
add('converter', 'currency', '10', { from: 'USD', to: 'BRL', rate: '5.25', source: 'Synthetic',
  as_of: '2026-02-04', valid_until: '2026-02-06', reference_date: '2026-02-05' });
group('date-time', {
  difference: '2024-02-28|2024-03-01', age: '2000-02-29|2025-02-28', calendar: '2024-02-29',
  business_days: '2026-11-23|2026-11-29', duration: '2026-11-01T01:30:00-04:00|2026-11-01T01:30:00-05:00',
});
add('date-time', 'period', '2024-01-31', { months: '1', overflow: 'clamp' });
add('date-time', 'deadline', '2024-01-31', { count: '3' });
add('date-time', 'timezone', '2026-07-01T12:00:00', { from: 'America/Sao_Paulo', to: 'UTC', disambiguation: 'reject' });

for (const [module, entries] of Object.entries(operations)) {
  const options = { currency: 'BRL', rounding: module === 'tax' ? 'half_up' : 'half_even' };
  for (const entry of entries) {
    const { input } = canonicalDraft(entry, exampleDraft(entry, 'en'));
    add(module, entry.id, input, options);
  }
  const first = examples.get(module + '/' + entries[0].id);
  const recipe = { operation: first.operation, input: first.input, options };
  add(module, 'scenario_compare', { reference: recipe, alternative: recipe });
}
for (const [module, entries] of Object.entries(scienceOperations)) {
  for (const op of entries) {
    const fields = visibleFields(module, op, {});
    const draft = Object.fromEntries(fields.map((field) => [fieldId(field), exampleField(field, 'en')]));
    const { input, options } = scienceRequest(module, op, fields, draft);
    add(module, op.id, input, options);
  }
}
add('data-lab', 'dataset', 'v\n1\n2\n3\n', { format: 'csv' });
assert.deepEqual([...examples.keys()].sort(), [...keys].sort());

const failures = [];
const vectors = [];
for (const id of keys) {
  const request = examples.get(id);
  const { module, input, options } = request;
  const args = module === 'standard' ? ['standard-record', input, '{}'] :
    module === 'data-lab' ? ['dataset', JSON.stringify(options)] : ['tool', '-'];
  const data = module === 'data-lab' ? input : JSON.stringify(request);
  const run = spawnSync(cli, args, { input: data, timeout: 8000, encoding: 'utf8' });
  const body = JSON.parse(run.stdout);
  if (run.status !== 0 || !body.ok || !body.proof) failures.push({ id, cli: body.code });
  const capability = capabilities.find((entry) => entry.module + '/' + entry.operation === id);
  assert.equal(body.proof?.algorithm_version, capability.algorithm, id);
  assert.equal(body.proof?.module, module, id);
  assert.equal(body.proof?.operation, request.operation, id);
  assert.equal(body.proof?.engine_version, '1.0.0', id);
  if (module !== 'data-lab') {
    try { validateCapability(request); } catch (error) { failures.push({ id, sdk: error.message }); }
  }
  vectors.push({ id, request, proof: body.proof });
}
assert.deepEqual(failures, []);
const bytes = JSON.stringify(vectors);
const hash = (data) => createHash('sha256').update(data).digest('hex');
const receipt = {
  commit: execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' }).trim(),
  cli_sha256: hash(await readFile(cli)), vectors_sha256: hash(bytes),
  environment: { os: process.platform, architecture: process.arch, node: process.version },
  modules: Object.keys(catalog.modules).length, passed: vectors.length,
  operations: vectors.map(({ id, proof }) => ({ id, algorithm: proof.algorithm_version, exactness: proof.exactness })),
};
await writeFile(process.argv[2], bytes);
await writeFile(process.argv[3], JSON.stringify(receipt, null, 2) + '\n');
console.log('Verified ' + vectors.length + ' operations in ' + receipt.modules + ' modules.');
