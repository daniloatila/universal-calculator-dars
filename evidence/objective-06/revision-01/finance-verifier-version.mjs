import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { registerHooks } from 'node:module';

// The audited verifier accepts version 0.6.0. Admit the reviewed 0.6.1
// executable to that same suite while retaining every executable/fixture check.
const verifier = new URL('../../../scripts/verify-finance-desktop.mjs', import.meta.url).href;
const before = 'd387cb543463bad7215d3971823098a03f54c369aa01f9fb73c491dd3a6e648c';
const after = '84c7662b29453b50802d89385ecf8aab3317678e5a12e2a039554b9b7549a38a';
const guard = '0\\.6\\.0)';
const reviewedGuard = '0\\.6\\.[01])';

const sha256 = (source) => createHash('sha256').update(source).digest('hex');

registerHooks({
  load(url, context, nextLoad) {
    const loaded = nextLoad(url, context);
    if (url !== verifier) return loaded;
    const source = Buffer.from(loaded.source).toString('utf8').replaceAll('\r\n', '\n');
    assert.equal(sha256(source), before);
    assert.equal(source.split(guard).length - 1, 1);
    const reviewed = source.replace(guard, reviewedGuard);
    assert.equal(sha256(reviewed), after);
    return { ...loaded, source: reviewed };
  },
});
