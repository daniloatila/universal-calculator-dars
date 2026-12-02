import { strict as assert } from 'node:assert';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
const require = createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {chromium,expect}=require('@playwright/test');
const [sha,artifact,out]=process.argv.slice(2);
if(!/^[a-f0-9]{40}$/.test(sha) || !/^sha256:[a-f0-9]{64}$/.test(artifact) || !out) throw new Error('Expected source SHA, artifact digest and evidence directory');
const url=new URL('https://daniloatila.github.io/universal-calculator-dars/candidate/');
const browser=await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL||undefined});
try {
  const context=await browser.newContext({locale:'en-US'});
  const requests=new Set(), others=new Set();
  context.on('request',r=>{
    const u=new URL(r.url());if(!['http:','https:'].includes(u.protocol))return;
    (u.origin===url.origin?requests:others).add(u.origin===url.origin?u.pathname:u.origin);
  });
  const page=await context.newPage();
  await page.goto(url+'?demo=finance',{timeout:40000});
  const source=await page.evaluate(async()=>{const r=await fetch('./source.json',{cache:'no-store'});if(!r.ok)throw Error(String(r.status));return r.json();});
  assert.equal(source.commit,sha);assert.equal(source.artifact_sha256,artifact);
  const menu=page.locator('nav.module-navigation select');
  await expect(menu).toHaveValue('automation-studio');
  await page.getByTestId('flow-run').click();
  await expect(page.getByTestId('flow-status')).toContainText(/completed/i,{timeout:30000});
  await mkdir(out,{recursive:true});
  await page.screenshot({path:resolve(out,'public-demo.png')});
  await menu.selectOption('standard');
  const input=page.getByRole('textbox',{name:'Expression',exact:true});
  await input.fill('21*2');await input.press('Enter');
  const result=page.getByTestId('result');
  await expect(result).toHaveText('42');
  await page.evaluate(async()=>{await navigator.serviceWorker.ready;});
  const sw=await page.evaluate(async()=>{const r=await fetch('./dars-worker.js');return Array.from(new Uint8Array(await r.arrayBuffer()));});
  const wasm=[...requests].filter(p=>p.endsWith('.wasm')).length;
  assert.deepEqual([...others],[]);
  const receipt={source:sha,url:url+'?demo=finance',origin:url.origin,artifact_sha256:artifact,
    observed_utc:new Date().toISOString(),browser:browser.version(),result:'21*2 = 42',
    synthetic_workflow:'completed',observed_distinct_wasm:wasm,external_origins:[...others],
    service_worker_sha256:createHash('sha256').update(Buffer.from(sw)).digest('hex')};
  await writeFile(resolve(out,'public-demo.json'),JSON.stringify(receipt,null,2)+'\n');
  console.log(JSON.stringify(receipt));
} finally {await browser.close();}
