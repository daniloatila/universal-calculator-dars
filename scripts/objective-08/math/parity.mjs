/** Compare fresh native oracle vectors with each isolated, local WebAssembly target. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { isDeepStrictEqual } from 'node:util';

const [, , vectorPath, nativePath, outputPath] = process.argv;
assert(outputPath, 'Pass vectors.json, native.json and the WASM receipt path');
const hash = (data) => createHash('sha256').update(data).digest('hex');
const bytes = await readFile(vectorPath);
const native = JSON.parse(await readFile(nativePath, 'utf8'));
assert.equal(hash(bytes), native.vectors_sha256);
const vectors = JSON.parse(bytes);
assert.deepEqual(Object.keys(vectors), native.case_ids);
const modules = {};
const rounded = [];
const differences = [];
const estimates = [];
const engines = new Map();

async function load(module) {
  assert(/^[a-z][a-z_-]+$/u.test(module), 'Invalid module name');
  const base = new URL('../../../apps/web/src/', import.meta.url);
  const prefix = module === 'standard' ? 'wasm/dars_wasm' : `tool-wasm/${module}/dars_tool_wasm`;
  const code = await readFile(new URL(prefix + '_bg.wasm', base));
  const api = await import(new URL(prefix + '.js', base));
  await api.default({ module_or_path: code });
  engines.set(module, api);
  modules[module] = { wasm_sha256: hash(code), passed: 0 };
  return api;
}

function evaluate(api, { args: [command, input], data }) {
  if (command === 'eval') return JSON.parse(api.evaluate_json(input));
  if (command === 'tool') return JSON.parse(api.evaluate_tool_json(input));
  assert.equal(command, 'dataset');
  const dataset = new api.LocalDataset(new TextEncoder().encode(data), input);
  try {
    return JSON.parse(dataset.proof());
  } finally {
    dataset.free();
  }
}

function numeric(a, b, name) {
  if (typeof b === 'number') {
    assert.equal(typeof a, 'number', name);
    // No absolute floor. A positive tail lost to zero must fail at any magnitude.
    assert(Number.isFinite(a) && Number.isFinite(b) && Math.abs(a-b) <= 1e-11*Math.abs(b), name);
    if (a !== b) differences.push({ name, wasm: a, cli: b, relative: Math.abs((a-b)/b) });
    return;
  }
  if (b !== null && typeof b === 'object') {
    assert(a !== null && typeof a === 'object', name);
    assert.equal(Array.isArray(a), Array.isArray(b), name);
    assert.deepEqual(Object.keys(a).sort(), Object.keys(b).sort(), name);
    for (const key of Object.keys(b)) numeric(a[key], b[key], name + '.' + key);
    return;
  }
  assert.equal(a, b, name);
}

// Simpson's estimate is a difference of nearly equal integral values. Its
// low bits can vary with the host's exp implementation. Bound that variation
// in units of the integral, and independently check both against exp(1)-1.
function checkEstimate(proof, text) {
  assert.equal(proof.expression, 'exp(x)');
  assert.deepEqual(proof.options, { lower: '0', upper: '1' });
  assert.equal(proof.error_bound, null);
  assert.equal(proof.constraints.length, 1);
  const match = /^Estimated absolute quadrature error \(uncertified\): ([\d.e+-]+)$/u.exec(proof.constraints[0]);
  assert(match);
  const estimate = Number(match[1]);
  const actual = Math.abs(Number(text) - Math.expm1(1));
  assert(estimate > 0 && estimate <= Number(proof.tolerance) && actual <= Number(proof.tolerance));
  proof.constraints = ['Estimated absolute quadrature error (uncertified)'];
  return { estimate, actual };
}

for (const [key, vector] of Object.entries(vectors)) {
  const module = key.split('/')[0];
  const api = engines.get(module) ?? await load(module);
  const value = evaluate(api, vector);
  const expected = vector.response;
  if (!isDeepStrictEqual(value, expected)) {
    assert.equal(expected.proof?.exactness, 'approximate', key);
    assert.equal(value.ok, true, key);
    const { result: actualText, ...actualProof } = value.proof;
    const { result: nativeText, ...nativeProof } = expected.proof;
    if (module === 'calculus' && nativeProof.operation === 'numerical_integral') {
      const wasm = checkEstimate(actualProof, actualText);
      const cli = checkEstimate(nativeProof, nativeText);
      assert(Math.abs(wasm.estimate - cli.estimate) <= Number.EPSILON * Math.expm1(1));
      estimates.push({ key, wasm, cli });
    }
    assert.deepEqual(actualProof, nativeProof, key);
    numeric(JSON.parse(actualText), JSON.parse(nativeText), key);
    rounded.push(key);
  }
  modules[module].passed++;
}

for (const [name, count] of Object.entries(native.modules)) assert.equal(modules[name].passed, count);
const receipt = {
  commit: native.commit,
  sources_modified_since_commit: native.sources_modified_since_commit,
  environment: { os: process.platform, architecture: process.arch, node: process.version },
  vectors_sha256: native.vectors_sha256,
  cli_sha256: native.cli_sha256,
  runner_lf_sha256: hash((await readFile(new URL(import.meta.url), 'utf8')).replaceAll('\r\n', '\n')),
  passed: native.passed,
  identical: native.passed - rounded.length,
  numeric_relative_tolerance: 1e-11,
  numeric_case_ids: rounded,
  result_differences: differences,
  quadrature_differences: estimates,
  modules,
};
await writeFile(outputPath, JSON.stringify(receipt, null, 2) + '\n');
console.log(`Passed ${receipt.passed} WASM comparisons across ${engines.size} modules, ${receipt.identical} identical.`);
