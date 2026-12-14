// Measure renderer work during real keystrokes, outside assertion polling.
// Accept a second production build for counterbalanced comparisons.
import { chromium, expect } from '@playwright/test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { extname, relative, resolve, isAbsolute } from 'node:path';
import { gzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { once } from 'node:events';

const [output, ...builds] = process.argv.slice(2);
assert(output && [1,2].includes(builds.length));
const types = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.wasm':'application/wasm',
  '.svg':'image/svg+xml','.png':'image/png','.webmanifest':'application/manifest+json'};
const browser = await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL || 'chrome'});
const samples = [];
async function run(index, iteration) {
  const root = resolve(builds[index]);
  const transfers = [];
  const server = createServer(async (req,res)=>{
    try {
      const path = new URL(req.url,'http://localhost').pathname;
      const local = resolve(root, path==='/'?'index.html':path.slice(1));
      const key = relative(root,local);
      if (key.startsWith('..') || isAbsolute(key) || !types[extname(local)]) throw Error();
      const raw = await readFile(local);
      const body = gzipSync(raw,{level:6});
      transfers.push({resource:key.replaceAll('\\','/'),bytes:raw.length,gzip:body.length,
        sha256:createHash('sha256').update(raw).digest('hex')});
      res.writeHead(200,{'Content-Type':types[extname(local)],'Content-Encoding':'gzip','Content-Length':body.length});
      res.end(body);
    } catch { res.writeHead(404);res.end(); }
  }).listen(0,'127.0.0.1');
  await once(server,'listening');
  const origin = 'http://127.0.0.1:'+server.address().port;
  const ctx = await browser.newContext({locale:'en-US',serviceWorkers:'block'});
  try {
    const external=[];
    await ctx.route('**/*',r=>{
      if (new URL(r.request().url()).origin===origin) return r.continue();
      external.push(r.request().url());return r.abort();
    });
    const page = await ctx.newPage();
    const client=await ctx.newCDPSession(page);
    await client.send('Performance.enable');
    await page.goto(origin);
    const input=page.getByRole('textbox',{name:'Expression',exact:true});
    const history=page.locator('.history-entry');
    const metrics=async()=>Object.fromEntries((await client.send('Performance.getMetrics')).metrics.map(m=>[m.name,m.value]));
    async function type() {
      await input.fill('');
      const a=await metrics();
      await page.keyboard.type('1234567890+'.repeat(12));
      const b=await metrics();
      await expect(input).toHaveValue('1234567890+'.repeat(12));
      return Object.fromEntries(['ScriptDuration','TaskDuration','LayoutDuration','RecalcStyleDuration'].map(name=>[name,Math.round((b[name]-a[name])*1e6)/1000]));
    }
    await expect(input).toBeVisible();
    await type();
    const empty=await type();
    let initial;
    for(let i=1;i<=32;i++){
      await input.fill(i+'+1');await input.press('Enter');
      await expect(page.getByTestId('result')).toHaveText(String(i+1));
      if(i===1){
        await page.waitForLoadState('networkidle');
        initial=transfers.slice();
        assert.equal(page.workers().length,1);
        assert.equal(initial.filter(x=>x.resource.endsWith('.wasm')).length,1);
      }
    }
    await expect(history).toHaveCount(32);
    const full=await type();
    await history.last().press('Enter');
    await expect(input).toHaveValue('1+1');
    await history.first().locator('bdi').first().click();
    await expect(input).toHaveValue('32+1');
    await expect(input).toBeFocused();
    assert.deepEqual(external,[]);
    const gzip=initial.reduce((n,t)=>n+t.gzip,0);
    assert(gzip<2_000_000);
    const result={index,iteration,empty,full,gzip,initial};
    samples.push(result);
    console.log(index,iteration,empty.ScriptDuration,full.ScriptDuration,gzip);
  } finally {await ctx.close();server.close();}
}
try {
  for(let i=0;i<(builds.length===1?1:6);i++)for(const index of (i%2?[...builds.keys()].reverse():builds.keys()))await run(index,i);
  await writeFile(output,JSON.stringify({browser:browser.version(),method:'Isolated Chromium contexts, no service worker. HTTP gzip level 6 bodies to first Standard result, including duplicate transfers. Renderer CDP milliseconds for 132 keyboard characters with empty and 32-result history. Warm-up before each pair. Keyboard and nested click recalls checked.',samples},null,2)+'\n');
} finally {await browser.close();}
