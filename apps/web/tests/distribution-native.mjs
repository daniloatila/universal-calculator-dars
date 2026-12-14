import { strict as assert } from 'node:assert';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { extname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium, expect } from '@playwright/test';

const root=fileURLToPath(new URL('../',import.meta.url));
const base='https://tauri.localhost';
const output=process.argv[2] && resolve(process.argv[2]);
const dist=resolve(root,process.env.DARS_WEB_DIST || 'dist');
const names=new Set(['index.html',...await readdir(dist),...(await readdir(resolve(dist,'assets'))).map(path=>'assets/'+path)]);
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.wasm':'application/wasm','.svg':'image/svg+xml','.webmanifest':'application/manifest+json','.png':'image/png'};
const b=await chromium.launch({channel:process.env.DARS_BROWSER_CHANNEL || undefined});
try {
 const ctx=await b.newContext({locale:'en-US'});
 const seen=[];
 await ctx.route('**/*',async route=>{
   const u=new URL(route.request().url());
   if (u.origin!==base) { seen.push(u.origin);return route.abort(); }
   const file=u.pathname.slice(1)||'index.html';
   if(!names.has(file))return route.fulfill({status:404});
   return route.fulfill({status:200,body:await readFile(resolve(dist,file)),contentType:mime[extname(file)]});
 });
 await ctx.addInitScript(()=>{
   const previous=sessionStorage.getItem('fixture-required')==='1';
   let required=previous;
   let launched=false;
   window.testCalls=[];
   window.__TAURI_INTERNALS__={
     async invoke(command,args) {
       if(command!=='dars_update')return null;
       window.testCalls.push({...args});
       if(location.search==='?optional=1'){
         if(args.action==='install')launched=true;
         const state=launched?(args.action==='install'?'restarting':window.fixtureRecovered?'recovery':'installing'):'available';
         return {state,blocked:false,installed:'0.9.0',version:'0.9.1',reason:null};
       }
       if(args.action==='setMode')return {state:required?'mandatory':'current',blocked:required,installed:'0.9.0',version:required?'0.9.1':null,reason:null,permit:args.offline?null:1};
       if(args.action==='check'&&!args.offline){
         required=true;sessionStorage.setItem('fixture-required','1');
       }
       return {state:required?'mandatory':'current',blocked:required,installed:'0.9.0',version:required?'0.9.1':null,reason:null,channel:'test',platform:'windows',architecture:'x86_64',package:'test'};
     },
   };
 });
 const optional=await ctx.newPage();
 await optional.goto(base+'/?optional=1');
 await optional.locator('details.operations > summary').click();
 const optionalPanel=optional.getByTestId('update-panel');
 await optionalPanel.getByRole('checkbox').check();
 await optionalPanel.getByRole('button',{name:'Install update'}).click();
 const waiting=optional.getByRole('textbox',{name:'Expression',exact:true});
 await waiting.fill('20+1');await waiting.press('Enter');
 await expect(optional.locator('#feedback')).toContainText('Export any open documents');
 await optional.evaluate(()=>{window.fixtureRecovered=true;});
 await expect(optionalPanel.getByRole('button',{name:'Install update'})).toBeVisible({timeout:8000});
 await waiting.press('Enter');await expect(optional.getByTestId('result')).toHaveText('21');
 await optional.close();
 const page=await ctx.newPage();
 await page.goto(base);
 const panel=page.getByTestId('update-panel');
 const input=page.getByRole('textbox',{name:'Expression',exact:true});
 await input.fill('6*7');
 // The expression can be edited while the first WASM worker is still starting.
 await expect(page.locator('.key-equals')).toBeEnabled();
 await input.press('Enter');
 await expect(page.getByTestId('result')).toHaveText('42');
 await page.locator('details.operations > summary').click();
 await expect(panel.getByRole('button',{name:'Check for updates'})).toBeDisabled();
 await page.getByRole('checkbox',{name:'Offline mode',exact:true}).uncheck();
 await expect(panel).toContainText('Verified update required');
 await page.locator('details.operations > summary').click();
 await input.press('Enter');
 await expect(page.getByTestId('result')).toHaveText('42');
 await expect(page.locator('#feedback')).toContainText('Export any open documents');
 await page.locator('details.standard-proof > summary').click();
 const dl=page.waitForEvent('download');
 await page.getByRole('button',{name:'Download JSON'}).click();
 const proof=JSON.parse(await readFile(await (await dl).path(),'utf8'));assert.equal(proof.result,'42');
 await expect(panel.getByRole('button',{name:'Install update'})).toBeDisabled();
 await panel.getByRole('checkbox').check();
 await panel.getByRole('button',{name:'Install update'}).click();
 await page.waitForFunction(()=>window.testCalls.some(row=>row.action==='install'));
 const calls=await page.evaluate(()=>window.testCalls);
 assert(calls.every(row=>Object.keys(row).every(key=>['action','offline','permit'].includes(key))));
 assert(calls.some(row=>row.action==='status'&&row.offline===true));
 assert(calls.some(row=>row.action==='check'&&row.offline===false));
 await page.reload(); await expect(panel).toContainText('Verified update required');
 await input.fill('20+1');await input.press('Enter');await expect(page.getByTestId('result')).not.toHaveText('21');
 const module=page.getByRole('combobox',{name:'Module',exact:true});
 await module.selectOption('automation-studio');await page.getByTestId('flow-run').click();
 await expect(page.getByTestId('flow-results')).toHaveCount(0);
 await module.selectOption('financial');await page.getByRole('button',{name:'Load example'}).click();
 const previousFinance=await page.getByTestId('finance-result').textContent();
 await page.getByRole('button',{name:'Calculate',exact:true}).click();
 await expect(page.getByTestId('finance-result')).toHaveText(previousFinance);
 const labels={};
 for(const locale of ['en','pt-BR','es','fr','zh-CN','hi','ar']){
   const lang=JSON.parse(await readFile(resolve(root,'src/locales/'+locale+'.json'),'utf8'));
   const settings=page.locator('details.settings');
   await settings.locator('summary').click();await settings.locator('select').first().selectOption(locale);
   await expect(panel).toContainText(lang.update.mandatory);
   await expect(panel).toContainText(lang.update.blockedHelp);
   await expect(page.locator('html')).toHaveAttribute('dir',locale==='ar'?'rtl':'ltr');
   labels[locale]=lang.update.mandatory;await settings.locator('summary').click();
 }
 assert.deepEqual(seen,[]);
 const receipt={schema:1,browser:b.version(),transport:'simulated Tauri response on the packaged origin; browser and Rust WASM calculation real',state_source:'isolated test fixture',proof:proof.result,
   assertions:['startup reads local status offline','explicit offline disables remote check','online consent automatically discovers the update','update IPC contains only action, mode and permit','prior result export while locked','install requires saved-work confirmation','optional installer restart gates new math until local recovery status arrives','offline reopening honors native status','Standard and workspace forms refuse new calculations','new Automation Studio flow refused','seven translations and RTL'],locales:labels,external_origins:seen};
 if(output){await mkdir(resolve(output,'..'),{recursive:true});await writeFile(output,JSON.stringify(receipt,null,2)+'\n');}
 console.log(JSON.stringify(receipt));
}finally{await b.close();}
