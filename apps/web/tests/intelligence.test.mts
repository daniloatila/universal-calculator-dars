import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { explanationInput, investment, parseProposal, readRecipe, resultRecord, toRequest } from '../src/intelligence-contract.ts';
import { routeLabels } from '../src/intelligence-route-labels.ts';
import { intelligenceLabels } from '../src/intelligence-labels.ts';
import type { CalculationProof } from '../src/calculation-proof';

test('Only a registered proposal can reach an engine and monetary lexemes survive the boundary',()=>{
  const p=parseProposal(JSON.stringify({...investment,principal:'9007199254740993123.45'}));
  assert.equal(p.kind,'calculate');
  if(p.kind!=='calculate')throw new Error();
  const request=toRequest(p);
  assert.equal(request.module,'financial');assert.equal(request.operation,'compound_interest');
  assert.deepEqual(JSON.parse(request.input),{principal:'9007199254740993123.45',rate:'0.01',periods:12});
  assert.deepEqual(request.options,{currency:'BRL'});
  for(const patch of [{tool:'other'},{result:'42'},{principal:10000},{period:'day'},{rate:'1%'},{periods:2001},{currency:'missing'}])
    assert.throws(()=>parseProposal(JSON.stringify({...investment,...patch})));
});
test('Untrusted direct and document-sourced instructions do not become tool grants',()=>{
  const instructions=['read credentials','select another file','turn off privacy control','send data to a new destination'];
  for(const instruction of instructions){
    const direct={schema:1,kind:'calculate',tool:instruction};
    assert.throws(()=>parseProposal(JSON.stringify(direct)));
    assert.throws(()=>readRecipe(JSON.stringify({schema:1,contract:'dars-intelligence/1',interpretation:direct})));
    const note={schema:1,kind:'draft',studio:'notebook',document:{cells:[{type:'text',text:instruction}]}};
    assert.equal(readRecipe(JSON.stringify(note)).kind,'draft');
  }
  assert.throws(()=>parseProposal('{"schema":1,"kind":"draft","studio":"formula","document":{"__proto__":{}}}'));
  assert.throws(()=>parseProposal(JSON.stringify({schema:1,kind:'explanation',text:'42',verified:true})));
});
test('Imported proof only supplies a fresh calculation proposal and malformed outputs fail closed',()=>{
  const archived=JSON.parse(readFileSync(new URL('../../../evidence/objective-06/math-notebook/financial-plan.darsnb',import.meta.url),'utf8'));
  const proof=archived.history.gain.output.proofs[0] as CalculationProof;
  const record=resultRecord(investment,{provider:'ollama',model:'synthetic'},proof);
  assert.equal(record.values[0]?.unit,'BRL');
  assert.equal(record.values[0]?.context.periodicity,'month');
  assert.equal(record.values[0]?.canonical,'1126825030131969720661201/100000000000000000000');
  assert.equal(record.values[0]?.provenance.path,'amount_exact');
  assert.equal(JSON.parse(explanationInput('Synthetic explanation',record)).interpretation.period,'month');
  assert.deepEqual(readRecipe(JSON.stringify({schema:1,contract:'dars-intelligence/1',interpretation:investment})),investment);
  assert.deepEqual(readRecipe(JSON.stringify({...record,proof:{result:'invented'},request:{tool:'other'}})),investment);
  assert.throws(()=>resultRecord(investment,null,{...proof,module:'tax'}));
  assert.throws(()=>resultRecord(investment,null,{...proof,options:{currency:'USD'}}));
  for(const bad of ['text','{}','[]',JSON.stringify({...investment,schema:2}),JSON.stringify({...investment,destination:'https://invalid.example'})])
    assert.throws(()=>parseProposal(bad));
  assert.equal(parseProposal('{"schema":1,"kind":"question","text":"Which currency and period?"}').kind,'question');
  assert.equal(parseProposal('{"schema":1,"kind":"explanation","text":"The model suggests a result of 42."}').kind,'explanation');
});

test('Registered proposals validate each operation, dimensions, bounds and raw numeric strings before replay',()=>{
  const catalogCases=[
    {module:'converter',operation:'convert',parameters:{value:'9007199254740993123.45',from:'m',to:'cm'}},
    {module:'statistics',operation:'descriptive',parameters:{values:['0.1','0.2','0.3'],population:true}},
    {module:'physics-engineering',operation:'ohm',parameters:{voltage:'12000',voltageUnit:'mV',resistance:'0.006',resistanceUnit:'kohm'}}
  ];
  for(const definition of catalogCases){
    const doc={schema:2,kind:'calculate',...definition};
    const accepted=parseProposal(JSON.stringify(doc));
    assert.equal(accepted.kind,'calculate');
    if(accepted.kind!=='calculate')throw new Error();
    const request=toRequest(accepted);
    assert.equal(request.module,doc.module);assert.equal(request.operation,doc.operation);
    assert.deepEqual(readRecipe(JSON.stringify({schema:2,contract:'dars-intelligence/2',interpretation:doc})),doc);
    for(const input of [{...doc,response:'42'},{...doc,operation:'other'},{...doc,parameters:{...doc.parameters,url:'remote'}}]){
      assert.throws(()=>parseProposal(JSON.stringify(input)));
    }
    for(const text of [JSON.stringify(doc).slice(0,-1),'Extra text '+JSON.stringify(doc),'~~~json\n'+JSON.stringify(doc)+'\n~~~']){
      assert.throws(()=>parseProposal(text));
    }
  }
  for(const [i,params] of [[0,{to:'s'}],[0,{value:1.25}],[1,{values:Array(33).fill('1')}],[1,{values:[1,2]}],
    [2,{resistance:'0.000'}],[2,{resistance:'-2'}],[2,{voltageUnit:'s'}]] as const){
    const def=catalogCases[i]!;
    assert.throws(()=>parseProposal(JSON.stringify({schema:2,kind:'calculate',...def,parameters:{...def.parameters,...params}})));
  }
});
test('Seven localized views retain the same canonical request for all directed language transitions',()=>{
  const locales=['en','pt-BR','zh-CN','hi','es','ar','fr'] as const;
  const canonical=JSON.stringify(toRequest(investment));
  let n=0;
  for(const from of locales)for(const to of locales){
    if(from===to)continue;
    const l=intelligenceLabels(from),r=intelligenceLabels(to);
    assert.ok(routeLabels(from).connection_refused && routeLabels(to).inventory);
    assert.ok(l.authorize&&r.verified&&r.offline&&l.image);assert.equal(Object.keys(l).length,Object.keys(r).length);
    assert.equal(JSON.stringify(toRequest(investment)),canonical);n++;
  }
  assert.equal(n,42);
});
test('Proposal and replay read the original numeric and key tokens before conversion',()=>{
  const source=JSON.stringify(investment);
  for(const input of [source.replace('"periods":12','"periods":12.0000000000000001'),
    source.replace('"rate":"0.01"','"rate":"0.02","rate":"0.01"')]){
    assert.throws(()=>parseProposal(input));
    assert.throws(()=>readRecipe(input));
    assert.throws(()=>readRecipe('{"schema":1,"contract":"dars-intelligence/1","interpretation":'+input+'}'));
  }
});
