import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readdir, readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const [oldDir,newDir,output]=process.argv.slice(2);
assert(oldDir && newDir && output,'Pass the 0.6.1 dist, 0.6.2 dist and output JSON.');
const web=fileURLToPath(new URL('../../../apps/web/',import.meta.url));
const require=createRequire(join(web,'package.json'));
const {chromium}=require('@playwright/test');
const {preview}=await import(pathToFileURL(require.resolve('vite')).href);
const sha=data=>createHash('sha256').update(data).digest('hex');
const cases=['rectangle','velocity','automation'];
async function fingerprint(root){
  const assets=[];
  async function walk(dir,prefix=''){
    for(const entry of await readdir(dir,{withFileTypes:true})){
      const path=prefix+entry.name;
      if(entry.isDirectory())await walk(join(dir,entry.name),path+'/');
      else assets.push({path,sha256:sha(await readFile(join(dir,entry.name)))});
    }
  }
  await walk(root);
  assets.sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  return sha(JSON.stringify(assets));
}
function stats(values){
  const sorted=[...values].sort((a,b)=>a-b);
  return {median:sorted[Math.floor(sorted.length/2)],min:sorted[0],max:sorted.at(-1)};
}
// Measure from the application click until its checked result is visible. Inputs,
// module selection, Playwright transport and receipt download stay outside the timer.
async function clickToResult(page,button,target){
  return page.evaluate(({button,target})=>new Promise((resolve,reject)=>{
    if(document.querySelector(target))return reject(new Error('Previous result still visible.'));
    const observer=new MutationObserver(()=>{
      if(document.querySelector(target)){
        const elapsed=performance.now()-start;
        clearTimeout(timer);observer.disconnect();resolve(elapsed);
      }
    });
    const timer=setTimeout(()=>{observer.disconnect();reject(new Error('Result timeout.'));},15000);
    observer.observe(document.body,{subtree:true,childList:true,attributes:true,characterData:true});
    const start=performance.now();
    document.querySelector(button).click();
  }),{button,target});
}
const tid=id=>'[data-testid="'+id+'"]';
async function formula(page,name,round){
  const rectangle=name==='rectangle',pick=rectangle?'rectangle-area':'constant-speed';
  await page.getByTestId('formula-pick-'+pick+'-1.0.0').click();
  const key=rectangle?'width':'distance', magnitude=rectangle?(round%2?4:8):(round%2?10:14);
  await page.getByTestId('formula-input-'+key).fill(String(magnitude));
  await page.getByTestId('formula-input-'+(rectangle?'height':'time')).fill(rectangle?'3':'2');
  const expected=String(rectangle?magnitude*3:magnitude/2), unit=rectangle?'m^2':'m/s';
  const ms=await clickToResult(page,tid('formula-run'),tid('formula-result')+'[data-value="'+expected+'"][data-unit="'+unit+'"]');
  assert.equal(await page.getByTestId('formula-result').getAttribute('data-value'),expected);
  return {ui_ms:ms,value:expected,unit};
}
const ref=name=>({ref:name});
async function flow(page,round){
  const typed=(value,unit)=>({value,unit});
  const distance=String(round%2?10:14);
  const flow={format:'dars-flow',version:2,id:'chain',inputs:{},steps:[
    {id:'v',op:'formula',formula:'constant-speed',version:'1.0.0',arguments:{distance:typed(distance,'m'),time:typed('2','s')}},
    {id:'distance',op:'arithmetic',left:ref('v'),operator:'*',right:typed('2','s'),unit:'m'},
    {id:'area',op:'arithmetic',left:ref('distance'),operator:'^',right:'2',unit:'m^2'},
  ],outputs:['area']};
  await page.getByTestId('flow-editor').fill(JSON.stringify(flow));
  const ms=await clickToResult(page,tid('flow-run'),tid('flow-results'));
  const dl=page.waitForEvent('download');await page.getByTestId('flow-proof').click();
  const raw=await readFile(await(await dl).path()), proof=JSON.parse(raw);
  const expected=String(Number(distance)**2);
  assert.equal(proof.status,'verified');
  assert.deepEqual(proof.outputs.area,{value:expected,unit:'m^2'});
  assert.equal(proof.values['/area/value'].transfer.unit,'m^2');
  return {ui_ms:ms,execution_ms:proof.elapsedMs,charged_bytes:proof.used.chargedBytes,proof_bytes:raw.length,value:expected,unit:'m^2'};
}
const version=['0.6.1','0.6.2'],dirs=[resolve(oldDir),resolve(newDir)];
const channel=process.env.DARS_BROWSER_CHANNEL||'chrome';
const browser=await chromium.launch({channel});
const servers=[],contexts=[],pages=[],versions={};
try{
  for(const [i,dir] of dirs.entries()){
    const verified=JSON.parse(await readFile(new URL(i?'dimensions-after.json':'dimensions-before.json',import.meta.url)));
    assert.equal(await fingerprint(dir),verified.asset_set_sha256);
    const row={source_commit:verified.source_commit,asset_set_sha256:verified.asset_set_sha256,external_requests:0,cases:{}};
    versions[version[i]]=row;
    const server=await preview({root:web,build:{outDir:dir},preview:{host:'127.0.0.1',port:0},logLevel:'error'});
    servers.push(server);
    const origin='http://127.0.0.1:'+server.httpServer.address().port;
    const context=await browser.newContext({locale:'en-US'});
    contexts.push(context);
    await context.route('**/*',route=>{
      if(new URL(route.request().url()).origin===origin)return route.continue();
      row.external_requests++;return route.abort();
    });
    const tabs={};
    for(const mod of ['formula-studio','automation-studio']){
      const page=await context.newPage();await page.goto(origin);
      await page.locator('nav.module-navigation select').selectOption(mod);tabs[mod]=page;
    }
    pages.push(tabs);
    for(const name of cases)row.cases[name]={samples:[]};
  }
  for(let round=0;round<=11;round++){
    for(const i of round%2?[0,1]:[1,0]){
      for(const name of cases){
        const page=pages[i][name==='automation'?'automation-studio':'formula-studio'];
        await page.bringToFront();
        const sample=await (name==='automation'?flow(page,round):formula(page,name,round));
        if(round)versions[version[i]].cases[name].samples.push(sample);
      }
    }
  }
  for(const [i,tag] of version.entries()){
    const row=versions[tag];assert.equal(row.external_requests,0);
    assert.equal(await fingerprint(dirs[i]),row.asset_set_sha256);
    for(const name of cases){
      const series=row.cases[name];
      series.ui_ms=stats(series.samples.map(s=>s.ui_ms));
      if(name==='automation'){
        for(const key of ['execution_ms','proof_bytes','charged_bytes'])series[key]=stats(series.samples.map(s=>s[key]));
      }
      assert.deepEqual(series.samples.map(s=>[s.value,s.unit]),versions[version[1-i]].cases[name].samples.map(s=>[s.value,s.unit]));
    }
  }
  await writeFile(output,JSON.stringify({browser:{channel,version:browser.version()},versions,
    method:'Two hash-verified production bundles on the same physical Windows system, isolated loopback origins and profiles in the same browser. One warm-up and 11 measured executions per workload and version. The version order alternates on each round. Every result and unit is compared to the independent arithmetic fixture. The automation also exports and checks its receipt.',
    timing:'ui_ms uses the page performance clock from the Run click to observation of the UI result. execution_ms is the Automation Studio execution clock from the exported receipt. Charged bytes are the cumulative budget counter. Proof bytes are the exported UTF-8 length.',
    limits:'Short paired sample. Browser and operating-system scheduling affect ranges. This measures the two formulas and one three-step flow only. The incremental physical RAM target, long-run retention and growth of intermediate values and proof files remain open. No model process participated.'},null,2)+'\n');
  console.log(Object.fromEntries(version.map(tag=>[tag,Object.fromEntries(cases.map(n=>[n,versions[tag].cases[n].ui_ms]))])));
}finally{
  for(const context of contexts)await context.close();
  await browser.close();
  for(const server of servers)await new Promise((resolve,reject)=>server.httpServer.close(error=>error?reject(error):resolve()));
}
