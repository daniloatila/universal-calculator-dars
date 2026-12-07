import assert from 'node:assert/strict';
import { createHash, createPublicKey } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

export function verifyUpdateRoot(pins, channel, publicPem, expectedFingerprint) {
  assert.deepEqual(Object.keys(pins).sort(), ['experimental', 'stable']);
  assert(['experimental', 'stable'].includes(channel), 'Unknown update channel');
  assert.match(publicPem.trim(), /^-----BEGIN PUBLIC KEY-----\r?\n[A-Za-z0-9+/=\r\n]+\r?\n-----END PUBLIC KEY-----$/u,
    'Expected a public SPKI PEM');
  assert.match(expectedFingerprint, /^[0-9a-f]{64}$/u, 'Expected SHA-256 of the raw public key');
  const jwk = createPublicKey(publicPem).export({format: 'jwk'});
  assert(jwk.kty === 'OKP' && jwk.crv === 'Ed25519', 'Expected an Ed25519 public key');
  const raw = Buffer.from(jwk.x, 'base64url');
  assert.equal(raw.length, 32);
  const fingerprint = createHash('sha256').update(raw).digest('hex');
  assert.equal(fingerprint, expectedFingerprint, 'Fingerprint differs from the custody record');
  assert.equal(pins[channel], raw.toString('hex'), 'Channel pin differs from the reviewed public key');
  const other = pins[channel === 'stable' ? 'experimental' : 'stable'];
  if (other !== null) {
    assert.match(other, /^[0-9a-f]{64}$/u);
    assert.notEqual(other, pins[channel], 'Channels require distinct roots');
  }
  return {channel, fingerprint};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [channel, publicPem, fingerprint] = process.argv.slice(2);
  assert(channel && publicPem && fingerprint && process.argv.length === 5,
    'Usage: node scripts/distribution/verify-update-root.mjs CHANNEL PUBLIC.pem RAW_SHA256');
  const pins = JSON.parse(await readFile(new URL('../../apps/desktop/src/updater/trust.json', import.meta.url)));
  console.log(JSON.stringify(verifyUpdateRoot(pins, channel, await readFile(publicPem, 'utf8'), fingerprint)));
}
