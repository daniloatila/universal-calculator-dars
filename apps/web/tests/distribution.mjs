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
const artifacts = resolve(root, '../../artifacts/objective-07/web-tests');
await mkdir(artifacts, {recursive:true});
const temporary = await mkdtemp(resolve(artifacts, 'pwa-'));
const prior = resolve(temporary, 'previous');
const current = resolve(root, 'dist');
const mime = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.wasm':'application/wasm','.svg':'image/svg+xml','.webmanifest':'application/manifest+json','.png':'image/png'};
const hash = data => createHash('sha256').update(data).digest('hex');
const observed = new Map();
const results = [];
let use = prior;
let broken = false;
let browser;
let server;
async function test(label, fn) {
  const start = performance.now();
  await fn();
  results.push({ name:label, passed:true, elapsed_ms:Math.round(performance.now()-start) });
}
try {
  await build({root,logLevel:'error',build:{outDir:prior,emptyOutDir:false},plugins:[{
    name:'previous-distribution-test',
    transformIndexHtml(html){return html.replace('<head>', '<head><meta name="dars-test-previous" content="yes">');},
    transform(code,id) {
      if (id.endsWith('/tool-financial-worker.ts')) return code + '\nself.name;\n';
    },
  }]});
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
  const context=types[name]===chromium
    ? await chromium.launchPersistentContext(resolve(temporary,'isolated-profile'),{channel:['chrome','msedge'].includes(name)?name:undefined,locale:'en-US'})
    : await browser.newContext({locale:'en-US'});
  const external=new Set();
  if(process.env.DARS_DEBUG_PWA) await context.addInitScript(()=>{
    window.testEvents=[];
    navigator.serviceWorker.addEventListener('message',event=>window.testEvents.push([event.data?.type,event.source?.scriptURL]));
  });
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
  let installability;
  await test('Repository subpath, manifest, both PNG icons, offline shell and one initial Rust engine',async()=>{
    await page.goto(url);
    await page.waitForFunction(()=>Boolean(navigator.serviceWorker.controller));
    await calculate(page,'2+3','5');
    assert.equal(await page.locator('meta[name="dars-test-previous"]').count(),1);
    const coldPaths=[...observed].filter(([path])=>path.endsWith('.wasm'));
    assert.equal(coldPaths.length,1);
    initial={requests:[...observed.keys()].length,wasm:coldPaths.length,gzip_bytes_per_unique_resource:[...observed.values()].reduce((n,bytes)=>n+gzipSync(bytes).length,0)};
    const paths=await page.evaluate(async()=>{
      const manifestUrl=document.querySelector('link[rel=manifest]').href;
      const m=await (await fetch(manifestUrl)).json();
      const icons=await Promise.all(m.icons.map(async icon=>{
        const img=new Image();img.src=new URL(icon.src,manifestUrl);await img.decode();return [img.naturalWidth,img.naturalHeight];
      }));
      return {id:new URL(m.id,manifestUrl).pathname,scope:new URL(m.scope,manifestUrl).pathname,start:new URL(m.start_url,manifestUrl).pathname,icons,display:m.display};
    });
    assert.deepEqual(paths,{id:base,scope:base,start:base,icons:[[192,192],[512,512]],display:'standalone'});
    if (types[name]===chromium) {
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
    assert.equal(await sibling.locator('meta[name="dars-test-previous"]').count(),1);
  });
  await test('Coherent generation waits for all tabs and permits proof export',async()=>{
    broken=false;assert.equal(await update(page),'installed');
    if(process.env.DARS_DEBUG_PWA) console.log(await Promise.all([page,sibling].map(client=>client.evaluate(async()=>{
      const r=await navigator.serviceWorker.ready;
      return {controlled:navigator.serviceWorker.controller?.scriptURL,active:r.active?.state,waiting:r.waiting?.state,
        events:window.testEvents,relevant:document.querySelector('[data-testid="update-panel"]')?.textContent};
    }))));
    await expect(sibling.getByTestId('update-panel')).toContainText('Export open documents');
    await sibling.locator('details.standard-proof > summary').click();
    const dl=sibling.waitForEvent('download');
    await sibling.getByRole('button',{name:'Download JSON'}).click();
    const proof=JSON.parse(await readFile(await (await dl).path(),'utf8'));
    assert.equal(proof.result,'7');
    await page.close();
    await expect(sibling.getByTestId('result')).toHaveText('7');
    assert.equal(await sibling.evaluate(async()=>Boolean((await navigator.serviceWorker.ready).waiting)),true);
    await sibling.close();
  });
  await test('New generation opens offline and reuses visited financial workspace',async()=>{
    await context.setOffline(true);
    const next=await context.newPage();
    await next.goto(url);
    assert.equal(await next.locator('meta[name="dars-test-previous"]').count(),0);
    await calculate(next,'6*7','42');await selectFinance(next);
    assert.deepEqual([...external],[]);
    if(output) await next.screenshot({path:resolve(artifacts,name+'-offline.png')});
    await next.close(); await context.setOffline(false);
  });
  await context.close();
  const mobile=await browser.newContext({...devices[types[name]===webkit?'iPad (gen 7)':'Pixel 7'],isMobile:types[name]!==firefox,hasTouch:true,locale:'ar'});
  await test('Touch-sized viewport, Arabic RTL, synthetic calculation and resume',async()=>{
    const view=await mobile.newPage();await view.goto(url);
    await expect(view.locator('html')).toHaveAttribute('dir','rtl');
    // Use the physical keyboard-compatible input, then click a touch-sized Calculate button.
    await view.locator('input[name="expression"]').fill('8+4');
    await view.locator('.key-equals').click();
    await expect(view.getByTestId('result')).toHaveAttribute('data-canonical','12');
    await view.reload();await expect(view.locator('html')).toHaveAttribute('dir','rtl');
    if(output) await view.screenshot({path:resolve(artifacts,name+'-rtl.png')});
  });
  await mobile.close();
  const receipt={schema:1,browser:name,version:browser.version(),platform:process.platform,prior_worker_sha256:hash(await readFile(resolve(prior,'dars-worker.js'))),
    worker_sha256:hash(await readFile(resolve(current,'dars-worker.js'))),synthetic_prior:true,initial,installability,external_origins:[...external],results};
  if(output){await mkdir(resolve(output,'..'),{recursive:true});await writeFile(output,JSON.stringify(receipt,null,2)+'\n');}
  console.log(JSON.stringify(receipt));
}finally{
  await browser?.close();
  if(server)await new Promise(done=>server.close(done));
  if(relative(artifacts,temporary).startsWith('pwa-')&&!relative(artifacts,temporary).includes(sep))await rm(temporary,{recursive:true,force:true});
}
