import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { arithmeticPlan, arithmeticValue, compareValues, convertedCurrency, currencyConversionPlan, dependentValue,
  derivedValue, isTransferValue, literalValue, proofLeafText, proofValue } from '../src/transfer-value.ts';
import { fraction, order } from '../src/transfer-rational.ts';
import { parseCalculationProof, parseCalculationProofFile, serializeCalculationProof } from '../src/calculation-proof.ts';
import type { CalculationProof } from '../src/calculation-proof.ts';
import type { TransferValue } from '../src/transfer-value.ts';
const cli=fileURLToPath(new URL('../../../target/release/'+(process.platform==='win32'?'dars.exe':'dars'),import.meta.url));
function invoke(...args:string[]) {
  const {status,stdout,stderr}=spawnSync(cli,args,{encoding:'utf8',timeout:6000});
  assert.equal(status,0,stderr+stdout);return JSON.parse(stdout);
}
function standard(input:string):CalculationProof {
  const reply=invoke('standard-record',input);
  const proof=parseCalculationProof({...reply.proof,standard_value:reply.value});
  assert.ok(proof);return proof;
}
function engine(module:string,op:string,input:object|string, options:Record<string,string>={}):CalculationProof {
  const transfer=['financial','business','tax','loans','investment'].includes(module);
  const reply=invoke('tool',JSON.stringify({module,schema:1,operation:op,input:typeof input==='string'?input:JSON.stringify(input),
    options,...(transfer?{transfer_context:true}:{})}));
  const proof=parseCalculationProof(reply.proof);assert.ok(proof);return proof;
}
function read(p:CalculationProof,path:string[]=[],id='p') { return proofValue(p,path,proofLeafText(p,path),id); }
function combine(a:TransferValue,op:string,b:TransferValue,unit?:string) {
  const {expression}=arithmeticPlan(a,op,b,unit);
  return arithmeticValue(a,op,b,standard(expression),'derived',unit);
}
function compound(currency:string,periods=1,rate='0.10') {
  return engine('financial','compound_interest',{principal:'100',periods,rate},{currency});
}
test('financial transfer uses the actual Rust metric catalog, lifetime and currency',()=>{
  const br=read(compound('BRL'),['amount_exact'],'a'),us=read(compound('USD'),['amount_exact'],'b');
  assert.equal(br.canonical,'110');assert.equal(br.display,'110.00');assert.equal(br.context.horizon,'1');
  assert.equal(br.context.periodicity,'abstract_period');assert.equal(br.context.semantic,'loan_or_deposit_final_value');
  assert.equal(us.context.currency,'USD');assert.equal(br.provenance.path,'amount_exact');
  for(const op of ['+','-']) assert.throws(()=>arithmeticPlan(br,op,us),/unit|semantic_mismatch/u);
  for(const relation of ['eq','gt','lt'] as const) assert.throws(()=>compareValues(br,relation,us),/unit|semantic_mismatch/u);
  assert.throws(()=>arithmeticPlan(br,'+',read(compound('BRL',2),['amount_exact'])),/semantic_mismatch/u);
  const delta=combine(read(compound('BRL',1,'0.12'),['amount_exact']),'-',br);
  assert.equal(delta.canonical,'2');assert.equal(delta.unit,'BRL');assert.equal(compareValues(delta,'gt',literalValue('0')),'true');
  const historical={...compound('BRL')};delete historical.transfer_metrics;
  assert.equal(read(historical,['amount_exact']).context.currency,'BRL');
  const proof=compound('BRL');assert.deepEqual(parseCalculationProofFile(serializeCalculationProof(proof)),proof);
});
test('exchange uses a declared positive rate, destination, source and valid calendar date',()=>{
  const a=read(compound('BRL'),['amount_exact'],'br');
  const fx=currencyConversionPlan(a,'USD','1/5','2026-12-02','synthetic exercise');
  const usd=convertedCurrency(a,'USD','1/5','2026-12-02','synthetic exercise',standard(fx.expression),'fx');
  assert.equal(usd.canonical,'22');assert.equal(usd.context.currency,'USD');assert.equal(usd.context.fx_rate,'1/5');
  assert.equal(usd.provenance.kind,'currency_conversion');assert.deepEqual(usd.provenance.parents,['br']);
  assert.equal(compareValues(usd,'lt',read(compound('USD'),['amount_exact'])),'true');
  for(const [date,rate,label] of [['2026-02-30','1','table'],['2026-02-01','0','table'],['2026-02-01','1','']])
    assert.throws(()=>currencyConversionPlan(a,'USD',rate!,date!,label!),/domain/u);
});
test('monthly and annual rates, nominal and effective rates, margin and markup, gross and net cannot be interchanged',()=>{
  const effective=(periods:number)=>engine('financial','equivalent_rate',{rate:'0.12',from_periods_per_year:12,to_periods_per_year:periods});
  const monthly=read(effective(12),['rate']),annual=read(effective(1),['rate']);
  const nominal=read(engine('financial','nominal_effective',{rate:'0.12',compounds:12,direction:'effective_to_nominal'}),['rate']);
  assert.equal(monthly.context.periodicity,'12');assert.equal(annual.context.periodicity,'1');assert.equal(nominal.context.rate_nature,'nominal');
  for(const item of [monthly,nominal]) assert.throws(()=>compareValues(item,'eq',annual),/semantic_mismatch/u);
  const price=engine('business','price',{unit_cost:'100',markup:'0.25',quote_to_minor:true});
  const margin=read(price,['margin']),markup=read(price,['markup']);
  assert.equal(margin.canonical,'1/5');assert.equal(markup.canonical,'1/4');
  assert.throws(()=>arithmeticPlan(margin,'+',markup),/semantic_mismatch/u);
  assert.throws(()=>derivedValue(standard('1'),[margin,markup],'1','mixed formula'),/semantic_mismatch/u);
  const tax=engine('tax','br_payroll',{date:'2026-01-31',gross:'6000'});
  assert.throws(()=>compareValues(read(tax,['gross']),'eq',read(tax,['net_after_inss_and_irrf'])),/semantic_mismatch/u);
});
test('Standard retains the certified sqrt enclosure, and branches distinguish a representative square from mathematical certainty',()=>{
  const r=read(standard('sqrt(2)'),[],'root'),two=literalValue('2'),squared=combine(r,'^',two);
  assert.equal(r.exactness,'approximate');assert.ok(r.interval);
  assert.equal(squared.exactness,'approximate');assert.ok(squared.interval);
  assert.ok(order(fraction(squared.interval.lower),fraction('2'))<0);
  assert.ok(order(fraction(squared.interval.upper),fraction('2'))>0);
  for(const op of ['lt','gt','eq'] as const) assert.equal(compareValues(squared,op,two),'indeterminate');
  assert.equal(compareValues(squared,'eq',two,'1e-40'),'true');
  assert.equal(compareValues(squared,'lt',literalValue('3')),'true');
  assert.equal(compareValues(squared,'gt',literalValue('3')),'false');
  assert.equal(read(standard('1/3')).canonical,'1/3');
  const numerical=dependentValue(read(standard('2')),[r],'unknown call');
  assert.equal(numerical.exactness,'approximate');assert.equal(numerical.interval,undefined);
  assert.equal(compareValues(numerical,'gt',literalValue('1')),'indeterminate');
});
test('length and duration remain distinct, scaled units require a target, affine temperatures retain their nature',()=>{
  const metre=literalValue('1','m'),cm=literalValue('20','cm');
  assert.throws(()=>arithmeticPlan(metre,'+',literalValue('1','s')),/unit/u);
  assert.throws(()=>arithmeticPlan(metre,'+',cm),/unit/u);
  const added=combine(metre,'+',cm,'cm');
  assert.equal(added.canonical,'120');assert.equal(added.unit,'cm');assert.equal(added.provenance.kind,'unit_conversion');
  const absolute=read(engine('converter','convert','20',{from:'degC',to:'K'}));
  const difference=read(engine('converter','convert','20',{from:'delta_degC',to:'delta_K'}));
  assert.equal(absolute.dimension,'absolute_temperature');assert.equal(difference.dimension,'temperature_difference');
  assert.throws(()=>compareValues(absolute,'eq',difference),/unit/u);
  assert.throws(()=>combine(absolute,'+',absolute),/unit/u);
  assert.throws(()=>literalValue('2026-12-02','day'),/domain/u);
});
test('sampling uncertainty, stopping tolerance and working precision do not supply a certified interval',()=>{
  const p=engine('simulation','monte_carlo',{model:'distribution',distribution:'normal',parameters:{mean:'3',sd:'2'},samples:512,seed:'42',bins:12});
  const quantile=read(p,['quantiles','p50'],'simulation');
  assert.equal(quantile.kind,'statistic');assert.equal(quantile.exactness,'approximate');
  assert.equal(quantile.interval,undefined);
  assert.equal(compareValues(quantile,'gt',literalValue('0')),'indeterminate');
  const summary=engine('statistics','descriptive',{values:['1','2','3']});
  const exact=read(summary,['exact','mean']);assert.equal(exact.canonical,'2');assert.equal(exact.exactness,'exact');
  const approx=dependentValue(exact,[quantile],'summary');assert.equal(approx.exactness,'approximate');assert.equal(approx.interval,undefined);
  assert.throws(()=>proofValue(summary,['exact','mean'],'5','changed'),/invalid_reference/u);
});
test('historical transfer metadata has a bounded structural validator and opaque projections fail closed',()=>{
  const a=read(standard('sqrt(2)'));
  assert.ok(isTransferValue(a));assert.equal(isTransferValue({...a,extra:true}),false);
  assert.equal(isTransferValue({...a,interval:{lower:'3',upper:'2'}}),false);
  const price=engine('business','price',{unit_cost:'100',markup:'0.25',quote_to_minor:true});
  const code=read(price,['currency_scale']);
  assert.equal(code.kind,'opaque');assert.throws(()=>arithmeticPlan(code,'*',literalValue('2')),/semantic_mismatch/u);
  assert.throws(()=>literalValue('1'.repeat(10000)),/domain|limit/u);
});
