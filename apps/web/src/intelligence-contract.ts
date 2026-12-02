import type { ToolRequest } from './tool-runtime.ts';
import type { CalculationProof } from './calculation-proof.ts';
import { hasUniqueKeys } from './calculation-proof.ts';
import { proofLeafText, proofValue } from './transfer-value.ts';
import type { TransferValue } from './transfer-value.ts';

export const providers = ['ollama','lm_studio','compatible','openai','anthropic','gemini'] as const;
export type Provider = typeof providers[number];
export type Mode = 'disabled'|'local'|'external';
export type Purpose = 'propose'|'explain';
export type Source = { provider: Provider; model: string } | null;
const lengthUnits = ['mm','cm','m','km','in','ft'] as const;
type LengthUnit = typeof lengthUnits[number];
type Registered = { schema:2; kind:'calculate' } & (
  | { module:'converter'; operation:'convert'; parameters:{value:string;from:LengthUnit;to:LengthUnit} }
  | { module:'statistics'; operation:'descriptive'; parameters:{values:string[];population:boolean} }
  | { module:'physics-engineering'; operation:'ohm'; parameters:{voltage:string;voltageUnit:'V'|'mV';resistance:string;resistanceUnit:'ohm'|'kohm'} }
);
export type Calculation =
  | { schema: 1; kind:'calculate'; tool:'compound_interest'; principal:string; rate:string; periods:number; period:'month'|'year'; currency:string }
  | { schema: 1; kind:'calculate'; tool:'expression'; expression:string }
  | Registered;
export type Proposal = Calculation | {schema:1;kind:'question'|'declined'|'explanation'; text:string}
  | {schema:1;kind:'draft'; studio:'notebook'|'formula'|'automation'; document:Record<string,unknown>};
export type Query = {provider:Provider;model:string;port:number;host:"127.0.0.1"|"::1";authenticate:boolean;content:string;purpose:Purpose|"inventory";maxTokens:number;contextTokens:number;timeoutSeconds:number};
export type Preview = {ticket:number;provider:Provider;model:string;destination:string;preflight?:string|null;body:string;bytes:number;maxTokens:number;contextTokens:number;timeoutSeconds:number;purpose:Purpose|"inventory"};
export const investment: Calculation={schema:1,kind:'calculate',tool:'compound_interest',principal:'10000',rate:'0.01',periods:12,period:'month',currency:'BRL'};
const safeText = (text:unknown,max:number):text is string=>typeof text==='string' && text.length>0 && text.length<=max && !/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F\u202A-\u202E\u2066-\u2069]/u.test(text);
const object = (v:unknown):v is Record<string,unknown>=>v!==null && typeof v==='object' && !Array.isArray(v);
const keys = (v:Record<string,unknown>,allowed:string[])=>Object.keys(v).length===allowed.length && allowed.every(k=>Object.hasOwn(v,k));
const fail=():never=>{throw new Error('invalid_response');};
const decimal = (v:unknown):v is string=>typeof v==='string' && /^-?(?:0|[1-9]\d{0,39})(?:\.\d{1,32})?$/.test(v);
const lengthUnit = (v:unknown):v is LengthUnit=>lengthUnits.some(unit=>unit===v);

