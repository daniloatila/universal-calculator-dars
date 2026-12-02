import type { CalculationProof } from './calculation-proof';
import { dependentValue, literalValue, proofValue, sameUnit } from './transfer-value';
import type { TransferValue } from './transfer-value';

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type ObjectValue = { [key: string]: Json };
export const isObject = (v: unknown): v is ObjectValue => !!v && typeof v === 'object' && !Array.isArray(v);
export const numericToken = (v: unknown): v is string | number => typeof v === 'number' ? Number.isSafeInteger(v) :
  typeof v === 'string' && /^-?(?:\d{1,1300}(?:\.\d{1,256})?|\d{1,1300}\/[1-9]\d{0,1299})(?:[eE][+-]?\d{1,3})?$/.test(v);

export interface FlowAnnotation {
  transfer?: TransferValue;
  origin?: {kind:string; source:string; [key:string]:Json};
}
interface Leaf { raw:Json; annotation:FlowAnnotation }
const leaves=new WeakMap<object,Leaf>();
export const leaf=(v: Json) => v!==null && typeof v==='object' ? leaves.get(v) : undefined;

// Only the evaluator can introduce a protected leaf. A similarly shaped imported
// object remains ordinary data. Count the annotation in the same memory budget.
export function protect(raw:Json, annotation:FlowAnnotation):Json {
  const boxed={raw,annotation};
  leaves.set(boxed,boxed);
  return boxed as unknown as Json;
}

export function literal(raw:Json, source:string, origin?: FlowAnnotation['origin']):Json {
  return numericToken(raw) ? protect(raw,{transfer:literalValue(String(raw),'1',source),origin}) : raw;
}

export function quantity(value:Json, source:string):TransferValue {
  const bound=leaf(value);
  if(bound){
    if(!bound.annotation.transfer) throw new Error('semantic_mismatch');
    return bound.annotation.transfer;
  }
  if(isObject(value)){
    if(Object.keys(value).length!==2 || typeof value.unit!=='string' || !Object.hasOwn(value,'value')) throw new Error('unit');
    const inner=leaf(value.value!);
    if(inner){
      const transfer=inner.annotation.transfer;
      if(transfer?.kind==='scalar' && transfer.provenance.kind==='literal' && transfer.exactness==='exact' && !Object.keys(transfer.context).length)
        return literalValue(transfer.display,value.unit,transfer.provenance.source);
      if(!transfer || !sameUnit(transfer.unit,value.unit)) throw new Error('semantic_mismatch');
      return transfer;
    }
    if(numericToken(value.value)) return literalValue(String(value.value),value.unit,source);
    throw new Error('domain');
  }
  if(numericToken(value)) return literalValue(String(value),'1',source);
  throw new Error('domain');
}

export function mapTree(value:Json, apply:(value:Json,path:string[])=>Json, path:string[]=[]):Json {
  if(Array.isArray(value))return value.map((item,i)=>mapTree(item,apply,[...path,String(i)]));
  if(isObject(value) && !leaf(value))return Object.fromEntries(Object.entries(value).map(([key,item])=>[key,mapTree(item,apply,[...path,key])]));
  return apply(value,path);
}

export function fromProof(raw:Json,proof:CalculationProof,source:string,dependencies:TransferValue[],charge:(bytes:number)=>void):Json {
  return mapTree(raw,(value,path)=>{
    const pointer=source+(path.length?'.'+path.join('.'):'');
    let annotation:FlowAnnotation;
    if(numericToken(value)){
      const own=proofValue(proof,path,value,pointer);
      annotation={transfer:dependencies.length?dependentValue(own,dependencies,pointer):own};
    }else annotation={origin:{kind:'engine-field',source:pointer}};
    charge(jsonBytes(annotation));
    return protect(value,annotation);
  });
}

export function expose(raw:Json, note?:(annotation:FlowAnnotation,path:string[])=>void):Json {
  return mapTree(raw,(v,path)=>{
    const entry=leaf(v);
    if(!entry)return v;
    note?.(entry.annotation,path);
    return entry.raw;
  });
}

// Memoization is needed for DAGs with repeated references. No intermediate
// serialization of a potentially expansive container is allowed at this point.
export function jsonBytes(value:unknown,wire=false):number {
  const seen=new WeakMap<object,number>(),encoder=new TextEncoder();
  function count(v:unknown):number {
    if(v===null || typeof v!=='object')return encoder.encode(JSON.stringify(v)).length;
    const bound=wire?leaves.get(v):undefined;
    if(bound)return count(bound.raw);
    const known=seen.get(v);
    if(known===-1)throw new Error('invalid_input');
    if(known!==undefined)return known;
    seen.set(v,-1);
    let bytes=2;
    if(Array.isArray(v)){
      bytes+=Math.max(0,v.length-1);
      for(const item of v)bytes+=count(item);
    }else{
      let comma=0;
      for(const [key,item] of Object.entries(v))if(item!==undefined){bytes+=comma+count(key)+1+count(item);comma=1;}
    }
    seen.set(v,bytes);return bytes;
  }
  return count(value);
}
