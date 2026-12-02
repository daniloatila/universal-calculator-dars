import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = new URL('../apps/web/', import.meta.url);
const require = createRequire(new URL('package.json', root));
const { createServer } = await import(pathToFileURL(require.resolve('vite')).href);
const server = await createServer({ root: fileURLToPath(root), configFile: false,
  server: { middlewareMode: true, hmr: false, watch: null }, logLevel: 'error' });
try {
  const { capabilities } = await server.ssrLoadModule('/src/capability-catalog.ts');
  const modules = {};
  for (const { module, operation } of capabilities) (modules[module] ??= []).push(operation);
  const output = JSON.stringify({ schema: 1, modules }, null, 2) + '\n';
  const target = new URL('../schemas/cli-capabilities-v1.json', import.meta.url);
  if (process.argv[2] === '--write') await writeFile(target, output);
  else if (await readFile(target, 'utf8') !== output) throw new Error('CLI catalog differs from the DARS engine catalog');
} finally {
  await server.close();
}
