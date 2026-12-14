import assert from 'node:assert/strict';
import { setImmediate } from 'node:timers/promises';
import test from 'node:test';
import { authorizeNativeNetwork, startNativeUpdates } from '../src/native-updates.ts';
import { enterCalculation, getUpdateStatus } from '../src/update-policy.ts';
import { updateTiming } from '../src/update-schedule.ts';

test('an authenticated floor survives network failure and retries without a manual check', async () => {
  const descriptors = ['window', 'navigator', 'document'].map(name =>
    [name, Object.getOwnPropertyDescriptor(globalThis, name)] as const);
  const timers = new Map<number, {delay: number; task: () => void}>();
  const reasons = ['network', 'timeout', 'interrupted', 'artifactUnavailable', 'backoff', 'storageError'];
  const realNow = Date.now;
  let time = 1000, sequence = 0, checks = 0;
  const floor = { blocked: true, installed: '1.0.0', epoch: '1', version: '1.0.1', state: 'blocked', reason: null };
  try {
    Date.now = () => time;
    const browser = {
      location: new URL('https://tauri.localhost'), addEventListener() {}, setInterval() {},
      setTimeout(task: () => void, delay: number) { timers.set(++sequence, {delay, task}); return sequence; },
      clearTimeout(id: number) { timers.delete(id); },
      __TAURI_INTERNALS__: {
        async invoke(_: string, args: {action: string; offline: boolean}) {
          if (args.action === 'status' || args.offline) return floor;
          if (args.action === 'setMode') return {...floor, permit: 17};
          assert.equal(args.action, 'check');
          const reason = reasons[checks++];
          return reason ? {...floor, reason} : {...floor, state: 'mandatory'};
        },
      },
    };
    for (const [key, value] of Object.entries({window: browser, document: browser, navigator: {onLine: true}})) {
      Object.defineProperty(globalThis, key, {value, configurable: true});
    }
    startNativeUpdates();
    await setImmediate();
    await authorizeNativeNetwork(true);
    for (const [index, reason] of reasons.entries()) {
      await setImmediate();
      assert.equal(getUpdateStatus().reason, reason);
      assert.equal(enterCalculation(), undefined);
      assert.equal(timers.size, 1);
      const pending = timers.entries().next();
      assert(!pending.done);
      const [id, {delay, task}] = pending.value;
      assert.equal(delay, updateTiming.minimum * 2 ** index);
      timers.delete(id);
      time += delay;
      task();
    }
    await setImmediate();
    assert.equal(checks, reasons.length + 1);
    assert.equal(getUpdateStatus().blocked, true);
    assert.equal([...timers.values()][0]?.delay, updateTiming.regular);
    await authorizeNativeNetwork(false);
    assert.equal(timers.size, 0);
  } finally {
    Date.now = realNow;
    for (const [name, descriptor] of descriptors) {
      if (descriptor) Object.defineProperty(globalThis, name, descriptor);
      else Reflect.deleteProperty(globalThis, name);
    }
  }
});
