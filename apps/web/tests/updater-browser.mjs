import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile, readdir, mkdir, writeFile } from 'node:fs/promises';
import { dirname, extname, resolve } from 'node:path';
import { createInterface } from 'node:readline';
import { chromium, expect } from '@playwright/test';

// The only replaced boundary is invocation of Tauri. The isolated Rust test process
// runs the actual updater against a loopback HTTP server, real signatures and disk.
const [stage, distPath, testBinary, out] = process.argv.slice(2);
assert(['before', 'after', 'periodic'].includes(stage) && distPath && testBinary && out,
  'node tests/updater-browser.mjs before|after|periodic WEB_DIST RUST_TEST_BINARY RECEIPT');
const dist = resolve(distPath);
const origin = 'https://tauri.localhost';
const assetTypes = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.wasm':'application/wasm','.svg':'image/svg+xml','.png':'image/png','.webmanifest':'application/manifest+json'};
const paths = (await readdir(dist, { recursive: true, withFileTypes:true })).filter(x=>x.isFile())
  .map(x=>resolve(x.parentPath,x.name).slice(dist.length+1).replaceAll('\\','/')).sort((a,b)=>a.toLowerCase()<b.toLowerCase()?-1:a.toLowerCase()>b.toLowerCase()?1:0);
const runtime = createHash('sha256');
for (const path of paths.filter(x=>x!=='source.json')) {
  runtime.update(path+'\0').update(createHash('sha256').update(await readFile(resolve(dist,path))).digest());
}
const digest = runtime.digest('hex');
if (stage==='before') assert.equal(digest,'fd3ecfbee8ea2469c13be25ab8389c5fbb54b8ff7956c1b132be3b6a784cfe01');
const browser = await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL || undefined});
const child = spawn(resolve(testBinary), ['--ignored','--exact','updater::tests::browser_bridge::browser_updater_bridge','--nocapture'], {
  stdio:['pipe','pipe','inherit'], windowsHide:true,
  env:{...process.env,DARS_BROWSER_INSTALLED:stage==='before'?'0.9.0':'1.0.0'},
});
const lines = createInterface({input:child.stdout})[Symbol.asyncIterator]();
async function receive(){
  for (;;) {
    const {value,done}=await lines.next();
    assert(!done,'Rust fixture stopped unexpectedly');
    const at=value.indexOf('DARS_JSON ');
    if(at>=0)return JSON.parse(value.slice(at+10));
  }
}
let queue = Promise.resolve();
function call(payload) {
  const response=queue.then(async()=>{
    child.stdin.write(JSON.stringify(payload)+'\n');
    return receive();
  });
  queue=response.catch(()=>{});
  return response;
}
const exited = new Promise(resolve=>child.once('exit',(code,signal)=>resolve({code,signal})));
const deadline = setTimeout(()=>child.kill(),90000);
try {
  const fixture = await receive();
  assert(fixture.ready);
  const log=[];
  const ctx = await browser.newContext({locale:'en-US',acceptDownloads:true});
  const unexpected=[];
  await ctx.route('**/*',route=>{
    const url=new URL(route.request().url());
    if(url.origin!==origin){unexpected.push(url.origin);return route.abort();}
    const path=url.pathname.slice(1)||'index.html';
    if(!paths.includes(path))return route.fulfill({status:404});
    return route.fulfill({path:resolve(dist,path),contentType:assetTypes[extname(path)]});
  });
  const pages = new Map();
  await ctx.exposeBinding('reviewUpdater',async({page},args)=>{
    const instance=pages.get(page);
    assert(instance);
    assert(Object.keys(args).every(k=>['action','offline','permit'].includes(k)));
    const reply=await call({instance,...args});
    log.push({instance,action:args.action,offline:args.offline,state:reply.state,blocked:reply.blocked,reason:reply.reason});
    return reply;
  });
  await ctx.addInitScript(()=>{
    window.__TAURI_INTERNALS__={invoke(command,args){return command==='dars_update'?window.reviewUpdater(args):Promise.resolve(null);}};
    // Hold only delivery of a completed real WASM response while its Standard
    // calculation is still admitted. The test never fabricates the math result.
    window.Worker=class extends Worker {
      constructor(...args){
        super(...args);
        this.addEventListener('message',event=>{
          if(!window.holdNextResult || event.data?.type!=='result')return;
          window.holdNextResult=false;
          event.stopImmediatePropagation();
          window.releaseResult=()=>this.dispatchEvent(new MessageEvent('message',{data:event.data}));
        });
      }
    };
  });
  async function open(){
    const page=await ctx.newPage();
    pages.set(page,pages.size+1);
    await page.clock.install();
    await page.goto(origin);
    await page.getByRole('textbox',{name:'Expression',exact:true}).waitFor();
    await expect.poll(()=>log.some(x=>x.instance===pages.get(page)&&x.action==='status')).toBe(true);
    return page;
  }
  if(stage==='periodic')await call({action:'published',value:false});
  const page=await open();
  const input=page.getByRole('textbox',{name:'Expression',exact:true});
  await input.fill('6*7');await input.press('Enter');
  await expect(page.getByTestId('result')).toHaveText('42');
  await page.locator('details.operations > summary').click();
  const offline=page.getByRole('checkbox',{name:'Offline mode',exact:true});
  await expect(offline).toBeChecked();
  assert.deepEqual(await call({action:'requests'}),[]);
  const other=stage==='before'?null:await open();
  if(other)await other.getByRole('textbox',{name:'Expression',exact:true}).fill('12345+');
  if(stage==='after'){
    await ctx.setOffline(true);
    await page.evaluate(()=>{window.holdNextResult=true;});
    await input.fill('7*6');await input.press('Enter');
    await page.waitForFunction(()=>Boolean(window.releaseResult));
  }
  await offline.uncheck();
  await expect(offline).not.toBeChecked();
  const panel=page.getByTestId('update-panel');
  if(stage==='after'){
    assert.equal(await page.evaluate(()=>navigator.onLine),false);
    assert.deepEqual(await call({action:'requests'}),[]);
    await ctx.setOffline(false);
  }
  if(stage==='before'){
    await page.clock.fastForward('06:01:00');
    await page.evaluate(()=>{window.dispatchEvent(new Event('online'));window.dispatchEvent(new Event('focus'));});
    assert.deepEqual(log.map(e=>e.action),['status']);
    assert.deepEqual(await call({action:'requests'}),[]);
    await expect(panel).not.toContainText('Verified update required');
    // Positive control after freezing the observation, through a separate native identity.
    const positive=await call({instance:999,action:'check',offline:false});
    assert(positive.blocked);
  } else {
    if(stage==='periodic'){
      await expect.poll(()=>log.filter(x=>x.action==='check').length).toBe(1);
      assert.equal((await call({action:'requests'})).length,1);
      await call({action:'published',value:true});
      await page.clock.fastForward('06:01:00');
    }
    await expect(panel).toContainText('Verified update required');
    if(stage==='after'){
      await expect(panel).toContainText('Your current calculation can finish');
      await page.evaluate(()=>window.releaseResult());
      await expect(page.getByTestId('result')).toHaveText('42');
    }
    await other.clock.fastForward(31000);
    await expect(other.getByTestId('update-panel')).toContainText(/(Verified update required|New calculations paused)/i);
    await expect(other.getByRole('textbox',{name:'Expression',exact:true})).toHaveValue('12345+');
    if(stage==='periodic'){
      await call({action:'outage',value:true});
      await page.clock.fastForward('06:01:00');
      const checks=()=>log.filter(entry=>entry.action==='check');
      await expect.poll(()=>checks().length).toBe(3);
      assert.equal(checks()[2].reason,'network');
      assert(checks()[2].blocked);
      await call({action:'outage',value:false});
      // The real Rust transport uses a monotonic cooldown independent of browser time.
      await new Promise(resolve=>setTimeout(resolve,10500));
      assert.equal(checks().length,3);
      await page.clock.fastForward(60001);
      await expect.poll(()=>checks().length).toBe(4);
      assert(checks()[3].blocked);
      assert.equal(checks()[3].reason,null);
    }
    await offline.check();
    await expect.poll(()=>log.some(x=>x.action==='setMode'&&x.offline)).toBe(true);
    await page.locator('details.operations > summary').click();
    await input.press('Enter');
    await expect(page.locator('#feedback')).toContainText('Export any open documents');
    await expect(page.getByTestId('result')).toHaveText('42');
    await page.locator('details.standard-proof > summary').click();
    const download = page.waitForEvent('download');
    await page.getByRole('button',{name:'Download JSON'}).click();
    assert.equal(JSON.parse(await readFile(await (await download).path(),'utf8')).result,'42');
    pages.set(page,3); // new native manager opening the same authenticated disk state
    await page.reload();
    await expect(page.getByTestId('update-panel')).toContainText(/(Verified update required|New calculations paused)/i);
    assert(log.filter(x=>x.action==='check').every(x=>!x.offline));
    assert(log.every(x=>x.action!=='install'));
    await call({action:'recover'});
    await page.locator('details.operations > summary').click();
    await offline.uncheck();
    await expect.poll(()=>log.some(x=>x.instance===3&&x.action==='check'&&!x.blocked)).toBe(true);
    await other.clock.fastForward(31000);
    await expect(other.getByTestId('update-panel')).toHaveCount(0);
    const recoveredInput=other.getByRole('textbox',{name:'Expression',exact:true});
    await recoveredInput.fill('20+1');await recoveredInput.press('Enter');
    await expect(other.getByTestId('result')).toHaveText('21');
  }
  const requests=await call({action:'requests'});
  assert.equal(requests.length,stage==='before'?2:stage==='after'?3:6);
  assert(requests.every(x=>x.startsWith('GET ')&&!/authorization:|cookie:|referer:|6\*7/i.test(x)));
  assert.deepEqual(unexpected,[]);
  const receipt={stage,browser:browser.version(),runtime_sha256:digest,
    method:'Chromium, exact frontend assets and real Rust updater. Test-only stdio substitutes for Tauri IPC. Ephemeral Ed25519 delegation, loopback HTTP, temporary journal. No installer execution.',
    artifact:process.env.DARS_BROWSER_REVIEW_ASSET?'supplied review package':'inert signed fixture',fixture,
    initial_offline_requests:0,manual_update_clicks:0,automatic_discovery:stage!=='before',
    clock:stage==='after'?'immediate on restored connectivity after consent':'6h01m virtual browser time',actions:log,
    ...(stage==='periodic'?{blocked_http_503_retry_ms:60000,retained_floor:true}:{}),
    requests:requests.map(x=>x.split('\r\n')[0]),
    ...(stage==='before'?{requests_before_positive_control:0,positive_control_blocked:true}:{proof_export:'42',
      admitted_worker_result_delivered_after_block:stage==='after',draft_preserved:'12345+',
      second_offline_instance_observed_block:true,reopened_offline_blocked:true,higher_epoch_recovery_result:'21'}),
    external_origins:unexpected};
  await mkdir(dirname(resolve(out)),{recursive:true});
  await writeFile(resolve(out),JSON.stringify(receipt,null,2)+'\n');
  console.log(JSON.stringify({stage,automatic:receipt.automatic_discovery,requests:requests.length,digest}));
} finally {
  clearTimeout(deadline);
  await browser.close();
  if(child.exitCode===null&&child.signalCode===null)child.stdin.end(JSON.stringify({action:'stop'})+'\n');
  const kill=setTimeout(()=>child.kill(),3000);
  const result=await exited;
  clearTimeout(kill);
  assert.equal(result.code,0);
}
