import { copyFile, mkdir } from 'node:fs/promises';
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
for (const file of ['package.json','index.d.ts','README.md','README.pt-BR.md'])
  await copyFile(new URL(file,src),new URL(file,out));
await copyFile(new URL('../LICENSE',import.meta.url),new URL('LICENSE',out));
