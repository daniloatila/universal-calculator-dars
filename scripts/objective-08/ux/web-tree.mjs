import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cp, mkdir, readFile, readdir, realpath, writeFile } from 'node:fs/promises';
import { join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

// Exercise an extracted production tree without running a local rebuild.
const root = fileURLToPath(new URL('../../../', import.meta.url));
const tools = fileURLToPath(new URL('.', import.meta.url));
const [folder, source, expectedDigest] = process.argv.slice(2);
assert.ok(folder && /^[0-9a-f]{40}$/.test(source) && /^[0-9a-f]{64}$/.test(expectedDigest),
  'Supply the runtime directory, source commit and SHA-256 of the sorted path and file digest set');
const input = await realpath(folder);
const artifacts = join(root, 'artifacts/objective-08/ux/web-fix');
const dist = join(artifacts, 'dist');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = async name => JSON.parse(await readFile(join(artifacts, name), 'utf8'));

async function inventory(directory) {
  const paths = [];
  async function visit(parent) {
    for (const entry of await readdir(parent, { withFileTypes: true })) {
      const file = join(parent, entry.name);
      if (entry.isDirectory()) await visit(file);
      else {
        assert.ok(entry.isFile(), 'Unexpected symbolic link or special file');
        paths.push(relative(directory, file).split(sep).join('/'));
      }
    }
  }
  await visit(directory);
  assert.equal(new Set(paths.map(p => p.toLowerCase())).size, paths.length);
  paths.sort((a, b) => a.toLowerCase() < b.toLowerCase() ? -1 : a.toLowerCase() > b.toLowerCase() ? 1 : 0);
  const aggregate = createHash('sha256');
  for (const path of paths) {
    const digest = sha(await readFile(join(directory, path)));
    aggregate.update(path).update('\0').update(Buffer.from(digest, 'hex'));
  }
  assert.equal(aggregate.digest('hex'), expectedDigest, 'Runtime inventory mismatch');
  return {
    source, runtime_files: paths.length, wasm_modules: paths.filter(p => p.endsWith('.wasm')).length,
    sorted_path_nul_raw_sha256_set_sha256: expectedDigest,
    buildIndex: sha(await readFile(join(directory, 'index.html'))),
    worker: sha(await readFile(join(directory, 'dars-worker.js'))),
  };
}

const observed = await inventory(input);
assert.equal(observed.runtime_files, 114);
assert.equal(observed.wasm_modules, 22);
await mkdir(artifacts, { recursive: true });
if (input !== dist) await cp(input, dist, { recursive: true });
assert.deepEqual(await inventory(dist), observed);
for (const script of ['imports.mjs', 'audit.mjs', 'capture.mjs']) {
  execFileSync(process.execPath, [join(tools, script), '--web-fix'], { cwd: root, stdio: 'inherit' });
}
const audit = await json('audit.json');
const catalogs = await json('catalogs.json');
const imports = await json('imports.json');
const screens = await json('screens/manifest.json');
for (const receipt of [audit, imports, screens]) {
  assert.equal(receipt.buildIndex, observed.buildIndex);
  assert.equal(receipt.worker, observed.worker);
  assert.equal(receipt.browser, audit.browser);
}
assert.equal(audit.scans.length, 75);
assert.ok(audit.scans.every(scan => scan.violations === 0));
assert.equal(new Set(audit.journeys).size, 15);
assert.equal(new Set(audit.surfaces.map(row => row.language + '/' + row.module)).size, 175);
assert.equal(Object.keys(catalogs).length, 7);
assert.ok(Object.values(catalogs).every(c => c.entries === 1927 && c.placeholders === 29));
const layouts = audit.surfaces.flatMap(row => row.widths);
assert.equal(layouts.length, 525);
assert.ok(layouts.every(tuple => tuple[2] === 0));
assert.equal(new Set(imports.imports).size, 5);
assert.equal(imports.externalRequests, 0);
assert.equal(new Set(imports.retainedAfterFailure).size, 5);
assert.equal(imports.simulation.length, 7);
assert.equal(imports.probability.length, 14);
assert.equal(screens.captures.length, 10);
for (const screen of screens.captures) {
  assert.equal(sha(await readFile(join(artifacts, 'screens', screen.locale, screen.module + '.png'))), screen.sha256);
}
assert.deepEqual(await inventory(dist), observed);
assert.deepEqual(await inventory(input), observed);
await writeFile(join(artifacts, 'binding.json'), JSON.stringify(observed, null, 2) + '\n');
console.log('PASS original bytes, audit, imports and 10 captures for', source);
