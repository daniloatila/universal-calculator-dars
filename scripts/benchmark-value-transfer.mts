import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {derivedValue} from '../apps/web/src/transfer-value.ts';
import init,{evaluate_value_record_json} from '../apps/web/src/wasm/dars_wasm.js';

// Compare the two transport representations for the same Rust output. CPU time here
// covers encoding and decoding only. Physical process memory is measured separately.
await init({module_or_path:await readFile(new URL('../apps/web/src/wasm/dars_wasm_bg.wasm',import.meta.url))});
const proof=JSON.parse(evaluate_value_record_json('sqrt(2)','{}')).proof;
const structured=derivedValue(proof,[],'1','sample');
assert.equal(structured.exactness,'approximate');
const count=128, rounds=101;
function measure(value:unknown) {
  const values=Array(count).fill(value),samples:number[]=[];
  const serialized=JSON.stringify(values);
  for(let i=-10;i<rounds;i++) {
    const start=performance.now();
    const decoded=JSON.parse(JSON.stringify(values));
    const elapsed=performance.now()-start;
    assert.equal(decoded.length,count);
    if(i>=0) samples.push(elapsed);
  }
  samples.sort((a,b)=>a-b);
  return {json_bytes:Buffer.byteLength(serialized),median_ms:samples[Math.floor(rounds/2)],p95_ms:samples[Math.floor(rounds*0.95)]};
}
console.log(JSON.stringify({method:'Same process, same 128 Rust representatives, ten warm-ups then 101 encode/decode trials per representation. Serialized bytes are independent of physical RAM.',
  node:process.version,values:count,samples:rounds,display_string:measure(proof.result),structured_value:measure(structured)},null,2));