function registered(v:Record<string,unknown>):Registered {
  if (v.kind!=='calculate'||!keys(v,['schema','kind','module','operation','parameters'])||!object(v.parameters)) return fail();
  const p=v.parameters;
  if (v.module==='converter' && v.operation==='convert' && keys(p,['value','from','to'])
    && decimal(p.value) && lengthUnit(p.from) && lengthUnit(p.to)) {
    return {schema:2,kind:'calculate',module:v.module,operation:v.operation,parameters:{value:p.value,from:p.from,to:p.to}};
  }
  if (v.module==='statistics' && v.operation==='descriptive' && keys(p,['values','population'])
    && typeof p.population==='boolean' && Array.isArray(p.values) && p.values.length>=1 && p.values.length<=32 && p.values.every(decimal)) {
    return {schema:2,kind:'calculate',module:v.module,operation:v.operation,parameters:{values:p.values,population:p.population}};
  }
  if (v.module==='physics-engineering' && v.operation==='ohm' && keys(p,['voltage','voltageUnit','resistance','resistanceUnit'])
    && decimal(p.voltage) && decimal(p.resistance) && !p.resistance.startsWith('-') && /[1-9]/.test(p.resistance)
    && (p.voltageUnit==='V'||p.voltageUnit==='mV') && (p.resistanceUnit==='ohm'||p.resistanceUnit==='kohm')) {
    return {schema:2,kind:'calculate',module:v.module,operation:v.operation,
      parameters:{voltage:p.voltage,voltageUnit:p.voltageUnit,resistance:p.resistance,resistanceUnit:p.resistanceUnit}};
  }
  return fail();
}
function readStructured(text:string):unknown {
  try {
    if(!hasUniqueKeys(text,24))return fail();
    // Structural counts must be lexical integers. Financial decimals travel as strings.
    for(const [token] of text.matchAll(/"(?:[^"\\]|\\[\s\S])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/gu)){
      if(!token.startsWith('"') && (!/^-?\d{1,16}$/.test(token) || !Number.isSafeInteger(Number(token))))return fail();
    }
    return JSON.parse(text);
  } catch { return fail(); }
}
function inert(v:unknown,depth=0):boolean {
  if(depth>8)return false;
  if(v===null||typeof v==='boolean')return true;
  if(typeof v==='number')return Number.isSafeInteger(v);
  if(typeof v==='string')return v===''||safeText(v,2048);
  if(Array.isArray(v))return v.length<=64&&v.every(item=>inert(item,depth+1));
  if(!object(v)||Object.keys(v).length>48)return false;
  return Object.entries(v).every(([k,value])=>/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(k)
    && !['constructor','prototype','__proto__'].includes(k) && inert(value,depth+1));
}

/** Closed schema. No member lets a model choose a URL, privilege, result or executable. */
export function parseProposal(text:string):Proposal {
  if(!safeText(text,8192)||new TextEncoder().encode(text).length>8192) return fail();
  const v=readStructured(text);
  if(!object(v))return fail();
  if(v.schema===2)return registered(v);
  if(v.schema!==1)return fail();
  if(v.kind==='calculate'&&v.tool==='expression'&&keys(v,['schema','kind','tool','expression'])
    && safeText(v.expression,512)&&/^[0-9A-Za-z+*/^().,!%\s-]+$/.test(v.expression))
    return {schema:1,kind:v.kind,tool:v.tool,expression:v.expression};
  if(v.kind==='calculate'&&v.tool==='compound_interest'&&keys(v,['schema','kind','tool','principal','rate','periods','period','currency'])
    && decimal(v.principal)&&!v.principal.startsWith('-')&&decimal(v.rate)&&typeof v.periods==='number'
    &&Number.isInteger(v.periods)&&v.periods>0&&v.periods<=1200&&(v.period==='month'||v.period==='year')
    &&typeof v.currency==='string'&&['BRL','USD','EUR','GBP','JPY','CNY','INR','CHF','CAD','AUD'].includes(v.currency))
    return {schema:1,kind:v.kind,tool:v.tool,principal:v.principal,rate:v.rate,periods:v.periods,period:v.period,currency:v.currency};
  if((v.kind==='question'||v.kind==='declined'||v.kind==='explanation')&&keys(v,['schema','kind','text'])&&safeText(v.text,2048))
    return {schema:1,kind:v.kind,text:v.text};
  if(v.kind==='draft'&&keys(v,['schema','kind','studio','document'])&&(v.studio==='notebook'||v.studio==='formula'||v.studio==='automation')&&object(v.document)&&inert(v.document))
    return {schema:1,kind:v.kind,studio:v.studio,document:v.document};
  return fail();
}

export function toRequest(value:Calculation):ToolRequest {
  if(value.schema===2){
    switch(value.module){
      case 'converter': return {schema:1,module:value.module,operation:'convert',input:value.parameters.value,
        options:{from:value.parameters.from,to:value.parameters.to}};
      case 'statistics': return {schema:1,module:value.module,operation:'descriptive',input:JSON.stringify({values:value.parameters.values}),
        options:{population:value.parameters.population}};
      case 'physics-engineering': {
        const {voltage,resistance,voltageUnit,resistanceUnit}=value.parameters;
        return {schema:1,module:value.module,operation:'ohm',input:JSON.stringify({voltage,resistance,units:{voltage:voltageUnit,resistance:resistanceUnit}}),options:{}};
      }
    }
  }
  if(value.tool==='expression')return {schema:1,module:'scientific',operation:'evaluate',input:value.expression,options:{}};
  return {schema:1,module:'financial',operation:'compound_interest',
    input:JSON.stringify({principal:value.principal,rate:value.rate,periods:value.periods}),options:{currency:value.currency}};
}

