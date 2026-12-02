import { hasUniqueKeys } from './calculation-proof';
import type { CalculationProof } from './calculation-proof';
import { capabilities } from './capability-catalog';
import type { CapabilitySession } from './capability-session';
import type { ToolRequest } from './tool-runtime';
import { executeFormula } from './formula-library';
import { arithmeticPlan, arithmeticValue, compareValues, convertedCurrency, currencyConversionPlan, literalValue } from './transfer-value';
import type { TransferValue } from './transfer-value';
import { expose, fromProof, isObject as obj, jsonBytes as size, leaf, literal, mapTree, numericToken, protect, quantity } from './automation-values';
import type { FlowAnnotation, Json, ObjectValue } from './automation-values';
import { isLocale } from './i18n';
import { localizedDecimal, normalizeSignedDigits } from './locale-format';

type Statement = { id: string; op: string; [key: string]: Json };
export interface AutomationFlow {
  format: 'dars-flow'; version: 1 | 2; id: string;
  inputs: ObjectValue; steps: Statement[]; outputs: string[];
}
const maxDocument = 128 * 1024;
const identifier = /^[a-z][a-z0-9_]{0,31}$/;
const blocked = new Set(['constructor','prototype','__proto__']);
const isName = (k: unknown): k is string => typeof k === 'string' && identifier.test(k) && !blocked.has(k);
function invalid(reason = 'invalid_input'): never { throw new Error(reason); }
function keys(v: ObjectValue, allowed: readonly string[]) {
  if (Object.keys(v).some(k => !allowed.includes(k) || blocked.has(k))) invalid();
}
const fields: Record<string,string[]> = {
  let:['value'], call:['module','operation','input','options'], arithmetic:['left','operator','right','unit'],
  formula:['formula','version','arguments'], dataset:['config'], each:['items','body','result'],
  choose:['left','compare','right','tolerance','then','else','indeterminate','result'],
  convert_currency:['value','to','rate','reference_date','rate_source'],
  extract_scalar:['value','purpose'],
  collect:['items','field'], export:['value'], chart:['values'], comparison:['reference','alternative','metric'],
};
function structuredResult(text: string): Json {
  // Preserve non-integer number tokens exactly as printed by Rust. Counts that fit the JS integer range remain counts.
  return JSON.parse(text.replace(/"(?:[^"\\]|\\[\s\S])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g, token =>
    token.startsWith('"') || /^-?\d+$/.test(token) && Number.isSafeInteger(Number(token)) ? token : JSON.stringify(token))) as Json;
}
function inputValue(value: Json): Json {
  if (!obj(value) || value.type!=='decimal') return value;
  keys(value,['type','text','locale']);
  if(typeof value.text!=='string' || value.text.length>256 || typeof value.locale!=='string' || !isLocale(value.locale)) invalid('invalid_input');
  const sep=localizedDecimal(value.locale);
  const digits=normalizeSignedDigits(value.text.trim());
  if(sep!=='.' && digits.includes('.')) invalid('invalid_input');
  const normalized=digits.replace(sep,'.');
  if(!/^[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d{1,3})?$/.test(normalized)) invalid('invalid_input');
  return normalized.startsWith('+')?normalized.slice(1):normalized;
}
function referenceParts(ref: string) {
  const path = ref.split('.');
  if (path.length > 12 || path.some(s => (!isName(s) && !/^\d{1,3}$/.test(s)))) invalid('invalid_reference');
  return path;
}
function visit(value: Json, fn: (s: string) => void, depth = 0) {
  if (depth > 20) invalid('limit');
  if (Array.isArray(value)) { for (const item of value) visit(item,fn,depth+1); }
  else if (obj(value)) {
    if (Object.hasOwn(value,'ref')) {
      keys(value,['ref']);
      if (typeof value.ref !== 'string') invalid();
      fn(referenceParts(value.ref)[0]!);
    } else for (const [k,item] of Object.entries(value)) { if (blocked.has(k)) invalid(); visit(item,fn,depth+1); }
  }
}
export function parseFlow(text: string): AutomationFlow {
  if (text.length > maxDocument || new TextEncoder().encode(text).length > maxDocument) invalid('limit');
  // Exact decimal quantities are strings. JSON integers are limited to safe structural counts.
  for (const match of text.matchAll(/"(?:[^"\\]|\\[\s\S])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g)) {
    if (!match[0].startsWith('"') && (!/^-?\d{1,16}$/.test(match[0]) || !Number.isSafeInteger(Number(match[0])))) invalid('domain');
  }
  const doc: unknown = JSON.parse(text);
  if (!hasUniqueKeys(text,24) || !obj(doc)) invalid();
  keys(doc,['format','version','id','inputs','steps','outputs']);
  if (doc.format !== 'dars-flow' || (doc.version !== 1 && doc.version !== 2) || !isName(doc.id) || !obj(doc.inputs) ||
    !Array.isArray(doc.steps) || !doc.steps.length || !Array.isArray(doc.outputs) || !doc.outputs.length || doc.outputs.length > 16) invalid();
  const available = new Set(Object.keys(doc.inputs));
  if (available.size>32 || [...available].some(k=>!isName(k))) invalid();
  visit(doc.inputs,()=>invalid());
  Object.values(doc.inputs).forEach(inputValue);
  let total = 0;
  const scan = (steps: Json, env: Set<string>, depth: number) => {
    if (!Array.isArray(steps) || depth>4) invalid('limit');
    for (const s of steps) {
      if (++total>96 || !obj(s) || !isName(s.id) || env.has(s.id) || !isName(s.op) || !Object.hasOwn(fields,s.op)) invalid();
      keys(s,['id','op',...fields[s.op]!]);
      for (const field of fields[s.op]!) {
        if ((field==='tolerance' || field==='indeterminate') && s[field]===undefined) continue;
        if (field==='options') { if (s.options!==undefined && !obj(s.options)) invalid(); }
        else if (field==='unit') { if (s.unit!==undefined && typeof s.unit!=='string') invalid('unit'); }
        else if (!Object.hasOwn(s,field)) invalid();
        if (!['body','then','else','indeterminate','result'].includes(field) && s[field]!==undefined)
          visit(s[field]!,k=>{if(!env.has(k)) invalid('invalid_reference');});
      }
      if (s.op==='call' && !capabilities.some(c=>c.input!=='file' && c.module===s.module && c.operation===s.operation)) invalid('unsupported');
      if (s.op==='arithmetic' && !['+','-','*','/','^'].includes(String(s.operator))) invalid();
      if (s.op==='choose' && !['eq','lt','gt'].includes(String(s.compare))) invalid();
      if (doc.version===1 && (s.op==='convert_currency' || s.op==='extract_scalar' || s.tolerance!==undefined || s.indeterminate!==undefined)) invalid('unsupported');
      if (s.op==='extract_scalar' && (typeof s.purpose!=='string' || !s.purpose.trim() || s.purpose.length>160)) invalid();
      if (s.tolerance!==undefined && s.compare!=='eq') invalid('domain');
      for (const branch of ['body','then','else','indeterminate']) if (s[branch]!==undefined) {
        const child = new Set(env);
        if (branch==='body') child.add('item');
        scan(s[branch]!,child,depth+1);
        if (!isName(s.result) || !child.has(s.result)) invalid('invalid_reference');
      }
      env.add(s.id);
    }
  };
  scan(doc.steps,available,0);
  if (doc.outputs.some(k=>!isName(k) || !available.has(k))) invalid('invalid_reference');
  return doc as unknown as AutomationFlow;
}
function resolve(v: Json, env: Map<string,Json>, source:string, reserve:(bytes:number)=>void): Json {
  if (Array.isArray(v)) {
    reserve(16+8*v.length);
    return v.map((item,i)=>resolve(item,env,source+'.'+i,reserve));
  }
  if (!obj(v)) {
    const value=literal(v,source);if(leaf(value))reserve(size(value));return value;
  }
  if (v.type==='decimal'){
    const value=literal(inputValue(v),source,{kind:'localized-literal',source,locale:v.locale!,text:v.text!});reserve(size(value));return value;
  }
  if (typeof v.ref === 'string') {
    const [first,...rest]=referenceParts(v.ref);
    let value=env.get(first!);
    for (const key of rest) {
      if (!value || typeof value!=='object' || leaf(value) || !Object.hasOwn(value,key)) invalid('invalid_reference');
      value=(value as ObjectValue)[key];
    }
    return value===undefined ? invalid('invalid_reference') : value;
  }
  reserve(16+16*Object.keys(v).length);
  const quantityShape=Object.keys(v).length===2 && Object.hasOwn(v,'unit') && Object.hasOwn(v,'value');
  const resolved=Object.fromEntries(Object.entries(v).map(([k,t])=>[
    k,quantityShape && k==='unit' && typeof t==='string' ? t : resolve(t,env,source+'.'+k,reserve)
  ]));
  if (quantityShape && typeof resolved.unit==='string') {
    const transfer=quantity(resolved,source);
    return {value:protect(transfer.canonical,{transfer}),unit:transfer.unit};
  }
  return resolved;
}
type Relation = 'eq'|'lt'|'gt';
type Operator = '+'|'-'|'*'|'/'|'^';
type Trace = {
  step:string; op:string; branch?:string; iteration?:number; proof?:CalculationProof; formula?:unknown;
  value?:TransferValue; operands?:TransferValue[]; outcome?:'true'|'false'|'indeterminate'; relation?:Relation;
  tolerance?:string; scalarPurpose?:string; dataInputs?:NonNullable<FlowAnnotation['origin']>[];
};
export const maxFlowFileBytes = 4 * 1024 * 1024;
type Historic = Pick<FlowReceipt,'trace'|'outputs'|'sourceHashes'> & {version:1|2|3; values?:FlowReceipt['values']};
// Keep the original number tokens for validation before JSON can round them.
function flowSource(text:string):string {
  let depth=0,start=-1,pending=false;
  for(const token of text.matchAll(/"(?:[^"\\]|\\[\s\S])*"|[{}\[\]]/gu)) {
    const part=token[0];
    if(part.startsWith('"')) { if(depth===1) pending=JSON.parse(part)==='flow'; continue; }
    if(part==='{' || part==='[') {
      if(depth===1 && pending && part==='{')start=token.index!;
      depth++;pending=false;
    } else if(--depth===1 && start>=0)return text.slice(start,token.index!+1);
  }
  return invalid();
}
export function openFlowFile(text: string): {flow:AutomationFlow; historic?:Historic} {
  if (text.length>maxFlowFileBytes || new TextEncoder().encode(text).length>maxFlowFileBytes || !hasUniqueKeys(text,48)) invalid('limit');
  const v: unknown=JSON.parse(text);
  if (!obj(v) || v.format!=='dars-flow-proof') return {flow:parseFlow(text)};
  keys(v,['format','version','flow','status','trace','outputs','sourceHashes','elapsedMs','includesApproximation','limits','used','error','values','omittedTraceEntries']);
  if((v.version!==1 && v.version!==2 && v.version!==3) || (v.version!==1 && !obj(v.values)) || !obj(v.flow) || !Array.isArray(v.trace) || v.trace.length>241 || !obj(v.outputs) || !Array.isArray(v.sourceHashes) ||
    v.sourceHashes.length>240 || v.sourceHashes.some(h=>typeof h!=='string' || !/^[0-9a-f]{64}$/.test(h))) invalid();
  return {flow:parseFlow(flowSource(text)), historic:{version:v.version,values:v.values as unknown as FlowReceipt['values'], trace:v.trace as unknown as Trace[], outputs:v.outputs, sourceHashes:v.sourceHashes as string[]}};
}
export function matchesHistoric(current: FlowReceipt, historic: Historic) {
  return historic.version===current.version && current.status==='verified' &&
    JSON.stringify([current.trace,current.outputs,current.sourceHashes,current.values])===
    JSON.stringify([historic.trace,historic.outputs,historic.sourceHashes,historic.values]);
}
export interface FlowReceipt {
  format: 'dars-flow-proof'; version: 3; flow: AutomationFlow;
  values:Record<string,FlowAnnotation>;
  status:'verified'|'failed'|'cancelled'; trace:Trace[]; outputs:ObjectValue; error?:string;
  sourceHashes:string[]; elapsedMs:number; omittedTraceEntries?:number;
  includesApproximation:boolean;
  limits:{iterations:number;operations:number;bytes:number;rows:number;deadlineMs:number}; used:{operations:number;chargedBytes:number;rows:number};
}
export async function runFlow(flow:AutomationFlow,session:CapabilitySession,file:Blob | undefined,signal:AbortSignal,
  onProgress:(steps:number,id:string)=>void = ()=>{},migration?:'apply-v2-semantics'):Promise<FlowReceipt> {
  if(size(flow)>maxDocument) invalid('limit');
  const doc=parseFlow(JSON.stringify(flow));
  if(doc.version===1 && migration!=='apply-v2-semantics')invalid('migration_required');
  const start=performance.now();
  const limits={iterations:64,operations:240,bytes:session.getBudget(),rows:200000,deadlineMs:60000};
  const receipt:FlowReceipt={format:'dars-flow-proof',version:3,values:{},flow:doc,status:'failed',trace:[],outputs:{},sourceHashes:[],elapsedMs:0,
    includesApproximation:false,limits,used:{operations:0,chargedBytes:0,rows:0}};
  const deadline=new AbortController();
  const cancel=()=>deadline.abort();
  signal.addEventListener('abort',cancel,{once:true});
  const timer=setTimeout(cancel,limits.deadlineMs);
  const sources=new WeakMap<object,CalculationProof>();
  function check() {
    if(signal.aborted) invalid('cancelled');
    if(deadline.signal.aborted || performance.now()-start>=limits.deadlineMs) invalid('timed_out');
  }
  function ensure(bytes:number) {
    if (!Number.isSafeInteger(bytes) || bytes<0 || bytes+receipt.used.chargedBytes>Math.min(limits.bytes,session.getBudget())) invalid('resource_budget');
  }
  function charge(bytes:number) {
    ensure(bytes);
    receipt.used.chargedBytes+=bytes;
  }
  async function execute(steps:Statement[],env:Map<string,Json>,prefix:string):Promise<void> {
    for(const step of steps) {
      check();
      if(++receipt.used.operations>limits.operations) invalid('limit');
      const trace:Trace={step:prefix+step.id,op:step.op};
      receipt.trace.push(trace); onProgress(receipt.used.operations,trace.step);
      const arg=(k:string)=>resolve(step[k]!,env,trace.step+'.'+k,charge);
      const dependencies:TransferValue[]=[];
      const run=async(module:ToolRequest['module'],operation:string,input:string,options:ToolRequest['options']={})=>{
        const proof=await session.run({schema:1,module,operation,input,options},deadline.signal);
        charge(4*size(proof)); trace.proof=proof;
        if(proof.exactness==='approximate')receipt.includesApproximation=true;
        return proof;
      };
      const record=(value:TransferValue,raw:Json=value.canonical):Json=>{
        trace.value=value;
        if(value.exactness==='approximate')receipt.includesApproximation=true;
        return protect(raw,{transfer:value});
      };
      const field=(key:string)=>{
        const raw=arg(key);
        if(typeof raw!=='string') invalid('invalid_input');
        return raw;
      };
      let result:Json;
      switch(step.op) {
        case 'call': {
          const module=step.module as ToolRequest['module'], operation=String(step.operation);
          const input=arg('input'), opts=step.options ? arg('options') : {};
          // The upper bound includes annotations and repeated aliases. Check before
          // constructing plain JSON or serializing the expanded request.
          const cap=capabilities.find(c=>c.module===module && c.operation===operation)!;
          const singleInput=leaf(input)?.raw??input;
          const wireBytes=typeof singleInput==='string'?new TextEncoder().encode(singleInput).length:size(input,true);
          if(wireBytes>cap.maximumInputBytes)invalid('resource_budget');
          charge(2*(size(input)+size(opts)));
          const options=expose(opts,(a)=>{
            if(a.transfer?.kind!=='scalar' || a.transfer.exactness!=='exact' || Object.keys(a.transfer.context).length) invalid('semantic_mismatch');
          }) as ToolRequest['options'];
          const measures=new Set<string>();
          const clean=expose(input,(annotation,path)=>{
            const v=annotation.transfer;
            if(!v){
              const origin=annotation.origin;
              const acceptsDate=module==='date-time' && operation==='calendar' && !path.length ||
                path.length===1 && cap.parameters.some(p=>p.kind==='date' && p.key===path[0]);
              if(origin?.kind!=='data-lab-cell' || origin.type!=='date' || origin.validity!=='valid' || !acceptsDate)invalid('semantic_mismatch');
              (trace.dataInputs??=[]).push(origin);
              return;
            }
            if(v.kind==='opaque')invalid('semantic_mismatch');
            // Aggregating a sample from a simulation is supported. A currency,
            // rate, temperature, or dimensioned value needs an explicit operation.
            const sample=module==='statistics' && operation==='descriptive' && path[0]==='values' && path.length===2;
            if(v.kind!=='scalar' && !(v.kind==='statistic' && sample)) invalid('semantic_mismatch');
            if(v.kind==='scalar' && (v.unit!=='1' || Object.keys(v.context).length)) invalid('semantic_mismatch');
            if(v.exactness==='approximate' && !sample && module!=='standard') invalid('semantic_mismatch');
            if(sample){
              const measure=v.context.measure || '';
              const family=/^quantiles\.p\d+$/.test(measure)?'quantiles':measure;
              const suffix='.'+measure;
              const origin=v.kind==='statistic' && v.provenance.source.endsWith(suffix)
                ? v.provenance.source.slice(0,-suffix.length) : undefined;
              measures.add(JSON.stringify([v.kind,v.unit,v.context.statistical_nature,family,origin]));
              if(measures.size>1)invalid('semantic_mismatch');
            }
            dependencies.push(v);
          });
          const serialized=typeof clean==='string'?clean:JSON.stringify(clean);
          charge(2*size(serialized));
          const proof=await run(module,operation,serialized,options);
          const raw=proof.result.startsWith('{') || proof.result.startsWith('[') ? structuredResult(proof.result) : proof.result;
          result=fromProof(raw,proof,trace.step,dependencies,charge);
          if(obj(result) && !leaf(result))sources.set(result,proof);
          const transfer=leaf(result)?.annotation.transfer;
          if(transfer)trace.value=transfer;
          if(dependencies.some(v=>v.exactness==='approximate'))receipt.includesApproximation=true;
          break;
        }
        case 'comparison': {
          const reference=arg('reference'),alternative=arg('alternative');
          const a=obj(reference)?sources.get(reference):undefined,b=obj(alternative)?sources.get(alternative):undefined;
          if (!a || !b || a.module!==b.module || typeof step.metric!=='string') invalid('domain');
          const recipe=(p:CalculationProof)=>({operation:p.operation,input:p.normalized,options:p.options});
          const request={reference:recipe(a),alternative:recipe(b),metric:step.metric};
          charge(4*size(request));
          const proof=await run(a.module,'scenario_compare',JSON.stringify(request));
          result=fromProof(structuredResult(proof.result),proof,trace.step,[],charge);
          break;
        }
        case 'arithmetic': {
          const left=quantity(arg('left'),trace.step+'.left'), right=quantity(arg('right'),trace.step+'.right');
          const operator=step.operator as Operator, unit=step.unit as string|undefined;
          const plan=arithmeticPlan(left,operator,right,unit);
          const proof=await run('standard','evaluate',plan.expression);
          trace.operands=[left,right];
          const value=record(arithmeticValue(left,operator,right,proof,trace.step,unit));
          result=unit===undefined?value:{value,unit:plan.unit};
          break;
        }
        case 'convert_currency': {
          const value=quantity(arg('value'),trace.step+'.value');
          const rateValue=quantity(arg('rate'),trace.step+'.rate');
          if(rateValue.kind!=='scalar' || rateValue.exactness!=='exact' || Object.keys(rateValue.context).length) invalid('semantic_mismatch');
          const to=field('to'),date=field('reference_date'),rateSource=field('rate_source');
          const rate=rateValue.canonical, plan=currencyConversionPlan(value,to,rate,date,rateSource);
          const proof=await run('standard','evaluate',plan.expression);
          trace.operands=[value,rateValue];
          result=record(convertedCurrency(value,to,rate,date,rateSource,proof,trace.step));break;
        }
        case 'extract_scalar': {
          const source=quantity(arg('value'),trace.step+'.value');
          if(!numericToken(source.display)) invalid('domain');
          trace.operands=[source];trace.scalarPurpose=String(step.purpose);
          const scalar=literalValue(source.display,'1',trace.step);
          scalar.provenance.kind='displayed_scalar';scalar.provenance.parents=[source.provenance.source];
          result=record(scalar);break;
        }
        case 'formula': {
          const inputs=arg('arguments');
          if (!obj(inputs) || leaf(inputs)) invalid();
          const args:Record<string,{value:string;unit:string}>={}, transfers:Record<string,TransferValue>={};
          for(const [name,input] of Object.entries(inputs)){
            const value=quantity(input,trace.step+'.'+name);
            args[name]={value:value.canonical,unit:value.unit};
            transfers[name]=value;
          }
          const value=await executeFormula(String(step.formula),String(step.version),args,async(expression,s)=>{
            check();
            if(++receipt.used.operations>limits.operations) invalid('limit');
            const p=await session.run({schema:1,module:'standard',operation:'evaluate',input:expression,options:{}},s);
            charge(4*size(p));return p;
          },deadline.signal,transfers);
          trace.proof=value.proof;trace.formula=value.receipt;charge(4*size(value));
          result={value:record(value.transfer),unit:value.unit};break;
        }
        case 'dataset': {
          if(!file) invalid('file_required');
          const config=arg('config');
          if(!obj(config)) invalid();
          const bytesLeft=Math.min(limits.bytes,session.getBudget())-receipt.used.chargedBytes;
          if(bytesLeft<65536) invalid('resource_budget');
          charge(2*size(config));
          const settings=expose(config,a=>{if(a.transfer?.provenance.kind!=='literal' || a.transfer.kind!=='scalar')invalid('semantic_mismatch');}) as ObjectValue;
          const available=Math.min(limits.bytes,session.getBudget())-receipt.used.chargedBytes;
          if(available<65536) invalid('resource_budget');
          const out=await session.dataset(file,settings,available,deadline.signal);
          if (!Number.isSafeInteger(out.profile.source_rows) || out.profile.source_rows<0) invalid('invalid_response');
          receipt.used.rows+=out.profile.source_rows;
          if(receipt.used.rows>limits.rows) invalid('row_limit');
          trace.proof=out.proof; receipt.sourceHashes.push(out.profile.sha256);
          charge(out.estimatedPeak);
          const hash=out.profile.sha256;
          const tagCell=(cell:typeof out.page.rows[number][number],row:number,column:string)=>{
            const source=trace.step+'.rows.'+row+'.'+column;
            const origin={kind:'data-lab-cell',source,hash,row,column,type:cell.requested_type,notation:cell.notation,
              validity:cell.validity,source_type:cell.source_type,workbook:cell.workbook as unknown as Json ?? null,derivation:cell.derivation as unknown as Json ?? null};
            const value=cell.validity==='valid' && ['integer','decimal'].includes(cell.requested_type) && numericToken(cell.canonical)
              ? literal(cell.canonical,source,origin) : protect(cell.canonical,{origin});
            charge(size(value));return value;
          };
          const rows=out.page.total===out.page.rows.length ? out.page.rows.map((row,r)=>Object.fromEntries(row.map((cell,i)=>{
            const col=out.page.columns[i]!.name;return [col,tagCell(cell,r,col)];
          }))) : null;
          const profile=mapTree(out.profile as unknown as Json,(raw,path)=>{
            const field=path.join('.');
            const origin={kind:'data-lab-profile',source:trace.step+'.profile.'+field,hash};
            const measured=/^profile\.\d+\.statistics\.(sum|mean|min|max|n)$/.test(field) || /^analysis\.histogram\.\d+$/.test(field);
            const value=measured && numericToken(raw)?literal(raw,origin.source,origin):protect(raw,{origin});
            charge(size(value));return value;
          });
          // The complete original page is retained as metadata. Its displayed
          // values and spreadsheet serials cannot become alternate numeric inputs.
          const page=protect(out.page as unknown as Json,{origin:{kind:'data-lab-page',source:trace.step,hash}});
          result={rows,total:literal(out.profile.rows,trace.step+'.total'),profile,cellPage:page,sourceHash:out.profile.sha256};
          break;
        }
        case 'choose': {
          const left=quantity(arg('left'),trace.step+'.left'), right=quantity(arg('right'),trace.step+'.right');
          const relation=step.compare as Relation;
          let tolerance:string|undefined;
          if(step.tolerance!==undefined){
            const allowed=quantity(arg('tolerance'),trace.step+'.tolerance');
            if(allowed.exactness!=='exact' || !(allowed.unit==='1'||allowed.unit===left.unit))invalid('unit');
            tolerance=allowed.canonical;
          }
          const outcome=compareValues(left,relation,right,tolerance);
          trace.operands=[left,right];trace.outcome=outcome;trace.relation=relation;trace.tolerance=tolerance;
          if(left.exactness==='exact' && right.exactness==='exact' && tolerance===undefined) {
            const witness=await run('standard','evaluate','('+left.canonical+')-('+right.canonical+')');
            if(witness.exactness!=='exact')invalid('invalid_response');
            const expected=relation==='eq'?witness.result==='0':relation==='lt'?witness.result.startsWith('-'):
              witness.result!=='0'&&!witness.result.startsWith('-');
            if(outcome!==(expected?'true':'false'))invalid('invalid_response');
          }
          const branch=outcome==='true'?'then':outcome==='false'?'else':'indeterminate';trace.branch=branch;
          if(branch==='indeterminate' && !step.indeterminate)invalid('indeterminate');
          const child=new Map(env);await execute(step[branch] as Statement[],child,trace.step+'.'+branch+'.');
          result=child.get(String(step.result))!;break;
        }
        case 'each': {
          const items=arg('items'); if(!Array.isArray(items)||items.length>limits.iterations) invalid('limit');
          const values:Json[]=[]; trace.iteration=items.length;
          for(let i=0;i<items.length;i++) { const child=new Map(env); child.set('item',items[i]!);
            await execute(step.body as Statement[],child,trace.step+'.'+i+'.');values.push(child.get(String(step.result))!); }
          result=values;break;
        }
        case 'collect': {
          const items=arg('items'), field=step.field;
          if(!Array.isArray(items)||!isName(field)||items.length>limits.iterations) invalid();
          result=items.map(v=>obj(v)&&!leaf(v)&&Object.hasOwn(v,field)?v[field]!:invalid('invalid_reference'));break;
        }
        case 'chart': { const values=arg('values');if(!Array.isArray(values)||values.length>256) invalid('limit');const first=values.length?quantity(values[0]!,trace.step):undefined;
          for(const v of values){const next=quantity(v,trace.step);if(first)compareValues(first,'eq',next);}
          result={series:values};break; }
        case 'export': case 'let': result=arg('value');break;
        default: invalid('unsupported');
      }
      check();charge(size(trace));charge(4*size(result));env.set(step.id,result);
      if(size(receipt.trace)+size(doc)>maxFlowFileBytes-1024)invalid('resource_budget');
    }
  }
  try {
    charge(4*size(doc)); const env=new Map<string,Json>();
    for(const [name,value] of Object.entries(doc.inputs)){
      const resolved=resolve(value,env,'inputs.'+name,charge);charge(size(resolved));env.set(name,resolved);
    }
    await execute(doc.steps,env,'');
    const selected=Object.fromEntries(doc.outputs.map(k=>[k,env.get(k)!]));
    const expanded=size(selected);
    if(expanded>maxFlowFileBytes)invalid('resource_budget');
    charge(2*expanded);
    receipt.outputs=expose(selected,(annotation,path)=>{
      const pointer='/'+path.map(s=>s.replaceAll('~','~0').replaceAll('/','~1')).join('/');
      charge(2*size(pointer));
      receipt.values[pointer]=annotation;
    }) as ObjectValue;
    if(size(receipt)>maxFlowFileBytes-1024) invalid('resource_budget');
    receipt.status='verified';
  } catch(e) {receipt.outputs={};receipt.values={};receipt.error=signal.aborted?'cancelled':deadline.signal.aborted?'timed_out':e instanceof Error?e.message:'failed';
    receipt.status=receipt.error==='cancelled'?'cancelled':'failed';
    // A rejected operation can already have attached a proof. Keep an exportable
    // prefix of the failed trace and disclose its exact number of omitted entries.
    let remaining=maxFlowFileBytes-1024-size({...receipt,trace:[]});
    for(let i=0;i<receipt.trace.length;i++){
      remaining-=size(receipt.trace[i])+1;
      if(remaining<0){
        receipt.omittedTraceEntries=receipt.trace.length-i;receipt.trace.length=i;break;
      }
    }
  } finally {clearTimeout(timer);signal.removeEventListener('abort',cancel);receipt.elapsedMs=performance.now()-start;}
  return receipt;
}
