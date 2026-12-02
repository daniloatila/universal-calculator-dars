import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readdir, readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

import {runDimensionalCases} from './verify-flow-dimensions-ui.mjs';

const [phase, folder, commit, output] = process.argv.slice(2);
assert(['before','after'].includes(phase) && folder && /^[0-9a-f]{40}$/.test(commit) && output,
  'Pass before|after, the production dist directory, the audited source SHA and the output file.');
const before = phase === 'before';
const previous = JSON.parse(await readFile(new URL('../evidence/objective-06/revision-01/browser.json',import.meta.url)));
const web = fileURLToPath(new URL('../apps/web/',import.meta.url));
const require = createRequire(join(web,'package.json'));
const {chromium} = require('@playwright/test');
const {preview} = await import(pathToFileURL(require.resolve('vite')).href);
const sha = value => createHash('sha256').update(value).digest('hex');
const dist = resolve(folder);
const assets = [];
async function inspect(dir, prefix='') {
  for (const entry of await readdir(dir,{withFileTypes:true})) {
    const path = prefix+entry.name;
    if (entry.isDirectory()) await inspect(join(dir,entry.name),path+'/');
    else assets.push({path,sha256:sha(await readFile(join(dir,entry.name)))});
  }
}
await inspect(dist);
assets.sort((a,b)=>a.path < b.path ? -1 : a.path > b.path ? 1 : 0);
const fingerprint = sha(JSON.stringify(assets));
if (before) {
  assert.equal(fingerprint,previous.asset_set_sha256);
  assert.equal(commit,previous.source_commit);
} else {
  assert.notEqual(fingerprint,previous.asset_set_sha256);
  assert.notEqual(commit,previous.source_commit);
}
const server=await preview({root:web,build:{outDir:dist},preview:{host:'127.0.0.1',port:0},logLevel:'error'});
let browser;
try {
  const channel = process.env.DARS_BROWSER_CHANNEL || 'chrome';
  browser = await chromium.launch({channel});
  const page = await browser.newPage({locale:'en-US'});
  const origin = 'http://127.0.0.1:'+server.httpServer.address().port;
  let externalRequests=0;
  await page.route('**/*',route=>{
    if (new URL(route.request().url()).origin===origin) return route.continue();
    externalRequests++;
    return route.abort();
  });
  await page.goto(origin);
  await page.locator('nav.module-navigation select').selectOption('automation-studio');
  const records=await runDimensionalCases(page,before);
  const history={};
  if (!before) {
    const baseline=JSON.parse(await readFile(join(dirname(resolve(output)),'dimensions-before.json')));
    assert.equal(baseline.source_commit,previous.source_commit);
    assert.equal(baseline.asset_set_sha256,previous.asset_set_sha256);
    for (const name of ['incorrect_square','incorrect_reciprocal']) {
      const old=baseline.cases[name];
      const saved=Buffer.from(JSON.stringify(old.proof));
      assert.equal(sha(saved),old.export_sha256);
      await page.locator('[data-testid="automation-studio"] input[type=file]').first().setInputFiles({
        name:'original-v2.proof.json',mimeType:'application/json',buffer:saved});
      await page.getByTestId('flow-migrate').waitFor();
      assert.equal(await page.getByTestId('flow-run').isEnabled(),false);
      const summary=page.getByText('Historical outputs',{exact:true});
      await summary.click();
      const original=JSON.parse(await page.locator('[data-testid="automation-studio"] details pre').innerText());
      assert.deepEqual(original,old.proof.outputs);
      await page.getByTestId('flow-migrate').click();
      await page.getByTestId('flow-run').click();
      await page.getByTestId('flow-results').waitFor();
      assert.equal((await page.getByTestId('flow-status').innerText()).trim(),'Failed unit');
      history[name]={original_export_sha256:old.export_sha256,historical_outputs:original,run_disabled_until_copy:true,after_explicit_migration:'unit'};
    }
  }
  assert.equal(externalRequests,0);
  await mkdir(dirname(resolve(output)),{recursive:true});
  await writeFile(output,JSON.stringify({source_commit:commit,phase,asset_set_sha256:fingerprint,
    assets:assets.length,browser:{channel,version:browser.version()},external_requests:externalRequests,cases:records,historical_imports:history},null,2)+'\n');
  console.log(phase, fingerprint, Object.fromEntries(Object.entries(records).map(([key,v])=>[key,v.status_message])));
} finally {
  await browser?.close();
  await new Promise((resolve,reject)=>server.httpServer.close(error=>error?reject(error):resolve()));
}
