import { copyFile, mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const web = new URL('../apps/web/', import.meta.url);
const src = new URL('../sdk/javascript/', import.meta.url);
const out = new URL('../artifacts/objective-07/sdk/package/', import.meta.url);
const require = createRequire(new URL('package.json', web));
const { build } = await import(pathToFileURL(require.resolve('vite')).href);
await mkdir(out, { recursive: true });
await build({
  configFile: false, root: fileURLToPath(web), base: './', publicDir: false,
  worker: {format:'es'},
  build: {
    target:'es2022', assetsInlineLimit:0, outDir:fileURLToPath(out), emptyOutDir:true,
    rolldownOptions:{ input:fileURLToPath(new URL('index.ts',src)),
      preserveEntrySignatures:'strict', output:{entryFileNames:'index.js', format:'es'} }
  }
});
const files = [];
for (const path of ['index.js', ...(await readdir(new URL('assets/',out))).sort().map(name=>'assets/'+name)]) {
  const bytes = await readFile(new URL(path,out));
  files.push({path,size:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')});
}
await writeFile(new URL('runtime-assets.json',out), JSON.stringify({schema:1,version:'0.9.1',files},null,2)+'\n');
for (const file of ['package.json','index.d.ts','vite.mjs','vite.d.mts','README.md','README.pt-BR.md','example.html','example.ts'])
  await copyFile(new URL(file,src),new URL(file,out));
await copyFile(new URL('../LICENSE',import.meta.url),new URL('LICENSE',out));
