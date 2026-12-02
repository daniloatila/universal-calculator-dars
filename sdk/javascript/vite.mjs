import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';

const packageName = '@dars-calculator/sdk';
const proxy = '\0dars-verified-browser-sdk';
const directory = 'dars-sdk-0.9.0';
const symbols = ['version', 'DarsError', 'listCapabilities', 'openSession', 'parseCalculationProofFile', 'serializeCalculationProof'];

async function readRuntime() {
  const inventory = JSON.parse(await readFile(new URL('runtime-assets.json', import.meta.url), 'utf8'));
  if (inventory.schema !== 1 || inventory.version !== '0.9.0' || !Array.isArray(inventory.files) || inventory.files.length > 128) {
    throw new Error('Invalid DARS SDK inventory');
  }
  const files = new Map();
  for (const entry of inventory.files) {
    if (!/^(?:index\.js|assets\/[\w.-]+\.(?:wasm|js))$/.test(entry.path) || files.has(entry.path)) {
      throw new Error('Invalid DARS SDK runtime path');
    }
    const bytes = await readFile(new URL(entry.path, import.meta.url));
    if (bytes.length !== entry.size || createHash('sha256').update(bytes).digest('hex') !== entry.sha256) {
      throw new Error('DARS SDK package integrity mismatch in ' + entry.path);
    }
    files.set(entry.path, bytes);
  }
  if (!files.has('index.js') || [...files.keys()].filter(path => path.endsWith('.wasm')).length !== 22) {
    throw new Error('Incomplete DARS SDK runtime');
  }
  return files;
}

/** Keep the versioned workers and their relative WASM files together under the host's Vite base. */
export function darsSdk() {
  let config;
  let runtime;
  const files = () => runtime ??= readRuntime();
  return {
    name: 'dars-browser-sdk',
    enforce: 'pre',
    config() { return { optimizeDeps: { exclude: [packageName] } }; },
    configResolved(value) { config = value; },
    resolveId(source) { return source === packageName ? proxy : null; },
    async load(id) {
      if (id !== proxy) return;
      let address;
      if (config.command === 'build') {
        for (const [path, source] of await files()) {
          const reference = this.emitFile({ type:'asset', fileName:directory + '/' + path, source });
          if (path === 'index.js') address = 'import.meta.ROLLUP_FILE_URL_' + reference;
        }
      } else {
        const base = config.base === './' ? '/' : config.base;
        address = JSON.stringify(base + directory + '/index.js');
      }
      return 'const entry = ' + address + ';\nconst sdk = await import(/* @vite-ignore */ entry);\n' +
        symbols.map(name => 'export const ' + name + ' = sdk.' + name + ';').join('\n');
    },
    configureServer(server) {
      const base = config.base === './' ? '/' : config.base;
      server.middlewares.use(async (req, res, next) => {
        const path = new URL(req.url, 'http://localhost').pathname;
        const prefix = base + directory + '/';
        if (!path.startsWith(prefix) || !['GET','HEAD'].includes(req.method)) return next();
        try {
          const key = path.slice(prefix.length);
          const bytes = (await files()).get(key);
          if (!bytes) { res.writeHead(404).end(); return; }
          res.setHeader('Content-Type', key.endsWith('.wasm') ? 'application/wasm' : 'text/javascript');
          res.setHeader('Cache-Control','no-store');
          res.end(req.method === 'HEAD' ? undefined : bytes);
        } catch (error) { next(error); }
      });
    },
  };
}
