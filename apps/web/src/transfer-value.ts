import type { CalculationProof, FinanceTransferMetric } from './calculation-proof.ts';
import { divide, fraction, intervalOp, minus, order, plus, render, times } from './transfer-rational.ts';
import type { Fraction, Range } from './transfer-rational.ts';
import { compatibleUnits, isCurrencyUnit, matchesPowerUnit, matchesProductUnit, unitDimensions } from './formula-expression.ts';

type Kind = 'scalar' | 'quantity' | 'money' | 'financial' | 'statistic' | 'opaque';
type Origin = {
  kind: 'literal'|'engine'|'derived'|'unit_conversion'|'currency_conversion'|'displayed_scalar';
  source: string; parents: string[]; module?: string; operation?: string; algorithm?: string;
  engine?: string; path?: string; notation?: string;
};
export type TransferValue = {
  version: 1; kind: Kind; canonical: string; display: string; unit: string; dimension: string;
  exactness: 'exact'|'approximate'; interval?: {lower:string;upper:string};
  precision?: number; tolerance?: string; errorEstimate?: string; limitation?: string;
  context: Record<string,string>; required: string[]; provenance: Origin;
};
const financialModules = new Set(['financial','investment','business','loans','tax']);
const unitPattern = /^[A-Za-z0-9°Δ_%][A-Za-z0-9°Δ_%.*^/ -]{0,63}$/u;
const missing = new Set(['','null','unspecified','unknown']);
const zero: Fraction = [0n,1n], one: Fraction = [1n,1n];
const linearScales: Record<string,[string,string]> = {
  m:['length','1'],cm:['length','1/100'],mm:['length','1/1000'],km:['length','1000'],
  s:['time','1'],ms:['time','1/1000'],min:['time','60'],h:['time','3600'],
  g:['mass','1/1000'],kg:['mass','1'],delta_K:['temperature_difference','1'],
  delta_degC:['temperature_difference','1'],delta_degF:['temperature_difference','5/9'],
};
function fail(reason:string):never { throw new Error(reason); }
function text(value:unknown,limit:number):value is string {
  return typeof value==='string' && value.length>0 && value.length<=limit && !/[\u0000-\u001f\u007f-\u009f]/u.test(value);
}
function rec(value:unknown): value is Record<string,unknown> { return value!==null && typeof value==='object' && !Array.isArray(value); }
function sourceId(source:string) { return text(source,256) ? source : fail('invalid_reference'); }
function singleFactor(factors: Map<string,number>): string|undefined {
  if (factors.size === 1) {
    for (const [symbol,power] of factors) if (power === 1) return symbol;
  }
}
function unitKind(unit:string):[Kind,string] {
  if (!unitPattern.test(unit)) fail('unit');
  if (unit==='1') return ['scalar','dimensionless'];
  if (['K','degC','degF','degR','°C','°F','°R'].includes(unit)) return ['quantity','absolute_temperature'];
  // These converter and percentage labels can be transported intact. They
  // have no coefficient or affine transform in the compound-unit grammar.
  if (unit==='L/100km' || unit==='%' || unit==='°') return ['quantity',unit];
  if (!/^[A-Za-z][A-Za-z0-9_]{0,15}$/u.test(unit)) {
    const factors=unitDimensions(unit);
    // Formula Studio can verify a user-defined price or monetary rate. Its
    // unit alone does not declare the financial semantics for generic flows.
    for (const symbol of factors.keys()) if (isCurrencyUnit(symbol)) return ['opaque',unit];
    if (!factors.size) return ['scalar','dimensionless'];
    unit=singleFactor(factors)??unit;
  }
  if (Object.hasOwn(linearScales,unit)) return ['quantity',linearScales[unit]![0]];
  // A financial proof supplies its currency explicitly. Standalone units only use the calculator's supported currencies.
  if (isCurrencyUnit(unit)) return ['money','currency'];
  return ['quantity',unit];
}
export function literalValue(value:string,unit='1',source='literal'):TransferValue {
  const [kind,dimension]=unitKind(unit);
  return {version:1,kind,canonical:render(fraction(value)),display:value,unit,dimension,exactness:'exact',
    context:kind==='money'?{currency:unit}:{},required:[],provenance:{kind:'literal',source:sourceId(source),parents:[]}};
}
function bounds(value:TransferValue):Range|undefined {
  if (value.interval) return [fraction(value.interval.lower),fraction(value.interval.upper)];
  if (value.exactness==='exact') { const q=fraction(value.canonical); return [q,q]; }
}
function enclosure(range:Range) { return {lower:render(range[0]),upper:render(range[1])}; }

