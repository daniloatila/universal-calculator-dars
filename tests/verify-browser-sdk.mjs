import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const require = createRequire(new URL('../apps/web/package.json',import.meta.url));
const { chromium, expect } = require('@playwright/test');
const vite = await import(pathToFileURL(require.resolve('vite')).href);
const stage = fileURLToPath(new URL('../artifacts/objective-07/sdk/package/',import.meta.url));
const temporary = await mkdtemp(resolve(stage,'../consumer-'));
const root = pathToFileURL(join(temporary,'node_modules','@dars-calculator','sdk') + sep);
function npm(args,cwd) {
  const windows = process.platform === 'win32';
  const cli = join(dirname(process.execPath),'node_modules','npm','bin','npm-cli.js');
  return execFileSync(windows ? process.execPath : 'npm',windows ? [cli,...args] : args,{cwd,encoding:'utf8'});
}
function listen(server) {
  return new Promise(done => server.listen(0,'127.0.0.1',done));
}
const originOf = server => 'http://127.0.0.1:' + server.address().port;
const mime = {'.js':'text/javascript','.wasm':'application/wasm'};
const server = createServer(async (req,res) => {
  if (req.url === '/host/') {res.setHeader('Content-Type','text/html');res.end('<!doctype html><title>SDK check</title>');return;}
  if (!/^\/host\/sdk\/(?:index\.js|assets\/[\w.-]+)$/u.test(req.url)) {res.writeHead(404).end();return;}
  try {
    res.setHeader('Content-Type',mime[extname(req.url)] || 'application/octet-stream');
    res.end(await readFile(new URL(req.url.slice('/host/sdk/'.length),root)));
  } catch {res.writeHead(404).end();}
});
let browser;
let dev, preview;
try {
  const archiveName = JSON.parse(npm(['pack','--offline','--ignore-scripts','--json','--pack-destination',temporary],stage))[0].filename;
  const tarball = join(temporary,archiveName);
  const packageSha256 = createHash('sha256').update(await readFile(tarball)).digest('hex');
  await writeFile(join(temporary,'package.json'), JSON.stringify({name:'sdk-consumer-check',private:true,type:'module'}));
  npm(['install','--offline','--ignore-scripts','--no-audit','--no-fund',tarball],temporary);
  await listen(server);
  browser=await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL || undefined});
  const page=await browser.newPage();
  const origin=originOf(server);
  const wasm=new Set(), external=[];
  page.on('request',req=>{if(req.url().endsWith('.wasm'))wasm.add(req.url());if(!req.url().startsWith(origin+'/'))external.push(req.url());});
  await page.goto(origin+'/host/');
  await page.evaluate(async()=>{window.sdk=await import('./sdk/index.js');});
  assert.equal(wasm.size,0);
  const receipt=await page.evaluate(async()=>{
    const { openSession,listCapabilities,parseCalculationProofFile,serializeCalculationProof }=window.sdk;
    const session=openSession();
    try {
      const exact=await session.evaluate('9007199254740993+1/3');
      const replayed=parseCalculationProofFile(serializeCalculationProof(exact));
      const abort=new AbortController();
      const pending=session.evaluate('3^23',abort.signal).catch(e=>e.code);
      abort.abort();
      const cancelled=await pending;
      const money=await session.execute({schema:1,module:'financial',operation:'compound_interest',
        input:JSON.stringify({principal:'10000',rate:'0.01',periods:12}),options:{}});
      const table=await session.dataset(new Blob(['a\n123\n']),{format:'csv'},4*1024*1024);
      const error=await session.evaluate('4/0').catch(e=>e.code);
      return {version:window.sdk.version,operations:listCapabilities().length,exact:replayed.result,
        money:money.result,rows:table.page.total,cancelled,error,recovered:(await session.evaluate('12+1')).result};
    } finally {session.close();}
  });
  assert.equal(receipt.exact,'27021597764222980/3');assert.equal(receipt.recovered,'13');
  assert.equal(receipt.cancelled,'cancelled');assert.equal(receipt.error,'division_by_zero');
  assert.equal(receipt.rows,1);assert.ok(receipt.money.includes('11268'));assert.equal(wasm.size,3);assert.deepEqual(external,[]);
  // The same runtime must work inside an independent native application without DARS update IPC.
  const host = await browser.newContext();
  await host.addInitScript(() => {
    window.updaterCalls = 0;
    window.__TAURI_INTERNALS__ = {invoke:async() => { window.updaterCalls++; }};
  });
  await host.route('https://tauri.localhost/**',async route => {
    const path = new URL(route.request().url()).pathname;
    const local = await fetch(origin + path);
    await route.fulfill({status:local.status,contentType:local.headers.get('content-type') || 'text/plain',
      body:Buffer.from(await local.arrayBuffer())});
  });
  const embedded = await host.newPage();
  await embedded.goto('https://tauri.localhost/host/');
  const hosted = await embedded.evaluate(async() => {
    const session = (await import('./sdk/index.js')).openSession();
    try { return {value:(await session.evaluate('15/2')).result,updaterCalls:window.updaterCalls}; }
    finally { session.close(); }
  });
  assert.deepEqual(hosted,{value:'15/2',updaterCalls:0});
  await host.close();

  const applicationBase = '/nested/demo/';
  await writeFile(join(temporary,'vite.config.mjs'),
    "import {darsSdk} from '@dars-calculator/sdk/vite';\nexport default {plugins:[darsSdk()]};\n");
  await writeFile(join(temporary,'index.html'),
    '<!doctype html><meta charset=utf-8><output></output><script type="module" src="./main.js"></script>');
  await writeFile(join(temporary,'main.js'),`
    import {openSession, parseCalculationProofFile, serializeCalculationProof} from '@dars-calculator/sdk';
    const session = openSession();
    try {
      const proof = await session.evaluate('9007199254740993+1/3');
      document.querySelector('output').textContent = parseCalculationProofFile(serializeCalculationProof(proof)).result;
    } catch (error) { document.querySelector('output').textContent = error.code || error.message; }
    finally { session.close(); }
  `);
  async function checkConsumer(url) {
    const context = await browser.newContext();
    const addresses = [], errors = [];
    try {
      context.on('request',req => addresses.push(req.url()));
      const view = await context.newPage();
      view.on('pageerror',error => errors.push(error.message));
      await view.goto(url);
      await expect(view.locator('output')).toHaveText(receipt.exact);
      const assets = addresses.map(address => new URL(address));
      assert(assets.every(asset => asset.origin === new URL(url).origin));
      assert.deepEqual(errors,[]);
      const engines = assets.filter(asset => asset.pathname.endsWith('.wasm'));
      assert.equal(engines.length,1);
      assert(engines[0].pathname.startsWith(applicationBase + 'dars-sdk-0.9.1/assets/'));
      return {result:receipt.exact,wasm:engines.length,externalRequests:0};
    } finally { await context.close(); }
  }
  const viteOptions = {root:temporary,logLevel:'silent'};
  dev = await vite.createServer({...viteOptions,base:applicationBase,server:{host:'127.0.0.1',port:0,hmr:false}});
  await dev.listen();
  const development = await checkConsumer(originOf(dev.httpServer) + applicationBase);
  await dev.close(); dev=undefined;
  await vite.build({...viteOptions,base:'./'});
  preview = await vite.preview({...viteOptions,base:applicationBase,preview:{host:'127.0.0.1',port:0}});
  const production = await checkConsumer(originOf(preview.httpServer) + applicationBase);
  const inventory = JSON.parse(await readFile(new URL('runtime-assets.json',root),'utf8'));
  for (const entry of inventory.files) {
    const emitted = await readFile(join(temporary,'dist','dars-sdk-0.9.1',entry.path));
    assert.equal(createHash('sha256').update(emitted).digest('hex'),entry.sha256);
  }
  const engines = inventory.files.filter(f => f.path.endsWith('.wasm'));
  assert.equal(engines.length,22);
  // Corrupt only this test's isolated local install.
  await writeFile(new URL(engines[0].path,root),'invalid fixture');
  await assert.rejects(vite.build({...viteOptions,base:'./'}),/integrity mismatch/);
  console.log(JSON.stringify({...receipt,browser:browser.version(),initialWasm:0,loadedWasm:wasm.size,externalRequests:0,
    packageSha256,offlineNpmInstall:true,independentNativeHost:hosted,vite:{version:vite.version,development,production,
    emittedAndVerifiedFiles:inventory.files.length,engines:engines.length,modifiedEngineRejected:true}}));
} finally {
  await dev?.close();
  await preview?.close();
  await browser?.close();
  if (server.listening) await new Promise(done => server.close(done));
  await rm(temporary,{recursive:true,force:true,maxRetries:5,retryDelay:100});
}
