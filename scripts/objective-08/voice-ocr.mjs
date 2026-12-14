// Render one local synthetic arithmetic string. No microphone or transcription.
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {writeFile, readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';

const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {chromium,expect}=require('@playwright/test');
const {preview}=await import(pathToFileURL(require.resolve('vite')).href);
const root=fileURLToPath(new URL('../../apps/web/',import.meta.url));
const source=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
const server=await preview({root,preview:{host:'127.0.0.1',port:0},logLevel:'error'});
const base='http://127.0.0.1:'+server.httpServer.address().port;
const speak=process.argv.includes('--play-local-result');
let browser;
try {
  const channel=process.env.DARS_BROWSER_CHANNEL || 'chrome';
  browser=await chromium.launch({channel,...(speak?{ignoreDefaultArgs:['--mute-audio']}:{})});
  const context=await browser.newContext({locale:'pt-BR',permissions:[],serviceWorkers:'block'});
  let remote=0;
  await context.route('**/*',r=>{
    if(new URL(r.request().url()).origin===base)return r.continue();
    remote++;
    return r.abort();
  });
  const page=await context.newPage();
  await page.goto(base);
  await page.locator('.operations > summary').click();
  await page.getByTestId('open-intelligence').click();
  const panel=page.getByTestId('intelligence-panel');
  await panel.getByText('Voz e imagem',{exact:true}).click();
  await page.getByTestId('intelligence-inspect-voice').click();
  const availability=await page.evaluate(async()=>{
    const speech=window.speechSynthesis;
    if(speech&&!speech.getVoices().length)await new Promise(resolve=>{
      speech.addEventListener('voiceschanged',resolve,{once:true});
      setTimeout(resolve,1500);
    });
    const api=window.SpeechRecognition??window.webkitSpeechRecognition;
    const rows=[];
    for(const locale of ['en-US','pt-BR','es-ES','ar-SA','hi-IN','zh-CN','fr-FR']){
      let recognition='unavailable';
      if(api?.available&&'processLocally' in api.prototype){
        try {recognition=await api.available({langs:[locale],processLocally:true});}
        catch {recognition='refused';}
      }
      rows.push({locale,recognition,localVoices:speech?.getVoices().filter(v=>v.localService&&v.lang.split('-')[0]===locale.split('-')[0]).length??0});
    }
    return rows;
  });
  const expressions=[];
  for(const [font,expr,negative] of [['Arial','12+30',false],['monospace','6*7',true],['serif','40+2',false]]){
    const img=await page.evaluate(({font,expr,negative})=>{
      const c=document.createElement('canvas');c.width=280;c.height=80;
      const g=c.getContext('2d');g.fillStyle=negative?'#000':'#fff';g.fillRect(0,0,c.width,c.height);
      g.fillStyle=negative?'#fff':'#000';g.font='48px '+font;
      [...expr].forEach((ch,i)=>g.fillText(ch,12+i*44,55));
      return c.toDataURL().split(',')[1];
    },{font,expr,negative});
    await page.getByTestId('intelligence-image').setInputFiles({name:'local.png',mimeType:'image/png',buffer:Buffer.from(img,'base64')});
    await expect(page.getByTestId('intelligence-recognized')).toHaveValue(expr);
    await expect(page.getByTestId('intelligence-run')).toHaveCount(0);
    expressions.push({font,expr,negative});
  }
  await panel.getByRole('button',{name:'Usar expressão revisada'}).click();
  await page.getByTestId('intelligence-validate').click();
  await page.getByTestId('intelligence-run').click();
  await expect(page.getByTestId('intelligence-status')).toHaveText('Verificado pelo Rust');
  await expect(page.getByTestId('intelligence-result')).toContainText('42');
  const button=panel.getByRole('button',{name:'Ler resultado em voz alta'});
  const enabled=await button.isEnabled();
  let events=[];
  if(speak&&enabled){
    await page.evaluate(()=>{
      const synth=window.speechSynthesis, play=synth.speak;
      window.playback=[];
      synth.speak=function(utterance){
        for(const event of ['start','end','error'])utterance.addEventListener(event,e=>{
          window.playback.push({type:event,elapsed:e.elapsedTime,local:utterance.voice?.localService,
            expected:utterance.text==='42',error:e.error});
        });
        return play.call(synth,utterance);
      };
    });
    await button.click();
    await page.waitForFunction(()=>window.playback.some(e=>e.type!=='start'),null,{timeout:12000}).catch(()=>{});
    events=await page.evaluate(()=>window.playback);
  }
  assert.equal(remote,0);
  const result={source,worker:createHash('sha256').update(await readFile(root+'dist/dars-worker.js')).digest('hex'),
    channel,browser:browser.version(),expressions,result:42,availability,microphone:false,
    attempted:speak&&enabled,events,remote,limits:'Synthetic single-line arithmetic only. Speech events are API evidence, not a human listening test or acoustic measurement.'};
  await writeFile('evidence/objective-08/intelligence/'+channel+'.json',JSON.stringify(result,null,2)+'\n');
  console.log({enabled,events});
}finally{await browser?.close();await server.close();}