const proofTrees=new WeakMap<CalculationProof,unknown>();
function tree(proof:CalculationProof):unknown {
  if (proofTrees.has(proof)) return proofTrees.get(proof);
  // Read the numeric lexemes without an intermediate IEEE-754 number.
  const decoded:unknown=JSON.parse(proof.result.replace(/"(?:[^"\\]|\\[\s\S])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/gu,
    token=>token.startsWith('"')?token:JSON.stringify(token)));
  proofTrees.set(proof,decoded);
  return decoded;
}
export function proofLeafText(proof:CalculationProof,path:readonly string[]):string {
  if (!path.length) return proof.result;
  if (path.length>24) fail('limit');
  let node=tree(proof);
  for (const key of path) {
    if (!key || key.length>128 || !node || typeof node!=='object' || !Object.hasOwn(node,key)) fail('invalid_reference');
    node=(node as Record<string,unknown>)[key];
  }
  if (typeof node!=='string') fail('domain');
  return node;
}
function provenance(proof:CalculationProof,source:string,path:readonly string[]):Origin {
  return {kind:'engine',source:sourceId(source),parents:[],module:proof.module,operation:proof.operation,
    algorithm:proof.algorithm_version,engine:proof.engine_version,path:path.join('.'),
    ...(proof.expression_locale?{notation:proof.expression_locale}:{})};
}
function financeMetric(proof:CalculationProof,path:readonly string[]):FinanceTransferMetric|undefined {
  const rawKey=path.at(-1)??'', key=rawKey.replace(/_exact$/u,'');
  // A top-level descriptor must never be applied to an arbitrary nested field of the same name.
  if (!(path.length===1 || (path.length===2 && path[0]==='summary'))) return undefined;
  const descriptor=proof.transfer_metrics?.[key];
  if (descriptor) {
    const represented=rawKey.endsWith('_exact')?descriptor.canonical:descriptor.presentation;
    if(represented!==null && !order(fraction(represented),fraction(proofLeafText(proof,path)))) return descriptor;
    return undefined;
  }
  // The original schema-1 compound-interest receipt stored exact rationals, currency and horizon.
  // No other financial metric is inferred from a historical result's field name.
  if (path.length!==1 || proof.module!=='financial' || proof.operation!=='compound_interest' ||
    (key!=='amount'&&key!=='interest')) return undefined;
  const result=tree(proof); if(!rec(result)) return undefined;
  const exact=result[key+'_exact'],shown=result[key]; if(typeof exact!=='string' || typeof shown!=='string') return undefined;
  const input:unknown=JSON.parse(proof.normalized);
  const currency=proof.units.currency??proof.options.currency??proof.variables.currency;
  if (!rec(input)||!Number.isSafeInteger(input.periods)||typeof currency!=='string') return undefined;
  return {semantic:key==='amount'?'loan_or_deposit_final_value':'lump_sum_interest_earned',unit:'money',
    required:['periodicity','horizon','reference_date'],context:{currency,periodicity:'abstract_period',horizon:String(input.periods),reference_date:'t0',
      calculation_basis:key==='amount'?'principal_and_interest_at_horizon':'final_value_less_initial_principal'},
    exactness:'exact',canonical:exact,presentation:shown,source:'canonical'};
}
export function proofValue(proof:CalculationProof,path:readonly string[],raw:unknown,source:string):TransferValue {
  const leaf=proofLeafText(proof,path);
  if (!(typeof raw==='string' && raw===leaf || typeof raw==='number' && Number.isSafeInteger(raw) && String(raw)===leaf)) fail('invalid_reference');
  const result=literalValue(leaf,'1',source);
  result.provenance=provenance(proof,source,path);
  result.exactness=proof.exactness==='exact'?'exact':'approximate';
  if (proof.precision!==null) result.precision=proof.precision;
  if (proof.tolerance!==null) result.tolerance=proof.tolerance;
  if (financialModules.has(proof.module)) {
    const metric=financeMetric(proof,path);
    if (metric) {
      result.kind=metric.unit==='money'?'money':'financial';
      result.unit=metric.unit==='money'?metric.context.currency??'unknown_currency':metric.unit==='rate'?'1':metric.unit;
      result.dimension=metric.unit==='money'?'currency':metric.unit;
      result.required=[...new Set([...metric.required,'semantic','calculation_basis',...(metric.context.currency?['currency']:[])])];
      result.context={...metric.context,semantic:metric.semantic};
      result.canonical=render(fraction(metric.canonical??leaf));
      result.display=metric.presentation??leaf;
      result.exactness=metric.canonical!==null && metric.exactness==='exact'?'exact':'approximate';
    } else { result.kind='opaque'; result.dimension='unclassified_financial_metric'; result.exactness='approximate'; }
  } else if (proof.module==='standard' && !path.length) {
    const stored=proof.standard_value;
    if (stored?.startsWith('i:')) {
      const [,lo,hi]=stored.split(':');
      const lower=fraction(lo!),upper=fraction(hi!);
      if (proof.exactness!=='approximate' || order(lower,upper)>=0) fail('invalid_response');
      result.interval=enclosure([lower,upper]);
    } else if (proof.exactness==='approximate' && proof.method==='standard_certified_interval' && proof.error_bound!==null) {
      const midpoint=fraction(leaf),error=fraction(proof.error_bound);
      if(order(error,zero)<0) fail('invalid_response');
      result.interval=enclosure([minus(midpoint,error),plus(midpoint,error)]);
    }
  } else if (proof.module==='converter' && !path.length && proof.units.to) {
    result.unit=proof.units.to;
    [result.kind,result.dimension]=unitKind(result.unit);
    if (proof.operation==='currency') {
      result.kind='money';result.dimension='currency';result.context={currency:result.unit};
    } else result.dimension=proof.domain;
  } else if (proof.module==='physics-engineering' && path.length===3 && path[0]==='values' && path[2]==='value' && proof.units[path[1]!]) {
    result.unit=proof.units[path[1]!]!;
    [result.kind,result.dimension]=unitKind(result.unit);
  } else if (proof.module==='date-time' && path.length===1 && proof.units[path[0]!]) {
    result.kind='quantity';result.unit=proof.units[path[0]!]!;
    result.dimension=unitKind(result.unit)[1];
    result.context={calendar_quantity:proof.operation+'.'+path[0]};
    result.required=['calendar_quantity'];
  } else if (proof.module==='statistics'||proof.module==='simulation'||proof.module==='probability') {
    result.kind='statistic';
    result.context={statistical_nature:proof.module+'.'+proof.operation,measure:path.join('.')||proof.operation};
    result.required=['statistical_nature','measure'];
    if (proof.module==='statistics' && path.length===2 && path[0]==='exact') result.exactness='exact';
    if (proof.module==='simulation') {
      result.exactness='approximate';
      result.limitation='Statistical estimates and sampling intervals are not deterministic error enclosures.';
    }
  } else if (proof.module!=='scientific' || path.length!==0) {
    result.kind='opaque';result.dimension=proof.module+'.field';
    result.context={operation:proof.operation,field:path.join('.')||'result'};
  }
  if (proof.error_bound && proof.module!=='standard') result.errorEstimate=proof.error_bound;
  if (result.exactness==='approximate' && !result.interval && !result.limitation)
    result.limitation='No certified enclosure for this quantity.';
  return result;
}
export function hasSpecializedContext(v:TransferValue):boolean {
  return v.kind==='opaque'||v.kind==='financial'||v.kind==='statistic'||v.dimension==='absolute_temperature'||
    v.kind==='money' && Object.hasOwn(v.context,'semantic');
}
export function sameUnit(left:string,right:string) {
  return left===right || compatibleUnits(left,right);
}
// An engine can supply a physical meaning beyond the unit, such as speed.
// Keep that meaning when the other operand carries only its declared unit.
function physicalDomain(value:TransferValue) {
  if (value.kind==='quantity' && value.dimension!==unitKind(value.unit)[1]) return value.dimension;
}
function sameContext(left:TransferValue,right:TransferValue) {
  if (left.kind==='opaque'||right.kind==='opaque') fail('semantic_mismatch');
  if (left.kind!==right.kind) fail('unit');
  if (left.dimension!==right.dimension && (left.kind!=='quantity' || !sameUnit(left.unit,right.unit) ||
    (physicalDomain(left) && physicalDomain(right)))) fail('unit');
  const keys=new Set([...left.required,...right.required,...['semantic','currency','rate_nature','nature','periodicity'].filter(k=>
    Object.hasOwn(left.context,k) || Object.hasOwn(right.context,k))]);
  for (const key of keys) {
    const a=left.context[key],b=right.context[key];
    if (a===undefined || b===undefined || missing.has(a) || missing.has(b) || a!==b) fail('semantic_mismatch');
  }
}
function linearScale(unit:string) {
  const symbol=/[*/^]/u.test(unit) ? singleFactor(unitDimensions(unit)) : unit;
  return symbol && Object.hasOwn(linearScales,symbol) ? linearScales[symbol] : undefined;
}
function factor(unit:string,target:string):Fraction {
  if (sameUnit(unit,target)) return one;
  const from=linearScale(unit),to=linearScale(target);
  if (!from || !to || from[0]!==to[0]) fail('unit');
  return divide(fraction(from[1]),fraction(to[1]));
}
function scaled(q:string,scale:Fraction) { return render(times(fraction(q),scale)); }
function scaledRange(q:TransferValue,scale:Fraction):Range|undefined {
  const r=bounds(q);
  return r && [times(r[0],scale),times(r[1],scale)];
}
const plain=(v:TransferValue)=>v.kind==='scalar' && sameUnit(v.unit,'1') && !Object.keys(v.context).length;
function strictZero(v:TransferValue) {
  return plain(v) && v.provenance.kind==='literal' && v.exactness==='exact' && fraction(v.canonical)[0]===0n;
}
function comparable(left:TransferValue,right:TransferValue) {
  if(left.kind==='opaque'||right.kind==='opaque') fail('semantic_mismatch');
  if (strictZero(left) || strictZero(right)) return;
  sameContext(left,right);
  if (!sameUnit(left.unit,right.unit)) fail('unit');
}
export function compareValues(left:TransferValue,op:'lt'|'gt'|'eq',right:TransferValue,tolerance?:string):'true'|'false'|'indeterminate' {
  comparable(left,right);
  if (!['lt','gt','eq'].includes(op) || (op!=='eq' && tolerance!==undefined)) fail('domain');
  const tol=tolerance===undefined?zero:fraction(tolerance);
  if (order(tol,zero)<0) fail('domain');
  const a=bounds(left),b=bounds(right);
  if(!a||!b) return 'indeterminate';
  if (op==='lt') return order(a[1],b[0])<0?'true':order(a[0],b[1])>=0?'false':'indeterminate';
  if (op==='gt') return order(a[0],b[1])>0?'true':order(a[1],b[0])<=0?'false':'indeterminate';
  const min=minus(a[0],b[1]),max=minus(a[1],b[0]),negTol=minus(zero,tol);
  if (order(min,negTol)>=0 && order(max,tol)<=0) return 'true';
  if (order(min,tol)>0 || order(max,negTol)<0) return 'false';
  return 'indeterminate';
}
function planned(left:TransferValue,op:string,right:TransferValue,target?:string) {
  if(!['+','-','*','/','^'].includes(op)) fail('domain');
  if(left.kind==='opaque'||right.kind==='opaque') fail('semantic_mismatch');
  let a=one,b=one,template:TransferValue|undefined,unit='1';
  if (op==='+'||op==='-') {
    sameContext(left,right);
    if(left.dimension==='absolute_temperature') fail('unit'); // Use Converter to express an explicit affine/difference operation.
    unit=target??left.unit;
    if(!target && !sameUnit(left.unit,right.unit)) fail('unit');
    a=factor(left.unit,unit);b=factor(right.unit,unit);
    template=left.dimension!==right.dimension && physicalDomain(right) ? right : left;
  } else if (plain(right) && (op==='*'||op==='/')) {
    unit=target??left.unit;a=factor(left.unit,unit);template=left;
  } else if (plain(left)&&op==='*') {
    unit=target??right.unit;b=factor(right.unit,unit);template=right;
  } else if (plain(left)&&plain(right)) {
    if(target!==undefined && !sameUnit(target,'1')) fail('unit');
    unit=target??'1';
  } else {
    if(hasSpecializedContext(left)||hasSpecializedContext(right)||left.kind==='money'||right.kind==='money') fail('semantic_mismatch');
    if(!target) fail('unit');
    if (op==='^') {
      if (!plain(right)||right.exactness!=='exact'||!/^-?\d{1,2}$/u.test(right.canonical) ||
        !matchesPowerUnit(left.unit,Number(right.canonical),target)) fail('unit');
    } else if ((op!=='*' && op!=='/') || !matchesProductUnit(left.unit,op,right.unit,target)) fail('unit');
    unit=target;
  }
  if ((left.dimension==='absolute_temperature'||right.dimension==='absolute_temperature') && op!=='-') fail('unit');
  if (unitKind(unit)[0]==='opaque') fail('semantic_mismatch');
  const expression='('+scaled(left.canonical,a)+')'+op+'('+scaled(right.canonical,b)+')';
  return {a,b,template,unit,expression};
}
export function arithmeticPlan(left:TransferValue,op:string,right:TransferValue,targetUnit?:string) {
  const {expression,unit}=planned(left,op,right,targetUnit);
  return {expression,unit};
}
function sources(inputs:readonly TransferValue[]):string[] {
  const ids=[...new Set(inputs.map(v=>v.provenance.source))];
  if(ids.length>256) fail('resource_budget');
  return ids;
}
function withTag(result:TransferValue,template:TransferValue,unit=template.unit) {
  result.kind=template.kind; result.unit=unit;
  result.dimension=template.kind==='quantity' && unit!==template.unit
    ? physicalDomain(template)??unitKind(unit)[1] : template.dimension;
  result.context={...template.context};result.required=[...template.required];
}
export function arithmeticValue(left:TransferValue,op:string,right:TransferValue,proof:CalculationProof,source:string,targetUnit?:string):TransferValue {
  const plan=planned(left,op,right,targetUnit);
  if (proof.module!=='standard'||proof.operation!=='evaluate'||proof.expression!==plan.expression) fail('unverified');
  const result=proofValue(proof,[],proof.result,source);
  if (plan.template) withTag(result,plan.template,plan.unit);
  else { result.unit=plan.unit; [result.kind,result.dimension]=unitKind(plan.unit); }
  result.provenance.kind=order(plan.a,one)!==0||order(plan.b,one)!==0?'unit_conversion':'derived';
  result.provenance.parents=sources([left,right]);
  if(left.exactness==='approximate'||right.exactness==='approximate') {
    result.exactness='approximate';
    const la=scaledRange(left,plan.a),rb=scaledRange(right,plan.b);
    // Dividing by, or exponentiating around, a possible singularity cannot be verified.
    if(op==='/' && (!rb || order(rb[0],zero)<=0 && order(rb[1],zero)>=0)) fail('uncertain_domain');
    const r=la&&rb?intervalOp(la,op,rb):undefined;
    if (r) { result.interval=enclosure(r); delete result.limitation; }
    else { delete result.interval; result.limitation='No certified enclosure for this dependent operation.'; }
    delete result.errorEstimate; // Bounds for the engine call alone cannot certify a dependent result.
  }
  return result;
}
/** Used for general functions where no operation-specific enclosure rule is known. */
export function dependentValue(own:TransferValue,inputs:readonly TransferValue[],source:string):TransferValue {
  const result={...own,provenance:{...own.provenance,kind:'derived' as const,source:sourceId(source),parents:sources(inputs)}};
  if (inputs.some(v=>v.exactness==='approximate')) {
    result.exactness='approximate'; delete result.interval;delete result.errorEstimate;
    result.limitation='The engine evaluated the supplied representatives. A certified enclosure of the original quantities is unavailable.';
  }
  return result;
}
export function derivedValue(proof:CalculationProof,inputs:readonly TransferValue[],unit:string,source:string):TransferValue {
  if(proof.module!=='standard' && proof.module!=='scientific') fail('unverified');
  const value=proofValue(proof,[],proof.result,source);
  const specialized=inputs.filter(hasSpecializedContext);
  const first=specialized[0];
  if(first) {
    if(first.kind==='opaque' || first.unit!==unit) fail('semantic_mismatch');
    for(const input of inputs) {
      if(input===first || plain(input)) continue;
      sameContext(first,input);
      if(input.unit!==unit) fail('semantic_mismatch');
    }
    withTag(value,first);
  } else {
    value.unit=unit;[value.kind,value.dimension]=unitKind(unit);
    if(value.kind==='money') value.context={currency:unit};
  }
  if(!inputs.length) return value;
  return dependentValue(value,inputs,source);
}
function fxDate(value:string) {
  if (!/^\d{4}-\d\d-\d\d$/u.test(value)) return false;
  const timestamp=Date.parse(value+'T00:00:00Z');
  return Number.isFinite(timestamp) && new Date(timestamp).toISOString().slice(0,10)===value;
}
export function currencyConversionPlan(value:TransferValue,to:string,rate:string,referenceDate:string,rateSource:string) {
  if (value.kind!=='money' || !isCurrencyUnit(to) || to===value.unit || !fxDate(referenceDate) ||
    !text(rateSource,160) || order(fraction(rate),zero)<=0) fail('domain');
  return {expression:'('+value.canonical+')*('+render(fraction(rate))+')',unit:to};
}
export function convertedCurrency(value:TransferValue,to:string,rate:string,referenceDate:string,rateSource:string,
  proof:CalculationProof,source:string):TransferValue {
  const plan=currencyConversionPlan(value,to,rate,referenceDate,rateSource);
  if (proof.module!=='standard'||proof.expression!==plan.expression) fail('unverified');
  const result=proofValue(proof,[],proof.result,source);
  withTag(result,value,to);
  result.context={...result.context,currency:to,fx_from:value.unit,fx_to:to,fx_rate:rate,fx_date:referenceDate,fx_source:rateSource};
  result.provenance.kind='currency_conversion';result.provenance.parents=sources([value]);
  if(value.exactness==='approximate') {
    result.exactness='approximate';const r=scaledRange(value,fraction(rate));
    if(r) result.interval=enclosure(r);else {delete result.interval;result.limitation='The source amount has no certified enclosure.';}
  }
  return result;
}
export function isTransferValue(value:unknown):value is TransferValue {
  try {
    if(!rec(value)||value.version!==1 || !['scalar','quantity','money','financial','statistic','opaque'].includes(String(value.kind)) ||
      !text(value.canonical,9900)||!text(value.display,9900)||!text(value.unit,64)||!unitPattern.test(value.unit)||
      !text(value.dimension,128)||!['exact','approximate'].includes(String(value.exactness))||
      !rec(value.context)||Object.keys(value.context).length>72||Object.entries(value.context).some(([k,s])=>!text(k,64)||
        ['constructor','__proto__','prototype'].includes(k)||typeof s!=='string'||s.length>4096)||
      !Array.isArray(value.required)||value.required.length>64||value.required.some(k=>!text(k,64))||
      !rec(value.provenance)||!['literal','engine','derived','unit_conversion','currency_conversion','displayed_scalar'].includes(String(value.provenance.kind))||
      !text(value.provenance.source,256)||!Array.isArray(value.provenance.parents)||value.provenance.parents.length>256||
      value.provenance.parents.some(s=>!text(s,256))) return false;
    if (Object.keys(value).some(k=>!['version','kind','canonical','display','unit','dimension','exactness','interval','precision','tolerance','errorEstimate','limitation','context','required','provenance'].includes(k))) return false;
    const p=value.provenance;
    if(Object.keys(p).some(k=>!['kind','source','parents','module','operation','algorithm','engine','path','notation'].includes(k))) return false;
    for(const key of ['module','operation','algorithm','engine','notation']) if(p[key]!==undefined && !text(p[key],256)) return false;
    if(p.path!==undefined && (typeof p.path!=='string'||p.path.length>1024)) return false;
    if(value.precision!==undefined && (!Number.isSafeInteger(value.precision)||(value.precision as number)<1)) return false;
    for(const key of ['tolerance','errorEstimate','limitation']) if(value[key]!==undefined&&!text(value[key],512)) return false;
    fraction(value.canonical);
    if(value.interval!==undefined) {
      if(value.exactness!=='approximate'||!rec(value.interval)||Object.keys(value.interval).length!==2||
        typeof value.interval.lower!=='string'||typeof value.interval.upper!=='string'||
        order(fraction(value.interval.lower),fraction(value.interval.upper))>0) return false;
    }
    return true;
  } catch { return false; }
}