export type ResultRecord={schema:2;contract:"dars-intelligence/2";interpretation:Calculation;source:Source;request:ToolRequest;proof:CalculationProof;
  projection:'numeric'|'symbolic_proof'|'numeric_transport_limit';values:TransferValue[];explanation?:{verified:false;text:string;source:NonNullable<Source>}};
export function resultRecord(proposal:Calculation, source:Source, proof:CalculationProof):ResultRecord {
  const request=toRequest(proposal);
  if(proof.module!==request.module||proof.operation!==request.operation||proof.expression!==request.input||
    Object.entries(request.options).some(([key,value])=>proof.options[key]!==value))throw new Error('invalid_response');
  const valueAt = (path:string[])=>proofValue(proof,path,proofLeafText(proof,path),'intelligence-result');
  function outputValues():TransferValue[] {
    if (proposal.schema===1 && proposal.tool==='compound_interest') return ['amount_exact','interest_exact'].map(field=>{
      const v=valueAt([field]);
      return {...v,context:{...v.context,periodicity:proposal.period,periodicity_source:'reviewed_interpretation',
        rate_nature:'effective',horizon:String(proposal.periods)}};
    });
    if (proof.module==='physics-engineering') return ['current','power'].map(field=>valueAt(['values',field,'value']));
    if (proof.module==='statistics') return ['mean','median','minimum','maximum'].map(field=>valueAt(['exact',field]));
    return [valueAt([])];
  }
  let values:TransferValue[]=[];
  let projection:ResultRecord['projection']=proof.exactness==='symbolic'?'symbolic_proof':'numeric';
  if(projection==='numeric'){
    try{values=outputValues();}
    catch(error){
      if(!(error instanceof Error) || error.message!=='limit')throw error;
      projection='numeric_transport_limit';
    }
  }
  return {schema:2,contract:'dars-intelligence/2',interpretation:proposal,source,request,proof,projection,values};
}

export function serializeRecord(record:ResultRecord):string {
  const pretty=JSON.stringify(record,null,2);
  const bytes=new TextEncoder();
  if(bytes.encode(pretty).length<=131072)return pretty;
  const compact=JSON.stringify(record);
  if(bytes.encode(compact).length>131072)throw new Error('limit');
  return compact;
}

/** Only current, locally verified fields enter the separate, reviewable explanation request. */
export function explanationInput(question:string,record:ResultRecord):string {
  const {module,operation,algorithm_version,units,result,exactness,precision,error_bound,tolerance,rounding}=record.proof;
  return JSON.stringify({question,interpretation:record.interpretation,
    proof:{module,operation,algorithm_version,units,result,exactness,precision,error_bound,tolerance,rounding}});
}

/** Read only the interpretation for explicit fresh execution. Disregard attached historic results. */
export function readRecipe(text:string):Proposal {
  if(new TextEncoder().encode(text).length>131072)throw new Error('limit');
  const v=readStructured(text);
  return object(v)&&((v.contract==='dars-intelligence/1'&&v.schema===1)||(v.contract==='dars-intelligence/2'&&v.schema===2))
    ? parseProposal(JSON.stringify(v.interpretation)) : parseProposal(text);
}

const internal = ()=> (window as Window & {__TAURI_INTERNALS__?:{invoke(command:string,args:unknown):Promise<unknown>}}).__TAURI_INTERNALS__;
export function nativeGateway():boolean {
  return (location.origin==='http://tauri.localhost'||location.origin==='https://tauri.localhost'
    || (location.protocol==='tauri:'&&location.hostname==='localhost'&&!location.port)) && typeof internal()?.invoke==='function';
}
export function command<T>(request:Record<string,unknown>):Promise<T> {
  if(!nativeGateway())return Promise.reject(new Error('native_required'));
  return internal()!.invoke('dars_intelligence',{request}) as Promise<T>;
}
let lastGeneration=0;
export function nextGeneration(){return lastGeneration=Math.max(Date.now()*1000,lastGeneration+1);}
