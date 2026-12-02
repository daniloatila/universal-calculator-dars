import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readdir, readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join, resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const [bundle,output]=process.argv.slice(2);
assert(bundle && output,'Pass the final production distribution and a local receipt directory.');
const dist=resolve(bundle), web=fileURLToPath(new URL('../../../apps/web/',import.meta.url));
const require=createRequire(join(web,'package.json'));
const {chromium}=require('@playwright/test');
const {preview}=await import(pathToFileURL(require.resolve('vite')).href);
const old=JSON.parse(await readFile(new URL('intermediate-chained-before.json',import.meta.url)));
const final=JSON.parse(await readFile(new URL('dimensions-after.json',import.meta.url)));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
async function fingerprint(){
  const entries=[];
  async function visit(dir,prefix=''){
    for(const e of await readdir(dir,{withFileTypes:true})){
      const path=prefix+e.name;
      if(e.isDirectory())await visit(join(dir,e.name),path+'/');
      else entries.push({path,sha256:sha(await readFile(join(dir,e.name)))});
    }
  }
  await visit(dist);
  entries.sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  return sha(JSON.stringify(entries));
}
assert.equal(old.source_commit,'38b763bfbaaf5c1b86e530874d91f606834915a7');
assert.equal(await fingerprint(),final.asset_set_sha256);
const server=await preview({root:web,build:{outDir:dist},preview:{host:'127.0.0.1',port:0},logLevel:'error'});
const channel=process.env.DARS_BROWSER_CHANNEL||'chrome';
let browser;
try {
  browser=await chromium.launch({channel});
  const page=await browser.newPage({locale:'en-US'});
  const origin='http://127.0.0.1:'+server.httpServer.address().port;
  let external=0;
  await page.route('**/*',route=>{
    if(new URL(route.request().url()).origin===origin)return route.continue();
    external++;
    return route.abort();
  });
  await page.goto(origin);
  const menu=page.locator('nav.module-navigation select');
  await menu.selectOption('automation-studio');
  const identity={source_commit:final.source_commit,asset_set_sha256:final.asset_set_sha256,browser:{channel,version:browser.version()}};
  const fixed={...identity,intermediate_source:old.source_commit,external_requests:0,cases:{}};
  const expected={
    reordered_value:{first:{value:'3',unit:'s*m'}},reordered_sum:{result:{value:'4',unit:'s*m'}},reordered_compare:{result:true},
    converted_value:{first:'10'},converted_sum:{result:{value:'11',unit:'m/s'}},converted_compare:{result:true},
  };
  for(const [name,out] of Object.entries(expected)){
    const previous=old.cases[name];
    assert.equal(sha(JSON.stringify(previous.receipt)),previous.receipt_sha256);
    await page.getByTestId('flow-editor').fill(JSON.stringify(previous.receipt.flow));
    await page.getByTestId('flow-run').click();await page.getByTestId('flow-results').waitFor();
    const pending=page.waitForEvent('download');await page.getByTestId('flow-proof').click();
    const bytes=await readFile(await(await pending).path()),receipt=JSON.parse(bytes);
    assert.equal(receipt.status,'verified');
    assert.deepEqual(receipt.outputs,out);
    if(name==='converted_value')assert.equal(receipt.values['/first'].transfer.unit,'m/s');
    fixed.cases[name]={intermediate_export_sha256:previous.receipt_sha256,observed_status:(await page.getByTestId('flow-status').innerText()).trim(),receipt_sha256:sha(bytes),receipt};
  }
  assert.equal(external,0);
  await mkdir(output,{recursive:true});
  await writeFile(join(output,'chained-after.json'),JSON.stringify(fixed,null,2)+'\n');
  const history={...identity,original_source:'bec5cc65086d28dc9dada2f8c76aefb11fc79e0d',observations:[],external_requests:0};
  await menu.selectOption('formula-studio');
  for(const [file,result,unit,replayable] of [['formula-money-rate-061.json','5/2','USD/s',true],['formula-temperature-061.json','20','degC^1',false]]){
    const bytes=await readFile(join(web,'tests','fixtures',file)),original=JSON.parse(bytes);
    assert.equal(original.proof.engine_version,'0.6.1');
    await page.getByTestId('formula-file').setInputFiles({name:file,mimeType:'application/json',buffer:bytes});
    await page.getByTestId('formula-historical').waitFor();
    assert.ok((await page.getByTestId('formula-historical').innerText()).includes(result+' '+unit));
    assert.equal(await page.getByTestId('formula-result').count(),0);
    const proof=JSON.parse(await page.getByTestId('formula-historical-proof').textContent());
    assert.deepEqual(proof,original.proof);
    assert.equal(await page.getByTestId('formula-run').isEnabled(),replayable);
    const item={fixture:'../../../apps/web/tests/fixtures/'+file,fixture_sha256:sha(bytes),stored_result:result,stored_unit:unit,
      stored_proof_unchanged:true,opened_without_computing:true,run_enabled:replayable};
    if(replayable){
      await page.getByTestId('formula-run').click();await page.getByTestId('formula-result').waitFor();
      const replay=JSON.parse(await page.getByTestId('formula-proof-record').textContent());
      assert.equal(replay.proof.engine_version,'0.6.2');assert.equal(replay.proof.result,result);assert.equal(replay.result_value.unit,unit);
      item.new_rust_proof=replay.proof;
    }else{
      assert.equal(await page.getByTestId('formula-verify').isEnabled(),false);
    }
    history.observations.push(item);
  }
  assert.equal(external,0);
  assert.equal(await fingerprint(),final.asset_set_sha256);
  await writeFile(join(output,'formula-history.json'),JSON.stringify(history,null,2)+'\n');
  console.log('Six chained flows and two genuine 0.6.1 formula receipts verified on',final.source_commit);
}finally{
  await browser?.close();await new Promise((res,rej)=>server.httpServer.close(err=>err?rej(err):res()));
}
