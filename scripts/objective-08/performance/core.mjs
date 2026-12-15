// Same Standard WASM export as the desktop math worker. Check every iteration independently.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { cpus, release } from 'node:os';
import { join } from 'node:path';
import init, { evaluate_value_record_json } from '../../../apps/web/src/wasm/dars_wasm.js';
import { root, publish, spread, round } from './stats.mjs';
import { build, digest, laboratory, timestamp } from './desktop.mjs';

const mode = process.argv[2] ?? 'desktop';
assert(['desktop','web'].includes(mode));
const path = process.env.DARS_RECEIPT || join(root, 'evidence/objective-08/windows/hosted-executable.json');
const { commit, artifact_id, packaged_wasm_receipt } = JSON.parse(await readFile(path));
const packaged = packaged_wasm_receipt.find(x => x.name.startsWith('dars_wasm_bg-'));
assert(/^dars_wasm_bg-[A-Za-z0-9_-]+\.wasm$/u.test(packaged.name));
const glueSha256 = digest(await readFile(join(root, 'apps/web/src/wasm/dars_wasm.js')));
let source;
if (mode === 'desktop') {
  const binary = await build('candidate');
  await laboratory('core', async ({ desktop, save }) => {
    const app = await desktop(binary);
    const encoded = await app.page.evaluate(async name => {
      const url = new URL('/assets/' + name, location.origin);
      if (url.hostname !== 'tauri.localhost') throw new Error('Expected the local Tauri application');
      const response = await fetch(url, {redirect:'error',mode:'same-origin'});
      if (!response.ok) throw new Error('Missing embedded calculator core');
      const bytes = new Uint8Array(await response.arrayBuffer());
      let value = '';
      for (let i = 0; i < bytes.length; i += 16384) {
        value += String.fromCharCode(...bytes.subarray(i, i + 16384));
      }
      return btoa(value);
    }, packaged.name);
    source = Buffer.from(encoded, 'base64');
    assert.equal(digest(source), packaged.sha256);
    const closed = await app.close();
    assert.equal(closed.otherRequests, 0);
    assert.equal(closed.after.tree.length, 0);
    await binary.verify();
    await save('asset', { launch:app.launch, closed, hash:digest(source) });
  });
} else {
  source = await readFile(join(root, 'apps/web/src/wasm/dars_wasm_bg.wasm'));
}
const hash = digest(source);
const asset = mode === 'desktop' ? packaged : { name:'dars_wasm_bg.wasm', sha256:hash };
const examples = [
  ['0.1+0.2', '3/10'], ['1/3', '1/3'], ['(1+2)*3', '9'],
  ['9007199254740993+2', '9007199254740995'], ['125/5', '25'], ['27*3', '81'],
  ['2^10', '1024'], ['5-19','-14'],
];
const began = timestamp();
const at = performance.now();
const { memory } = await init({module_or_path: source});
const stats = { coldMs: round(performance.now() - at), initialLinearBytes: memory.buffer.byteLength };
const run = ([expression, expected]) => {
  const start = performance.now();
  const json = evaluate_value_record_json(expression, '{}');
  const record = JSON.parse(json);
  const duration = performance.now() - start;
  assert.equal(record.ok, true);
  assert.equal(record.exact, expected);
  assert.equal(record.proof.result, expected);
  assert.equal(record.proof.module, 'standard');
  return { ms: duration, bytes: Buffer.byteLength(json) };
};
const warmup = 512;
for (let i = 0; i < warmup; i++) run(examples[i % examples.length]);
const processStart = process.cpuUsage();
const samples = examples.map(() => []);
const rounds = 1000;
for (let i = 0; i < rounds; i++) examples.forEach((item, n) => samples[n].push(run(item)));
const cpuUs = process.cpuUsage(processStart);
const results = { commit, mode, artifact_id:mode === 'desktop' ? artifact_id : undefined,
  asset, glueSha256, began, ended: timestamp(), environment: {
  platform: process.platform, architecture: process.arch, os: release(), cpu: cpus()[0].model, node: process.version,
}, method: 'Node WASM evaluate_value_record_json + JSON.parse, assertions after timed region',
  warmup, rounds, ...stats, finalLinearBytes: memory.buffer.byteLength, cpuUs,
  milliseconds: spread(samples.flatMap(xs => xs.map(x => x.ms))),
  atOrAbove10ms: samples.flat().filter(x => x.ms >= 10).length,
  cases: examples.map(([expression,expected], n) => ({
    expression, expected, milliseconds: spread(samples[n].map(x => x.ms)),
    resultAndProofBytes: spread(samples[n].map(x => x.bytes)),
  })),
};
await publish('performance', mode === 'desktop' ? 'core' : 'core-web', results);
console.log({hash, times:results.milliseconds, slow:results.atOrAbove10ms});
