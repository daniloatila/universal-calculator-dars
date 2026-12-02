/** Audit the financial integration sideband against the prior comparator's synthetic recipes.
 * Run from the repository root with the audited release CLI built locally. */
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { parseCalculationProof } from '../../../apps/web/src/calculation-proof.ts';
import { proofValue } from '../../../apps/web/src/transfer-value.ts';

const hash = value => createHash('sha256').update(value).digest('hex');
const native = process.platform === 'win32' ? 'target/release/dars.exe' : 'target/release/dars';
const python = process.env.DARS_PYTHON ?? (process.platform === 'win32' ? 'python' : 'python3');
const fixtures = spawnSync(python, ['-B','tests/verify-finance-comparison.py','--requests'], {encoding:'utf8'});
assert.equal(fixtures.status, 0, fixtures.stderr);
const requests = new Set();
for (const fixture of JSON.parse(fixtures.stdout)) {
  let comparison;
  try { comparison = JSON.parse(fixture.input); } catch { continue; }
  for (const recipe of [comparison?.reference, comparison?.alternative]) {
    if (recipe?.operation && recipe.operation !== 'scenario_compare') {
      requests.add(JSON.stringify({schema:1,module:fixture.module,...recipe,transfer_context:true}));
    }
  }
}
const modules = {}, rejections = [], checks = [];
for (const input of requests) {
  const request = JSON.parse(input);
  const execution = spawnSync(native, ['tool',input], {encoding:'utf8',timeout:6000});
  assert.ifError(execution.error);
  const result = JSON.parse(execution.stdout);
  if (!result.ok) {
    rejections.push({module:request.module,operation:request.operation,error:result.code,request_sha256:hash(input)});
    continue;
  }
  assert.equal(execution.status,0);
  const proof = parseCalculationProof(result.proof);
  assert.ok(proof?.transfer_metrics, request.module+'/'+request.operation);
  const fields = JSON.parse(proof.result);
  let projected = 0;
  for (const key of Object.keys(proof.transfer_metrics)) {
    const field = fields[key];
    if (!(typeof field === 'string' || Number.isSafeInteger(field)) || !/^-?\d+(?:[/.]\d+)?$/u.test(String(field))) continue;
    const value = proofValue(proof,[key],field,'receipt.'+key);
    assert.equal(value.context.semantic,proof.transfer_metrics[key].semantic);
    projected++;
  }
  modules[request.module] = (modules[request.module]??0)+1;
  checks.push({module:request.module,operation:request.operation,request_sha256:hash(input),
    metrics:Object.keys(proof.transfer_metrics).length,top_level_scalar_projections:projected});
}
const source=spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).stdout.trim();
assert.equal(Object.keys(modules).length,5);
assert.equal(checks.length,108);
console.log(JSON.stringify({source_commit:source,release_cli_sha256:hash(readFileSync(native)),fixtures_sha256:hash(fixtures.stdout.trim()),
  source:'tests/verify-finance-comparison.py --requests',previous_comparisons:84,unique_component_requests:requests.size,
  valid_recipes:checks.length,modules,total_top_level_projections:checks.reduce((n,row)=>n+row.top_level_scalar_projections,0),
  rejections,checks},null,2));
