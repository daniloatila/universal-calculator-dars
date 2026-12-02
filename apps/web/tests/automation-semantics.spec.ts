import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import type { FlowReceipt } from '../src/automation-flow';

type Step = Record<string,unknown>;
const ref=(path:string)=>({ref:path});
const amount=ref('brl.amount_exact'), alternate=ref('usd.amount_exact');
const interest=(id:string,currency:string):Step=>({id,op:'call',module:'financial',operation:'compound_interest',
  input:{principal:'100',rate:'0.10',periods:1},options:{currency,rounding:'half_even'}});
const pair=[interest('brl','BRL'),interest('usd','USD')];
const math=(id:string,left:unknown,operator:string,right:unknown):Step=>({id,op:'arithmetic',left,operator,right});
const condition=(id:string,left:unknown,compare:string,right:unknown,extra:Step={}):Step=>({
  id,op:'choose',left,compare,right,then:[{id:'answer',op:'let',value:'yes'}],
  else:[{id:'answer',op:'let',value:'no'}],result:'answer',...extra
});
const declare=(id:string,value:unknown)=>({id,op:'let',value});
const doc=(steps:Step[],outputs:string[])=>({format:'dars-flow',version:2,id:'review',inputs:{},steps,outputs});
async function open(page:Page) {
  await page.goto('/');
  await page.locator('nav.module-navigation select').selectOption('automation-studio');
}
async function run(page:Page,steps:Step[],outputs:string[]):Promise<FlowReceipt>{
  await page.getByTestId('flow-editor').fill(JSON.stringify(doc(steps,outputs)));
  await page.getByTestId('flow-run').click();
  await expect(page.getByTestId('flow-results')).toBeVisible();
  const pending=page.waitForEvent('download');
  await page.getByTestId('flow-proof').click();
  const saved=await pending;
  return JSON.parse(await readFile((await saved.path())!,'utf8')) as FlowReceipt;
}
test('Money retains its currency across projections, aliases, comparisons and an explicit FX conversion',async({page},info)=>{
  await open(page);
  const blocked:Record<string,unknown>={};
  for(const op of ['+','-','eq','lt','gt']){
    const step=op==='+'||op==='-'?math('x',amount,op,alternate):condition('x',amount,op,alternate);
    const result=await run(page,[...pair,step],['x']);
    expect(result.status).toBe('failed');
    expect(['unit','semantic_mismatch']).toContain(result.error);
    blocked[op]={status:result.status,error:result.error,outputs:result.outputs};
  }
  const alias=await run(page,[...pair,declare('pair',[{money:amount},{money:alternate}]),
    {id:'col',op:'collect',items:ref('pair'),field:'money'},
    math('x',ref('col.0'),'+',ref('col.1'))],['x']);
  expect(alias.status).toBe('failed');
  const valid=await run(page,[...pair,{id:'fx',op:'convert_currency',value:alternate,to:'BRL',rate:'5',
    reference_date:'2026-12-02',rate_source:'Synthetic fixed scenario'},math('x',ref('fx'),'+',amount),
    {id:'compare',op:'comparison',reference:ref('brl'),alternative:ref('usd'),metric:'amount'}],['fx','x','compare']);
  expect(valid.status).toBe('verified');
  expect(valid.outputs.x).toBe('660');
  expect(valid.values['/fx']?.transfer).toMatchObject({unit:'BRL',canonical:'550',provenance:{kind:'currency_conversion'}});
  expect(valid.outputs.compare).toMatchObject({selected:{reason:'currency_mismatch',status:'incompatible'}});
  await info.attach('currency-transfer.json',{body:JSON.stringify({blocked,alias:alias.error,verified:valid}),contentType:'application/json'});
});
test('An irrational projection carries its interval through arithmetic, arrays, iteration, branches and replay',async({page},info)=>{
  await open(page);
  const steps:Step[]=[
    {id:'root',op:'call',module:'standard',operation:'evaluate',input:'sqrt(2)'},
    declare('samples',[{v:ref('root')}]),{id:'col',op:'collect',items:ref('samples'),field:'v'},
    {id:'squares',op:'each',items:ref('col'),body:[math('squared',ref('item'),'^','2')],result:'squared'},
  ];
  const threeWay={indeterminate:[declare('answer','unknown')]};
  const all=[...steps,condition('relation',ref('squares.0'),'eq','2',threeWay),
    condition('within',ref('squares.0'),'eq','2',{...threeWay,tolerance:'0.00000000000000000001'}),
    condition('lower',ref('squares.0'),'gt','1',threeWay),
    {id:'display',op:'extract_scalar',value:ref('root'),purpose:'Check the presented decimal as a separate number'},
    math('display_square',ref('display'),'^','2')];
  const outputs=['squares','relation','within','lower','display_square'];
  const r=await run(page,all,outputs);
  expect(r.status).toBe('verified');
  expect(r.outputs).toMatchObject({relation:'unknown',within:'yes',lower:'yes'});
  const value=r.values['/squares/0']?.transfer;
  expect(value?.exactness).toBe('approximate');
  expect(value?.interval).toBeDefined();
  function signAgainstTwo(q:string) {
    const [n,d='1']=q.split('/');
    return BigInt(n!)-2n*BigInt(d);
  }
  // sqrt(2)^2 = 2 in the original domain. The outward enclosure must include 2.
  expect(signAgainstTwo(value!.interval!.lower)<=0n).toBe(true);
  expect(signAgainstTwo(value!.interval!.upper)>=0n).toBe(true);
  expect(r.trace.find(s=>s.step==='squares.0.squared')?.proof?.exactness).toBe('exact');
  expect(r.trace.find(s=>s.step==='within')).toMatchObject({outcome:'true',tolerance:'1/100000000000000000000'});
  expect(r.values['/display_square']?.transfer?.exactness).toBe('exact');
  const replay=await run(page,all,outputs);
  expect([replay.values,replay.trace,replay.outputs]).toEqual([r.values,r.trace,r.outputs]);
  const undecided=await run(page,[...steps,condition('relation',ref('squares.0'),'eq','2')],['relation']);
  expect(undecided.error).toBe('indeterminate');
  expect(undecided.trace.at(-1)?.outcome).toBe('indeterminate');
  await info.attach('irrational-transfer.json',{body:JSON.stringify({verified:r,without_indeterminate_branch:undecided.error,replay_equal:true}),contentType:'application/json'});
});
test('Typed literals, nested paths and formulas retain their dimensions and exact fractions',async({page})=>{
  await open(page);
  const typed=(value:string,unit:string)=>({value,unit});
  const fx=await run(page,[declare('box',[typed('5','m'),typed('5','s')]),
    math('bad',ref('box.0.value'),'+',ref('box.1.value'))],['bad']);
  expect(fx.error).toBe('unit');
  const valid=await run(page,[{...math('total',typed('1','m'),'+',typed('25','cm')),unit:'m'},
    math('third','1','/','3'),math('whole',ref('third'),'*','3')],['total','third','whole']);
  expect(valid.status).toBe('verified');
  expect(valid.values['/total/value']?.transfer).toMatchObject({canonical:'5/4',unit:'m',provenance:{kind:'unit_conversion'}});
  expect(valid.outputs.whole).toBe('1');
  expect(valid.values['/third']?.transfer?.exactness).toBe('exact');
  const bad=await run(page,[interest('brl','BRL'),{id:'f',op:'formula',formula:'arithmetic-mean',version:'1.0.0',
    arguments:{a:{value:ref('brl.amount_exact'),unit:'1'},b:{value:'2',unit:'1'}}}],['f']);
  expect(bad.status).toBe('failed');
});
test('A version 1 saved flow shows its old outputs and requires a deliberate migration before execution',async({page})=>{
  await open(page);
  const fixture={format:'dars-flow-proof',version:1,flow:{...doc([declare('x','9')],['x']),version:1},trace:[],outputs:{x:'old'},sourceHashes:[]};
  await page.locator('[data-testid="automation-studio"] input[type=file]').first().setInputFiles({
    name:'historical.proof.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(fixture))});
  await expect(page.getByTestId('flow-run')).toBeDisabled();
  await page.getByText('Historical outputs',{exact:true}).click();
  await expect(page.locator('[data-testid="automation-studio"] details pre')).toContainText('old');
  await page.getByTestId('flow-migrate').click();
  await page.getByTestId('flow-run').click();
  await expect(page.getByTestId('flow-results')).toContainText('"9"');
});

test('Compound velocity powers and distance divided by velocity require the correct target dimensions',async({page})=>{
  await open(page);
  const velocity={value:'5',unit:'m/s'}, distance={value:'6',unit:'m'}, slower={value:'2',unit:'m/s'};
  const cases=[
    {left:velocity,operator:'^',right:'2',unit:'m^2/s^2',value:'25'},
    {left:velocity,operator:'^',right:'2',unit:'m/s^2',value:null},
    {left:distance,operator:'/',right:slower,unit:'s',value:'3'},
    {left:distance,operator:'/',right:slower,unit:'1/s',value:null},
  ];
  for(const {left,operator,right,unit,value} of cases){
    const receipt=await run(page,[{...math('x',left,operator,right),unit}],['x']);
    if(value===null){
      expect(receipt.status).toBe('failed');
      expect(receipt.error).toBe('unit');
      expect(receipt.trace[0]?.proof).toBeUndefined();
    }else{
      expect(receipt.outputs.x).toEqual({value,unit});
      expect(receipt.trace[0]?.proof).toMatchObject({module:'standard',result:value});
      expect(receipt.values['/x/value']?.transfer).toMatchObject({canonical:value,unit});
    }
  }
});

test('A speed from a pinned formula retains its unit in references, branches and iterations',async({page})=>{
  await open(page);
  const velocity={id:'velocity',op:'formula',formula:'constant-speed',version:'1.0.0',
    arguments:{distance:{value:'10',unit:'m'},time:{value:'2',unit:'s'}}};
  const result=await run(page,[velocity,
    {id:'choice',op:'choose',left:{value:'1',unit:'1'},compare:'gt',right:'0',result:'v',
      then:[declare('v',ref('velocity'))],else:[declare('v',{value:'0',unit:'m/s'})]},
    {id:'batch',op:'each',items:[ref('choice')],body:[{...math('squared',ref('item'),'^','2'),unit:'m^2/s^2'}],result:'squared'},
  ],['choice','batch']);
  expect(result.outputs).toEqual({choice:{value:'5',unit:'m/s'},batch:[{value:'25',unit:'m^2/s^2'}]});
  expect(result.values['/choice/value']?.transfer?.unit).toBe('m/s');
  expect(result.values['/batch/0/value']?.transfer?.unit).toBe('m^2/s^2');
});

test('A pre-correction v2 dimensional proof opens as history before the new rules are applied',async({page})=>{
  await open(page);
  const flow=doc([{...math('x',{value:'5',unit:'m/s'},'^','2'),unit:'m/s^2'}],['x']);
  const historic={format:'dars-flow-proof',version:2,flow,values:{},trace:[],outputs:{x:{value:'25',unit:'m/s^2'}},sourceHashes:[]};
  const picker=page.locator('[data-testid="automation-studio"] input[type=file]').first();
  await picker.setInputFiles({name:'historical.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(historic))});
  await expect(page.getByTestId('flow-run')).toBeDisabled();
  await page.getByText('Historical outputs',{exact:true}).click();
  await expect(page.locator('[data-testid="automation-studio"] details pre')).toContainText('m/s^2');
  await page.getByTestId('flow-migrate').click();
  await page.getByTestId('flow-run').click();
  await expect(page.getByTestId('flow-status')).toContainText('Failed unit');
  await picker.setInputFiles({name:'original.darsflow',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(flow))});
  await expect(page.getByText('Review compound-unit targets. New calculations use the 0.6.2 dimensional rules.')).toBeVisible();
  await expect(page.getByTestId('flow-results')).toHaveCount(0);
  await expect(page.getByTestId('flow-run')).toBeEnabled();
});
