import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { extname } from 'node:path';

const require = createRequire(new URL('../apps/web/package.json',import.meta.url));
const { chromium } = require('@playwright/test');
const root = new URL('../artifacts/objective-07/sdk/package/',import.meta.url);
const mime = {'.js':'text/javascript','.wasm':'application/wasm'};
const server = createServer(async (req,res) => {
  if (req.url === '/host/') {res.setHeader('Content-Type','text/html');res.end('<!doctype html><title>SDK check</title>');return;}
  if (!/^\/host\/sdk\/(?:index\.js|assets\/[\w.-]+)$/u.test(req.url)) {res.writeHead(404).end();return;}
  try {
    res.setHeader('Content-Type',mime[extname(req.url)] || 'application/octet-stream');
    res.end(await readFile(new URL(req.url.slice('/host/sdk/'.length),root)));
  } catch {res.writeHead(404).end();}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
try {
  browser=await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL || undefined});
  const page=await browser.newPage();
  const origin='http://127.0.0.1:'+server.address().port;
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
  console.log(JSON.stringify({...receipt,browser:browser.version(),initialWasm:0,loadedWasm:wasm.size,externalRequests:0}));
} finally {await browser?.close();await new Promise(resolve=>server.close(resolve));}
