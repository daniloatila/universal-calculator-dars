import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { parseCalculationProof } from '../../../apps/web/src/calculation-proof.ts';
import { arithmeticPlan, arithmeticValue, compareValues, derivedValue, literalValue, proofValue } from '../../../apps/web/src/transfer-value.ts';
import type { TransferValue } from '../../../apps/web/src/transfer-value.ts';
import { compileFormula } from '../../../apps/web/src/formula-expression.ts';

const [source, output] = process.argv.slice(2);
assert.ok(source && /^[\da-f]{40}$/.test(source) && output, 'Pass the implementation SHA and an output file');
const testFile = 'apps/web/tests/transfer-value.test.mts';
execFileSync('git', ['diff','--quiet',source,'--','apps/web/src',testFile,'crates']);
const tests = execFileSync('git',['show',source+':'+testFile],{encoding:'utf8'});
const tap = execFileSync(process.execPath,['--experimental-strip-types','--test','--test-reporter=tap',testFile],{encoding:'utf8'});
assert.match(tap, /^# fail 0$/m);
assert.match(tap, /^# skipped 0$/m);
const cli = resolve('target/release/dars'+(process.platform==='win32'?'.exe':''));
const digest = (bytes: Buffer|string) => createHash('sha256').update(bytes).digest('hex');
function standard(expression:string) {
  const native = JSON.parse(execFileSync(cli,['standard-record',expression],{encoding:'utf8'}));
  const proof = parseCalculationProof({...native.proof,standard_value:native.value});
  assert.ok(proof && proof.engine_version==='0.6.2' && proof.module==='standard');
  return proof;
}
function calculate(left:TransferValue,op:string,right:TransferValue,target:string,id:string) {
  const {expression} = arithmeticPlan(left,op,right,target);
  const proof = standard(expression);
  return {proof,result:arithmeticValue(left,op,right,proof,id,target)};
}

// Read only lists of quoted atoms from the independently specified test table.
function caseRows(table: string, fields: number) {
  const start = tests.indexOf('const '+table+':');
  const end = tests.indexOf('];',start);
  assert.ok(start>=0 && end>start);
  return tests.slice(start,end).split(/\r?\n/).slice(1).filter(s=>s.trim()).map(line=>{
    assert.match(line,/^\s*\[(?:'[^']*',)*'[^']*'\],\s*$/);
    const row = Array.from(line.matchAll(/'([^']*)'/g),m=>m[1]!);
    assert.equal(row.length,fields);
    return row;
  });
}
const verified = caseRows('examples',7).map(([a,ua,op,b,ub,target,expected])=>{
  const test = `dimensional Rust proof: (${a} ${ua}) ${op} (${b} ${ub}) = ${expected} ${target}`;
  assert.ok(tap.split('\n').some(line=>line.startsWith('ok ') && line.trimEnd().endsWith(' - '+test)));
  const left = literalValue(a!,ua,'left');
  const right = literalValue(b!,ub,'right');
  const {proof,result} = calculate(left,op!,right,target!,'result');
  assert.deepEqual([result.canonical,result.unit],[expected,target]);
  return {test, expected:{value:expected,unit:target}, left, operator:op, right, result, proof};
});
const rejected = caseRows('invalid',6).map(([a,ua,op,b,ub,target])=>{
  let reason = '';
  try {
    arithmeticPlan(literalValue(a!,ua),op!,literalValue(b!,ub),target);
  } catch(error) {
    assert.ok(error instanceof Error);
    reason = error.message;
  }
  assert.ok(['unit','semantic_mismatch'].includes(reason));
  return {left:{value:a,unit:ua},operator:op,right:{value:b,unit:ub},requested_unit:target,error:reason};
});
assert.equal(verified.length,17);
assert.equal(rejected.length,13);
const chained = [['m*s','s*m'],['m/s','m*s^-1'],['s*m/m','s']].map(([from,to])=>{
  const first=calculate(literalValue('1',from,'left'),'+',literalValue('2',to,'right'),to!,'sum');
  assert.equal(first.result.dimension,literalValue('3',to).dimension);
  const checkFirst=compareValues(first.result,'eq',literalValue('3',to));
  const second=calculate(first.result,'+',literalValue('1',to,'increment'),to!,'incremented');
  const checkSecond=compareValues(second.result,'eq',literalValue('4',from));
  assert.deepEqual([first.result.canonical,second.result.canonical,checkFirst,checkSecond],['3','4','true','true']);
  return {from,to,first,second,checkFirst,checkSecond};
});
const request={module:'converter',schema:1,operation:'convert',input:'36',options:{from:'km/h',to:'m/s'}};
const converterProof=parseCalculationProof(JSON.parse(execFileSync(cli,['tool',JSON.stringify(request)],{encoding:'utf8'})).proof);
assert.ok(converterProof && converterProof.engine_version==='0.6.2');
const speed=proofValue(converterProof,[],converterProof.result,'speed');
const comparison=compareValues(speed,'eq',literalValue('10','m*s^-1'));
const added=calculate(literalValue('10','m*s^-1','other speed'),'+',speed,'m*s^-1','total');
assert.deepEqual([speed.canonical,comparison,added.result.canonical,added.result.dimension],['10','true','20','speed']);
const expression=compileFormula('cost/duration',new Map([['cost',{value:'5',unit:'USD'}],['duration',{value:'2',unit:'s'}]]),'USD/s');
const rateProof=standard(expression),rate=derivedValue(rateProof,[],'USD/s','price per second');
assert.deepEqual([rate.canonical,rate.kind],['5/2','opaque']);
assert.throws(()=>arithmeticPlan(rate,'*',literalValue('2','s'),'USD'),/semantic_mismatch/u);
writeFileSync(output,JSON.stringify({
  source_commit:source, cli_sha256:digest(readFileSync(cli)), test_source_sha256:digest(tests),
  node:process.version, targeted_tests_passed:Number(/^# pass (\d+)$/m.exec(tap)![1]),
  method:'Expected quantities are fixed in the hand-reduced test table. Every accepted arithmetic plan was independently checked against that table using a fresh Rust Standard record. Each invalid request stopped during planning.',
  verified, rejected, chained, converter:{request,proof:converterProof,speed,comparison,added},
  formula_rate:{expression,proof:rateProof,rate,generic_product_error:'semantic_mismatch'},
},null,2)+'\n');
console.log(verified.length+' Rust records, '+rejected.length+' rejected plans.');
