import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { mkdir, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { extname, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { performance } from 'node:perf_hooks';
import { chromium, expect, firefox, webkit, devices } from '@playwright/test';
import { build } from 'vite';

const root = fileURLToPath(new URL('../', import.meta.url));
const output = process.argv[3] && resolve(process.argv[3]);
const name = process.argv[2] || 'chromium';
const types = { chrome:chromium, msedge:chromium, chromium, firefox, webkit };
assert(Object.hasOwn(types, name));
const base = '/universal-calculator-dars/candidate/';
const artifacts = resolve(root, '../../artifacts/objective-08/web-tests');
await mkdir(artifacts, {recursive:true});
const temporary = await mkdtemp(resolve(artifacts, 'pwa-'));
const publishedPrior = process.env.DARS_WEB_PREVIOUS_DIST;
const prior = publishedPrior ? resolve(publishedPrior) : resolve(temporary, 'previous');
const current = resolve(root, process.env.DARS_WEB_DIST || 'dist');
const mime = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.wasm':'application/wasm','.svg':'image/svg+xml','.webmanifest':'application/manifest+json','.png':'image/png'};
const hash = data => createHash('sha256').update(data).digest('hex');
const observed = new Map();
const results = [];
let use = prior;
let broken = false;
let browser;
let persistent;
let server;
async function test(label, fn) {
  const start = performance.now();
  await fn();
  results.push({ name:label, passed:true, elapsed_ms:Math.round(performance.now()-start) });
}
try {
  if (!publishedPrior) await build({root,logLevel:'error',build:{outDir:prior,emptyOutDir:false},plugins:[{
    name:'previous-distribution-test',
    transformIndexHtml(html){return html.replace('<head>', '<head><meta name="dars-test-previous" content="yes">');},
    transform(code,id) {
      if (id.endsWith('/tool-financial-worker.ts')) return code + '\nself.name;\n';
    },
  }]});
  let priorScript;
  if (publishedPrior) {
    const baseline = JSON.parse(await readFile(resolve(prior,'source.json'),'utf8'));
    assert.equal(baseline.commit,'e7088da8af732d4da2050efe400095dc8ac9127c');
    const html = await readFile(resolve(prior,'index.html'),'utf8');
    priorScript = html.match(/<script type="module"[^>]* src="(\.\/assets\/index-[\w-]+\.js)"/u)?.[1];
    assert(priorScript && !(await readFile(resolve(current,'index.html'),'utf8')).includes(priorScript));
  }
  const previousMarker = publishedPrior ? `script[type="module"][src="${priorScript}"]` : 'meta[name="dars-test-previous"]';
  const allowed = new Set(['index.html', ...await readdir(current),
    ...(await readdir(resolve(current,'assets'))).map(f=>'assets/'+f),
    ...(await readdir(resolve(prior,'assets'))).map(f=>'assets/'+f)]);
  server = createServer(async (req,res)=>{
    try {
      const path = new URL(req.url,'http://localhost').pathname;
      const key = path.slice(base.length) || 'index.html';
      if (!path.startsWith(base) || !allowed.has(key)) { res.writeHead(404).end(); return; }
      const bytes = await readFile(resolve(use,key));
      if (!observed.has(key)) observed.set(key, bytes);
      res.setHeader('Cache-Control','no-store');
      res.setHeader('Content-Type', mime[extname(key)] || 'application/octet-stream');
      res.end(broken && key==='index.html' ? Buffer.from('<html>partial deployment</html>') :
        broken && key==='dars-worker.js' ? Buffer.concat([bytes,Buffer.from('\n// incomplete rollout fixture')]) : bytes);
    } catch {res.writeHead(404).end();}
  });
  await new Promise(done=>server.listen(0,'127.0.0.1',done));
  const origin='http://127.0.0.1:'+server.address().port;
  const url=origin+base;
  browser=await types[name].launch(['chrome','msedge'].includes(name) ? {channel:name} : {});
  const context=['chrome','msedge'].includes(name)
    ? persistent = await chromium.launchPersistentContext(resolve(temporary,'isolated-profile'),{channel:name,locale:'en-US'})
    : await browser.newContext({locale:'en-US'});
  const external=new Set();
  context.on('request',request=>{if (/^https?:/.test(request.url()) && new URL(request.url()).origin!==origin) external.add(new URL(request.url()).origin);});
  const page=await context.newPage();
  async function calculate(view,expr,expected) {
    const input=view.getByRole('textbox',{name:'Expression',exact:true});
    await input.fill(expr);
    await expect(view.getByRole('button',{name:'Calculate',exact:true})).toBeEnabled();
    await input.press('Enter');
    await expect(view.getByTestId('result')).toHaveText(expected);
  }
  async function selectFinance(view) {
    await view.getByRole('combobox',{name:'Module',exact:true}).selectOption('financial');
    await view.getByTestId('finance-operation').selectOption('irr');
    await view.getByRole('button',{name:'Load example',exact:true}).click();
    await view.getByRole('button',{name:'Calculate',exact:true}).click();
    await expect(view.getByTestId('finance-result')).toContainText('0.1');
  }
  let initial;
  let currentCold;
  let installability;
  await test('Repository subpath, manifest, both PNG icons, offline shell and one initial Rust engine',async()=>{
    await page.goto(url);
    await page.waitForFunction(()=>Boolean(navigator.serviceWorker.controller));
    await calculate(page,'2+3','5');
    assert.equal(await page.locator(previousMarker).count(),1);
    const coldPaths=[...observed].filter(([path])=>path.endsWith('.wasm'));
    assert.equal(coldPaths.length,1);
    assert.equal([...observed.keys()].filter(path=>/^assets\/(?:tool-|science-|data-lab-|dars_tool_wasm|transfer-value)/.test(path)).length,0);
    initial={requests:[...observed.keys()].length,wasm:coldPaths.length,gzip_bytes_per_unique_resource:[...observed.values()].reduce((n,bytes)=>n+gzipSync(bytes).length,0)};
    const paths=await page.evaluate(async()=>{
      const manifestUrl=document.querySelector('link[rel=manifest]').href;
      const m=await (await fetch(manifestUrl)).json();
      const icons=await Promise.all(m.icons.map(async icon=>{
        const img=new Image();img.src=new URL(icon.src,manifestUrl);await img.decode();return [img.naturalWidth,img.naturalHeight];
      }));
      const start=new URL(m.start_url,manifestUrl);
      return {id:(m.id?new URL(m.id,start.origin):start).pathname,scope:new URL(m.scope,manifestUrl).pathname,start:start.pathname,icons,display:m.display};
    });
    assert.deepEqual(paths,{id:base,scope:base,start:base,icons:[[192,192],[512,512]],display:'standalone'});
    if (name==='chrome' || name==='msedge') {
      const cdp=await context.newCDPSession(page);
      const {installabilityErrors}=await cdp.send('Page.getInstallabilityErrors');
      assert.deepEqual(installabilityErrors,[]);
      installability={browser_check:'Page.getInstallabilityErrors',errors:[]};
    }
  });
  await test('Visited financial engine prepared for offline reuse',async()=>{
    await selectFinance(page);
    await page.waitForFunction(async()=>{
      const key=(await caches.keys()).find(k=>k.startsWith('dars-static:'));
      return (await (await caches.open(key)).keys()).some(req=>req.url.includes('dars_tool_wasm_bg-'));
    });
    await context.setOffline(true);
    assert((await page.reload())?.fromServiceWorker());
    await selectFinance(page);
    await context.setOffline(false);
  });
  const sibling=await context.newPage();await sibling.goto(url);
  await calculate(sibling,'42/6','7');
  async function update(view) {
    return view.evaluate(async()=>{
      const reg=await navigator.serviceWorker.ready;
      const completion=new Promise((done,reject)=>{
        const t=setTimeout(()=>reject(Error('No install lifecycle result')),20000);
        reg.addEventListener('updatefound',()=>{
          const worker=reg.installing;
          if (!worker) return;
          worker.addEventListener('statechange',()=>{
            if (['redundant','installed','activated'].includes(worker.state)){clearTimeout(t);done(worker.state);}
          });
        },{once:true});
      });
      await reg.update();
      return completion;
    });
  }
  await test('Incomplete release rejected; open document and both tabs stay on previous release',async()=>{
    use=current;broken=true;
    assert.equal(await update(page),'redundant');
    assert.equal(await page.evaluate(async()=>Boolean((await navigator.serviceWorker.ready).waiting)),false);
    await expect(sibling.getByTestId('result')).toHaveText('7');
    await expect(page.getByTestId('finance-result')).toContainText('0.1');
    assert.equal(await sibling.locator(previousMarker).count(),1);
  });
  async function assetPolicy(view,offline) {
    return view.evaluate(async value=>{
      const channel=new MessageChannel();
      const worker=(await navigator.serviceWorker.ready).active;
      return new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(new Error('No asset policy readback')),5000);
        channel.port1.onmessage=event=>{
          clearTimeout(timer);
          channel.port1.close();
          resolve(event.data.offline);
        };
        worker.postMessage({type:'dars-static-policy',offline:value},[channel.port2]);
      });
    },offline);
  }
  await test('Coherent generation waits for all tabs and permits proof export',async()=>{
    broken=false;assert.equal(await update(page),'installed');
    await expect(sibling.getByTestId('update-panel')).toContainText('Export open documents');
    await sibling.locator('details.standard-proof > summary').click();
    const dl=sibling.waitForEvent('download');
    await sibling.getByRole('button',{name:'Download JSON'}).click();
    const proof=JSON.parse(await readFile(await (await dl).path(),'utf8'));
    assert.equal(proof.result,'7');
    await page.close();
    await expect(sibling.getByTestId('result')).toHaveText('7');
    assert.equal(await sibling.evaluate(async()=>Boolean((await navigator.serviceWorker.ready).waiting)),true);
    // The old controller receives this decision after the replacement has finished installing.
    assert.equal(await assetPolicy(sibling,true),true);
    await sibling.close();
  });
  await test('New generation opens offline and reuses visited financial workspace',async()=>{
    await context.setOffline(true);
    const next=await context.newPage();
    await next.goto(url);
    assert.equal(await next.locator(previousMarker).count(),0);
    assert.equal(await assetPolicy(next),true,'The new worker must honor a later offline decision');
    await calculate(next,'6*7','42');await selectFinance(next);
    assert.equal(await assetPolicy(next,false),false);
    assert.deepEqual([...external],[]);
    if(output) await next.screenshot({path:resolve(artifacts,name+'-offline.png')});
    await next.close(); await context.setOffline(false);
  });
  await test('Synthetic financial demo opens for review and runs locally',async()=>{
    const demo=await context.newPage();
    await demo.goto(url+'?demo=finance');
    await expect(demo.getByTestId('automation-studio')).toBeVisible();
    await expect(demo.getByTestId('flow-results')).toHaveCount(0);
    await demo.getByTestId('flow-run').click();
    await expect(demo.getByTestId('flow-status')).toContainText('Flow completed');
    if(output){
      await demo.getByTestId('flow-results').evaluate(element=>element.scrollIntoView({block:'center'}));
      await demo.screenshot({path:resolve(artifacts,name+'-demo.png')});
    }
    await demo.close();
  });
  if (name==='chrome') await test('Install, launch and remove the PWA in the isolated Chrome profile',async()=>{
    const view=await context.newPage();await view.goto(url);
    const cdp=await context.browser().newBrowserCDPSession();
    await cdp.send('PWA.install',{manifestId:url,installUrlOrBundleUrl:url});
    try {
      await cdp.send('PWA.changeAppUserSettings',{manifestId:url,displayMode:'standalone'});
      await cdp.send('PWA.getOsAppState',{manifestId:url});
      const before=new Set(context.pages());
      const {targetId}=await cdp.send('PWA.launch',{manifestId:url});
      assert(targetId);
      const {windowId}=await cdp.send('Browser.getWindowForTarget',{targetId});
      let app;
      await expect.poll(async()=>{
        for(const candidate of context.pages()){
          if(before.has(candidate))continue;
          const session=await context.newCDPSession(candidate);
          try{
            const {targetInfo}=await session.send('Target.getTargetInfo');
            const window=await cdp.send('Browser.getWindowForTarget',{targetId:targetInfo.targetId});
            if(window.windowId===windowId){app=candidate;return true;}
          }finally{await session.detach();}
        }
        return false;
      }).toBe(true);
      await calculate(app,'10/2','5');
      installability={...installability,installed:true,launched_installed_target:true,
        reported_standalone_media:await app.evaluate(()=>matchMedia('(display-mode: standalone)').matches),calculation:'5'};
    }finally{await cdp.send('PWA.uninstall',{manifestId:url});}
    installability.uninstalled=true;
    await view.close();
  });
  await context.close();
  persistent=undefined;
  await test('Current production shell uses only its Standard engine on a cold English visit',async()=>{
    const fresh=await browser.newContext({locale:'en-US'});
    observed.clear();
    try{
      const view=await fresh.newPage();
      const start=performance.now();
      await view.goto(url);
      await view.waitForFunction(()=>Boolean(navigator.serviceWorker.controller));
      const controlled=performance.now();
      await calculate(view,'0.1+0.2','0.3');
      await view.waitForFunction(()=>navigator.serviceWorker.controller?.state==='activated');
      assert.equal(await view.evaluate(async()=>Boolean((await navigator.serviceWorker.ready).waiting)),false);
      await expect(view.getByTestId('update-panel')).toHaveCount(0);
      const keys=[...observed.keys()];
      assert.equal(keys.filter(path=>path.endsWith('.wasm')).length,1);
      assert.equal(keys.filter(path=>/^assets\/(?:tool-|science-|data-lab-|dars_tool_wasm|transfer-value)/.test(path)).length,0);
      currentCold={requests:keys.length,wasm:1,spurious_update_panel:false,gzip_bytes_per_unique_resource:[...observed.values()].reduce((n,bytes)=>n+gzipSync(bytes).length,0),
        navigation_to_control_ms:Math.round(controlled-start),control_to_tested_result_ms:Math.round(performance.now()-controlled)};
    }finally{await fresh.close();}
  });
  const mobile=await browser.newContext({...devices[types[name]===webkit?'iPad (gen 7)':'Pixel 7'],isMobile:types[name]!==firefox,hasTouch:true,locale:'ar'});
  await test('Touch input and Arabic RTL on a simulated mobile/tablet viewport',async()=>{
    const view=await mobile.newPage();await view.goto(url);
    await expect(view.locator('html')).toHaveAttribute('dir','rtl');
    // Use the physical keyboard-compatible input, then click a touch-sized Calculate button.
    await view.locator('input[name="expression"]').fill('8+4');
    await view.locator('.key-equals').tap();
    await expect(view.getByTestId('result')).toHaveAttribute('data-canonical','12');
    if(types[name]===chromium) {
      const cdp=await mobile.newCDPSession(view);
      await cdp.send('Page.setWebLifecycleState',{state:'frozen'});
      await cdp.send('Page.setWebLifecycleState',{state:'active'});
      await expect(view.getByTestId('result')).toHaveAttribute('data-canonical','12');
    }
    if(output) {
      await view.evaluate(()=>window.scrollTo(0,0));
      await view.screenshot({path:resolve(artifacts,name+'-rtl.png')});
    }
    await view.reload();await expect(view.locator('html')).toHaveAttribute('dir','rtl');
  });
  await mobile.close();
  const receipt={schema:1,browser:name,version:browser.version(),platform:process.platform,prior_worker_sha256:hash(await readFile(resolve(prior,'dars-worker.js'))),
    worker_sha256:hash(await readFile(resolve(current,'dars-worker.js'))),synthetic_prior:!publishedPrior,prior_cold:initial,current_cold:currentCold,installability,external_origins:[...external],results};
  if(output){await mkdir(resolve(output,'..'),{recursive:true});await writeFile(output,JSON.stringify(receipt,null,2)+'\n');}
  console.log(JSON.stringify(receipt));
}finally{
  await persistent?.close();
  await browser?.close();
  if(server)await new Promise(done=>server.close(done));
  if(relative(artifacts,temporary).startsWith('pwa-')&&!relative(artifacts,temporary).includes(sep))await rm(temporary,{recursive:true,force:true,maxRetries:5,retryDelay:200});
}
