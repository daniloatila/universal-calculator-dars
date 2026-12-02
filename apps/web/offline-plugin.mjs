import { createHash } from 'node:crypto';
import { readdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

const workerName = 'dars-worker.js';
const workerTemplate = new URL('./offline-worker.js', import.meta.url);
const digest = bytes => createHash('sha256').update(bytes).digest('base64');

export default function offlinePrecache() {
  let destination;
  return {
    name: 'dars-offline-precache',
    apply: 'build',
    configResolved(config) { destination = resolve(config.root, config.build.outDir); },
    writeBundle: {
      order: 'post',
      async handler(_options, bundle) {
        const entries = await readdir(destination, { recursive: true, withFileTypes: true });
        const files = entries.filter(entry => entry.isFile() && entry.name !== workerName && !entry.name.endsWith('.map'))
          .map(entry => join(entry.parentPath, entry.name).slice(destination.length + 1).replaceAll('\\', '/')).sort();
        const assets = {};
        const locales = {};
        for (const path of files) {
          const bytes = await readFile(join(destination, path));
          const locale = /^assets\/(pt-BR|zh-CN|hi|es|ar|fr)-[\w-]+\.js$/.exec(path)?.[1];
          if (locale) locales[locale] = path;
          const deferred = Boolean(locale) || /^assets\/(?:tool-|science-|data-lab-|module-frames-|dars_tool_wasm|automation-|formula-|math-notebook|notebook-|capability-|intelligence-|voice-vision-|transfer-value-)/.test(path);
          const chunk = bundle[path];
          const dependencies = chunk?.type === 'chunk' ? [...chunk.imports, ...(chunk.viteMetadata?.importedCss ?? [])] : [];
          // Each tool WASM has the same basename. Its bundled worker identifies the engine across builds.
          if (/-worker-[\w-]+\.js$/.test(path)) {
            for (const match of bytes.toString('utf8').matchAll(/(?:dars_tool_wasm_bg|dars_wasm_bg)-[\w-]+\.wasm/g)) {
              dependencies.push('assets/' + match[0]);
            }
          }
          assets[path] = { digest: 'sha256-' + digest(bytes), size: bytes.length, deferred, dependencies: [...new Set(dependencies)] };
        }
        if (!assets['index.html'] || !assets['manifest.webmanifest'] || !files.some(path => path.endsWith('.wasm')) || Object.keys(locales).length !== 6) {
          throw new Error('DARS requires the shell, manifest, locale chunks and Rust WebAssembly.');
        }
        for (const entry of Object.values(assets)) {
          if (entry.dependencies.some(path => !assets[path])) throw new Error('Incomplete offline dependency graph.');
        }
        const policy = JSON.stringify({ assets, locales });
        const template = await readFile(workerTemplate, 'utf8');
        const revision = createHash('sha256').update(policy).update(template).digest('hex');
        await writeFile(join(destination, workerName), template.replace('/* BUILD_POLICY */ null', () => policy)
          .replace('/* BUILD_REVISION */ null', () => JSON.stringify(revision)));
      },
    },
  };
}
