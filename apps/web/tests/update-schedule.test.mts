import assert from 'node:assert/strict';
import { test } from 'node:test';
import { setImmediate } from 'node:timers/promises';
import { UpdateSchedule, updateTiming as t } from '../src/update-schedule.ts';

function fixture(check: (permit:number)=>Promise<'success'|'failure'>=async()=>'success',
  mode: (offline:boolean)=>Promise<number|'offline'|null|undefined>=async offline=>offline?'offline':1) {
  let now = 0;
  const timers = new Set<{at:number, task:()=>void}>();
  const checks: number[] = [], modes: boolean[] = [];
  const schedule = new UpdateSchedule({
    now:()=>now, changed() {}, busy:()=>false,
    later(task,delay) {
      const timer={at:now+delay,task};timers.add(timer);
      return ()=>{timers.delete(timer);};
    },
    mode(value){modes.push(value);return mode(value);},
    check(permit){checks.push(now);return check(permit);},
  });
  async function advance(ms:number) {
    const end = now + ms;
    for (;;) {
      const next=[...timers].sort((a,b)=>a.at-b.at)[0];
      if (!next || next.at>end) break;
      timers.delete(next);now=next.at;next.task();await setImmediate();
    }
    now=end;
  }
  return {schedule,checks,modes,advance,timers};
}

test('offline is silent, consent checks immediately, periodic timer runs even with no panels open',async()=>{
  const {schedule,checks,modes,advance}=fixture();
  schedule.wake(true);await schedule.check();await advance(t.regular);
  assert.deepEqual([checks,modes],[[],[]]);
  await schedule.setOnline(true);await setImmediate();
  assert.deepEqual(checks,[t.regular]);
  await advance(t.regular-1);assert.equal(checks.length,1);
  await advance(1);assert.equal(checks.length,2);
  await schedule.setOnline(false);await advance(2*t.regular);
  assert.equal(checks.length,2);assert.deepEqual(modes,[false,true]);
});

test('resume is throttled; transient network loss preserves consent at the host and never bypasses cooldown',async()=>{
  const {schedule,checks,advance}=fixture();
  await schedule.setOnline(true);await setImmediate();
  for(let i=0;i<8;i++)schedule.wake(true);
  await advance(t.resume-1);schedule.wake(true);assert.equal(checks.length,1);
  await advance(1);schedule.wake(true);await setImmediate();assert.equal(checks.length,2);
  await schedule.setOnline(false);await schedule.setOnline(true);
  await advance(t.minimum-1);await schedule.check();assert.equal(checks.length,2);
  await advance(1);assert.equal(checks.length,3);
});

test('manual and automatic checks join one operation; stale completion after revocation cannot arm another timer',async()=>{
  let complete!: (r:'success'|'failure')=>void;
  const {schedule,checks,modes,timers,advance}=fixture(()=>new Promise(resolve=>{complete=resolve;}));
  await schedule.setOnline(true);await setImmediate();
  const first=schedule.check();assert.equal(first,schedule.check());schedule.wake(true);
  assert.equal(schedule.checking,true);assert.equal(checks.length,1);
  const revoke=schedule.setOnline(false);assert.equal(schedule.networkPermit,undefined);
  await revoke;complete('failure');await first;await advance(t.regular*2);
  assert.equal(schedule.checking,false);assert.equal(checks.length,1);
  assert.equal(timers.size,0);assert.deepEqual(modes,[false,true]);
});

test('rapid toggles serialize transitions; an old grant cannot authorize a check',async()=>{
  let grant!: (permit:number)=>void;
  let calls=0;
  const {schedule,checks,modes}=fixture(async permit=>{assert.equal(permit,2);return 'success';},
    async offline=>offline?'offline':++calls===1?await new Promise<number>(r=>{grant=r;}):2);
  const first=schedule.setOnline(true);await setImmediate();
  const revoke=schedule.setOnline(false);
  const again=schedule.setOnline(true);grant(1);
  await Promise.all([first,revoke,again]);await setImmediate();
  assert.deepEqual(modes,[false,true,false]);assert.equal(schedule.networkPermit,2);
  assert.equal(checks.length,1);
});

test('failed checks back off 1, 2, 4, 8, 16, 32, 60 and 60 minutes; successful checks restore the normal interval',async()=>{
  let healthy=false;
  const {schedule,checks,advance}=fixture(async()=>healthy?'success':'failure');
  await schedule.setOnline(true);await setImmediate();
  for(const minutes of [1,2,4,8,16,32,60,60]){
    const count=checks.length;await advance(minutes*t.minimum-1);
    schedule.wake(true);await schedule.check();assert.equal(checks.length,count);
    await advance(1);assert.equal(checks.length,count+1);
  }
  healthy=true;await advance(t.maximumRetry);
  const count=checks.length;await advance(t.regular-1);assert.equal(checks.length,count);
  await advance(1);assert.equal(checks.length,count+1);
});

test('a missing production root or unsupported package does not retry a permanent denial',async()=>{
  const {schedule,modes,checks,advance}=fixture(async()=>'success',async()=>null);
  await schedule.setOnline(true);await advance(t.regular*2);schedule.wake(true);await schedule.check();
  assert.deepEqual(modes,[false]);assert.deepEqual(checks,[]);
});

test('a new document revokes an inherited permit; missing acknowledgement keeps grants closed and visible as pending',async()=>{
  let ack=false;
  const {schedule,modes,checks,advance}=fixture(async()=>'success',
    async offline=>offline?(ack?'offline':undefined):7);
  await schedule.setOnline(false);
  assert(schedule.changingMode);assert.equal(schedule.networkPermit,undefined);
  await schedule.setOnline(true);
  assert.deepEqual(modes,[true,true]);assert.deepEqual(checks,[]);
  ack=true;await advance(2*t.minimum);
  assert.deepEqual(modes,[true,true,true,false]);
  assert.equal(schedule.networkPermit,7);assert.equal(schedule.changingMode,false);
  assert.deepEqual(checks,[2*t.minimum]);
});

test('an early timer in a retry window re-arms once without another request', async () => {
  const {schedule,checks,advance,timers}=fixture(async ()=>'failure');
  await schedule.setOnline(true);
  await setImmediate();
  await advance(t.minimum-1000);
  const pending=timers.values().next();
  assert(!pending.done);
  timers.delete(pending.value);
  pending.value.task();
  await schedule.check();
  assert.equal(timers.size,1);
  await advance(999);
  assert.deepEqual(checks,[0]);
  await advance(1);
  assert.deepEqual(checks,[0,t.minimum]);
  await schedule.setOnline(false);
  assert.equal(timers.size,0);
});
