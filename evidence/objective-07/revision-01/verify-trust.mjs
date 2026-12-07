import assert from 'node:assert/strict';
import { createHash, generateKeyPairSync } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { verifyUpdateRoot } from '../../../scripts/distribution/verify-update-root.mjs';

const pins = JSON.parse(await readFile(new URL('../../../apps/desktop/src/updater/trust.json', import.meta.url)));
assert.deepEqual(pins, {stable: null, experimental: null});
function fixture() {
  const {publicKey} = generateKeyPairSync('ed25519');
  const raw = Buffer.from(publicKey.export({format:'jwk'}).x, 'base64url');
  return {pem:publicKey.export({format:'pem', type:'spki'}), pin:raw.toString('hex'),
    fingerprint:createHash('sha256').update(raw).digest('hex')};
}
const stable = fixture();
const experimental = fixture();
const example = {stable:stable.pin, experimental:experimental.pin};
assert.equal(verifyUpdateRoot(example, 'stable', stable.pem, stable.fingerprint).fingerprint, stable.fingerprint);
assert.equal(verifyUpdateRoot(example, 'experimental', experimental.pem, experimental.fingerprint).channel, 'experimental');
for (const args of [
  [pins, 'stable', stable.pem, stable.fingerprint],
  [example, 'stable', experimental.pem, experimental.fingerprint],
  [example, 'stable', stable.pem, experimental.fingerprint],
  [{...example, experimental:stable.pin}, 'stable', stable.pem, stable.fingerprint],
  [example, 'preview', stable.pem, stable.fingerprint],
  [example, 'stable', '-----BEGIN PRIVATE KEY-----', stable.fingerprint],
]) assert.throws(() => verifyUpdateRoot(...args));
console.log('Unprovisioned channel pins confirmed. Two public-key matches and six rejection cases passed.');
