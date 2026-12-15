/** Run a new, strictly typed consumer against the packed browser SDK, offline and on loopback. */
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFile, mkdtemp, readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const web = new URL('../../../apps/web/', import.meta.url);
const stage = fileURLToPath(new URL('../../../artifacts/objective-08/sdk/', import.meta.url));
const require = createRequire(new URL('package.json', web));
const { chromium } = require('@playwright/test');
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const vectorsBytes = await readFile(join(stage, 'vectors.json'));
const vectors = JSON.parse(vectorsBytes);
const bundle = join(stage, 'dars-calculator-sdk-1.0.0.tgz');
const temp = await mkdtemp(join(stage, 'standalone-'));
const packagePath = join(temp, 'node_modules', '@dars-calculator', 'sdk');
await writeFile(join(temp, 'package.json'), '{"name":"dars-test","private":true,"type":"module"}');
await copyFile(new URL('consumer.ts', import.meta.url), join(temp, 'consumer.ts'));
const windows = process.platform === 'win32';
const npm = windows ? [join(dirname(process.execPath), 'node_modules', 'npm', 'bin', 'npm-cli.js')] : [];
execFileSync(windows ? process.execPath : 'npm', [
  ...npm, 'install', '--offline', '--ignore-scripts', '--no-audit', '--no-fund', bundle,
], { cwd: temp, timeout: 30000 });
execFileSync(process.execPath, [
  require.resolve('typescript/bin/tsc'), '--strict', '--module', 'NodeNext', '--moduleResolution', 'NodeNext',
  '--target', 'ES2022', '--noEmitOnError', 'consumer.ts', join(packagePath, 'example.ts'),
], { cwd: temp, timeout: 30000, stdio: 'inherit' });
const server = createServer(async ({ url }, res) => {
  if (url === '/') {
    res.setHeader('Content-Type', 'text/html');
    res.end('<!doctype html><meta charset=utf-8><script type="importmap">{"imports":{"@dars-calculator/sdk":"/sdk/index.js"}}</script>');
    return;
  }
  if (!/^\/(?:consumer\.js|sdk\/(?:index\.js|example\.js|assets\/[\w.-]+\.(?:js|wasm)))$/u.test(url)) {
    res.writeHead(404).end();
    return;
  }
  try {
    const path = url === '/consumer.js' ? join(temp, 'consumer.js') : join(packagePath, url.slice(5));
    res.setHeader('Content-Type', url.endsWith('.wasm') ? 'application/wasm' : 'text/javascript');
    res.end(await readFile(path));
  } catch { res.writeHead(404).end(); }
});
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;
const external = [];
const engines = new Set();
const differences = [];
let browser;
function compare(a, b, path) {
  if (typeof b === 'number') {
    assert(typeof a === 'number' && Number.isFinite(a) && Number.isFinite(b), path);
    if (a !== b) differences.push({ path, browser: a, cli: b });
    assert(Math.abs(a-b) <= 1e-10 * Math.abs(b), path + ': ' + a + ' vs ' + b);
  } else if (b !== null && typeof b === 'object') {
    assert.equal(Array.isArray(a), Array.isArray(b));
    assert.deepEqual(Object.keys(a).sort(), Object.keys(b).sort(), path);
    for (const key of Object.keys(b)) compare(a[key], b[key], path + '.' + key);
  } else {
    assert.equal(a, b, path);
  }
}
try {
  browser = await chromium.launch({ channel: process.env.DARS_BROWSER_CHANNEL || undefined });
  const context = await browser.newContext();
  await context.route('**/*', async (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) { external.push(url.origin); await route.abort(); return; }
    if (url.pathname.endsWith('.wasm')) engines.add(url.pathname);
    await route.continue();
  });
  const page = await context.newPage();
  await page.goto(origin);
  const output = [];
  page.on('console', (message) => output.push(message.text()));
  await page.evaluate(async () => { await import('/sdk/example.js'); });
  assert(output.includes('27021597764222980/3'));
  const { catalog, results } = await page.evaluate(async (requests) =>
    (await import('/consumer.js')).exercise(requests), vectors.map((v) => v.request));
  assert.equal(results.length, 191);
  assert.equal(catalog.length, 191);
  assert.deepEqual(catalog.map((v) => v.module + '/' + v.operation).sort(), vectors.map((v) => v.id).sort());
  for (let i = 0; i < results.length; i++) {
    const current = results[i];
    const { id, proof } = vectors[i];
    for (const field of ['module', 'operation', 'engine_version', 'algorithm_version', 'exactness', 'domain', 'units',
      'precision', 'tolerance', 'error_bound', 'rounding']) assert.deepEqual(current[field], proof[field], id + '.' + field);
    if (current.result !== proof.result && proof.exactness === 'approximate') {
      compare(JSON.parse(current.result), JSON.parse(proof.result), id);
    } else assert.equal(current.result, proof.result, id);
  }
  assert.deepEqual(external, []);
  assert.equal(engines.size, 22);
  const receipt = {
    commit: execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(),
    environment: { os: process.platform, arch: process.arch, browser: browser.version(),
      node: process.version, typescript: require('typescript/package.json').version },
    package_sha256: hash(await readFile(bundle)), vectors_sha256: hash(vectorsBytes), external_requests: external.length,
    typed_example: '27021597764222980/3', strict_typecheck: true, proof_round_trips: results.length,
    wasm_modules: engines.size, passed: results.length, result_differences: differences,
  };
  await writeFile(process.argv[2], JSON.stringify(receipt, null, 2) + '\n');
  console.log('Passed ' + results.length + ' browser SDK operations and proof round-trips.');
} finally {
  await browser?.close();
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
}
