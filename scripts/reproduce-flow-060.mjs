import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readdir, readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

// Run against the original, published asset set. Never evaluate the editable working tree.
const web = fileURLToPath(new URL('../apps/web/', import.meta.url));
const require = createRequire(join(web, 'package.json'));
const {chromium} = require('@playwright/test');
const {preview} = await import(pathToFileURL(require.resolve('vite')).href);
const dist = resolve(process.argv[2] || join(web, 'dist'));
const out = process.argv[3];
const baseline = JSON.parse(await readFile(new URL('../evidence/objective-06/integrated-audit/browser.json', import.meta.url)));
const hash = data => createHash('sha256').update(data).digest('hex');
const assets = [];
async function inspect(directory, prefix = '') {
  for (const entry of await readdir(directory, {withFileTypes:true})) {
    const path = prefix + entry.name;
    if (entry.isDirectory()) await inspect(join(directory, entry.name), path+'/');
    else assets.push({path, sha256:hash(await readFile(join(directory, entry.name)))});
  }
}
await inspect(dist);
assets.sort((a,b) => a.path < b.path ? -1 : a.path > b.path ? 1 : 0);
assert.equal(hash(JSON.stringify(assets)), baseline.asset_set_sha256);
const ref = name => ({ref:name});
const flow = (id,steps,outputs) => ({format:'dars-flow',version:1,id,inputs:{},steps,outputs});
const scenario = (id,currency) => ({id,op:'call',module:'financial',operation:'compound_interest',
  input:{principal:'100',rate:'0.10',periods:1},options:{currency,rounding:'half_even'}});
const choose = (id,left,compare,right) => ({id,op:'choose',left,compare,right,
  then:[{id:'answer',op:'let',value:true}],else:[{id:'answer',op:'let',value:false}],result:'answer'});
const a=ref('brl.amount_exact'), b=ref('usd.amount_exact');
const inputs=[scenario('brl','BRL'), scenario('usd','USD')];
const money=flow('money', [...inputs,
  {id:'sum',op:'arithmetic',left:a,operator:'+',right:b},
  {id:'difference',op:'arithmetic',left:a,operator:'-',right:b},
  ...['eq','gt','lt'].map(relation=>choose(relation,a,relation,b)),
  {id:'comparator',op:'comparison',metric:'amount',reference:ref('brl'),alternative:ref('usd')}
], ['brl','usd','sum','difference','eq','gt','lt','comparator']);
const root=flow('root', [
  {id:'root_two',op:'call',module:'standard',operation:'evaluate',input:'sqrt(2)'},
  {id:'square',op:'arithmetic',left:ref('root_two'),operator:'^',right:'2'},
  ...['eq','gt','lt'].map(relation=>choose(relation,ref('square'),relation,'2'))
], ['root_two','square','eq','gt','lt']);
const server=await preview({root:web,build:{outDir:dist},preview:{host:'127.0.0.1',port:0},logLevel:'error'});
let browser;
try {
  browser=await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL || undefined,executablePath:process.env.DARS_CHROME_EXECUTABLE || undefined});
  const page=await browser.newPage();
  const base='http://127.0.0.1:'+server.httpServer.address().port;
  let external=0;
  await page.route('**/*',route=>{
    if(new URL(route.request().url()).origin!==base){external++;return route.abort();}
    return route.continue();
  });
  await page.goto(base);
  await page.locator('nav.module-navigation select').selectOption('automation-studio');
  const receipts={};
  for(const doc of [money,root]){
    await page.getByTestId('flow-editor').fill(JSON.stringify(doc));
    await page.getByTestId('flow-run').click();
    await page.getByTestId('flow-results').waitFor();
    const pending=page.waitForEvent('download');
    await page.getByTestId('flow-proof').click();
    const download=await pending;
    receipts[doc.id]=JSON.parse(await readFile(await download.path()));
  }
  assert.equal(receipts.money.outputs.sum,'220');
  assert.equal(receipts.money.outputs.difference,'0');
  assert.equal(receipts.money.outputs.eq,true);
  assert.equal(receipts.money.outputs.gt,false);
  assert.equal(receipts.money.outputs.lt,false);
  assert.equal(receipts.money.outputs.comparator.selected.status,'incompatible');
  assert.equal(receipts.money.outputs.comparator.selected.reason,'currency_mismatch');
  assert.equal(receipts.root.trace[0].proof.exactness,'approximate');
  assert.equal(receipts.root.trace[1].proof.exactness,'exact');
  assert.equal(receipts.root.outputs.eq,false);
  assert.equal(external,0);
  const report={version:'0.6.0',audited_source_commit:baseline.source_commit,asset_set_sha256:baseline.asset_set_sha256,
    assets:assets.length,browser:browser.version(),browser_channel:process.env.DARS_BROWSER_CHANNEL || 'chromium',
    method:'Installed browser, original production assets, Automation Studio editor, exported receipts',external_requests:external,receipts};
  if(out){await mkdir(dirname(out),{recursive:true});await writeFile(out,JSON.stringify(report,null,2)+'\n');}
  console.log('Original currency and precision defects reproduced using the verified production assets.');
}finally{await browser?.close();await new Promise((resolve,reject)=>server.httpServer.close(err=>err?reject(err):resolve()));}
