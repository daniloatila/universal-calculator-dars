import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const [original,candidate,source,out]=process.argv.slice(2);
assert(original && candidate && /^[0-9a-f]{40}$/.test(source) && out,
  'Pass the two built dist directories, candidate source SHA and destination JSON.');
const web=fileURLToPath(new URL('../../../apps/web/',import.meta.url));
const require=createRequire(join(web,'package.json'));
const {chromium}=require('@playwright/test');
const {preview}=await import(pathToFileURL(require.resolve('vite')).href);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
async function fingerprint(root){
  const assets=[];
  async function walk(dir,prefix=''){
    for(const entry of await readdir(dir,{withFileTypes:true})){
      const path=prefix+entry.name;
      if(entry.isDirectory())await walk(join(dir,entry.name),path+'/');
      else assets.push({path,sha256:sha(await readFile(join(dir,entry.name)))});
    }
  }
  await walk(root);assets.sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  return {files:assets.length,asset_set_sha256:sha(JSON.stringify(assets))};
}
const versions=['0.6.0','0.6.1'],paths=[resolve(original),resolve(candidate)],bench={};
const observed=JSON.parse(await readFile(new URL('../integrated-audit/browser.json',import.meta.url)));
const browser=await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL||undefined,
  executablePath:process.env.DARS_CHROME_EXECUTABLE||undefined});
const servers=[],pages=[];
let outside=0;
const examples=['finance','business','statistics','science'];
function median(list){const a=[...list].sort((a,b)=>a-b);return a[Math.floor(a.length/2)];}
try{
  for(const [i,path] of paths.entries()){
    const identity=await fingerprint(path);
    if(i===0)assert.equal(identity.asset_set_sha256,observed.asset_set_sha256);
    else assert.notEqual(identity.asset_set_sha256,observed.asset_set_sha256);
    const version=versions[i];
    bench[version]={...identity,source_commit:i===0?observed.source_commit:source,flows:{}};
    const server=await preview({root:web,build:{outDir:path},preview:{host:'127.0.0.1',port:0},logLevel:'error'});
    servers.push(server);
    const base='http://127.0.0.1:'+server.httpServer.address().port;
    const page=await browser.newPage();pages.push(page);
    await page.route('**/*',route=>{
      if(new URL(route.request().url()).origin!==base){outside++;return route.abort();}
      return route.continue();
    });
    await page.goto(base);
    await page.locator('nav.module-navigation select').selectOption('automation-studio');
    for(const demo of examples)bench[version].flows[demo]={samples_ms:[],charged_bytes:[],proof_bytes:[]};
  }
  for(let round=0;round<=5;round++){
    for(const i of round%2===0?[0,1]:[1,0]){
      const page=pages[i],version=versions[i];
      for(const demo of examples){
        await page.getByTestId('flow-demo').selectOption(demo);
        await page.getByTestId('flow-example').click();
        await page.getByTestId('flow-run').click();
        await page.getByTestId('flow-results').waitFor();
        const pending=page.waitForEvent('download');
        await page.getByTestId('flow-proof').click();
        const bytes=await readFile(await (await pending).path());
        const r=JSON.parse(bytes);
        assert.equal(r.status,'verified',demo+' '+r.error);
        assert.equal(r.version,i===0?1:2);
        if(demo==='finance')assert.equal(r.outputs.scenario_a.amount_exact,'1126825030131969720661201/100000000000000000000');
        if(demo==='business')assert.equal(r.outputs.weighted_margin,'14/45');
        if(demo==='statistics')assert.equal(r.outputs.statistics.sum,'12');
        if(demo==='science')assert.equal(r.outputs.simulation.seed,'42');
        const series=bench[version].flows[demo];
        const digest=sha(JSON.stringify(r.outputs));
        if(round===0){
          series.output_sha256=digest;
          const comparable=structuredClone(r.outputs);
          // Both representations encode nonnegative integer histogram frequencies.
          if(demo==='statistics')comparable.distribution.series=comparable.distribution.series.map(value=>{
            assert(/^\d+$/.test(String(value)));
            return String(value);
          });
          series.comparable_output_sha256=sha(JSON.stringify(comparable));
        }
        else{
          assert.equal(digest,series.output_sha256);
          series.samples_ms.push(r.elapsedMs);
          series.charged_bytes.push(r.used.chargedBytes);
          series.proof_bytes.push(bytes.length);
        }
      }
    }
  }
  assert.equal(outside,0);
  for(const [i,version] of versions.entries()){
    assert.equal((await fingerprint(paths[i])).asset_set_sha256,bench[version].asset_set_sha256);
    for(const series of Object.values(bench[version].flows)){
      series.median_ms=median(series.samples_ms);
      series.median_charged_bytes=median(series.charged_bytes);
      series.median_proof_bytes=median(series.proof_bytes);
    }
  }
  for(const scenario of examples)assert.equal(bench['0.6.0'].flows[scenario].comparable_output_sha256,bench['0.6.1'].flows[scenario].comparable_output_sha256);
  await writeFile(out,JSON.stringify({
    method:'Two isolated production origins and browser contexts on the same Windows computer. One warm-up and five measured runs per flow and version; execution order alternated each round. Reports use in-run elapsed time. Each exported proof was read and its outputs verified.',
    limits:'Five samples per case. Cumulative charged bytes are an application accounting counter; v2 also charges annotations and expanded references. These bytes do not measure physical memory.',
    output_comparison:'Raw SHA-256 hashes retain JSON type differences. The comparable hash renders integer histogram frequencies as decimal strings for the statistics example. All other fields are compared as exported.',
    browser:browser.version(),browser_channel:process.env.DARS_BROWSER_CHANNEL||'chromium',external_requests:outside,versions:bench},null,2)+'\n');
  console.log('Four paired flow comparisons verified, five measured runs per case and version.');
}finally{
  await browser.close();
  for(const server of servers)await new Promise((resolve,reject)=>server.httpServer.close(err=>err?reject(err):resolve()));
}
