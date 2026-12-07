import assert from 'node:assert/strict';
import { test } from 'node:test';
import { calculationsActive, enterCalculation, getUpdateStatus, updateAction } from '../src/update-policy.ts';

test('admitted multi-step computation drains under an authenticated block, while new work waits',async()=>{
  let blocked=false;
  const calls:string[]=[];
  const recovery:Record<string,unknown>={state:'current',blocked:false,installed:'0.9.0',version:null,reason:null};
  const descriptor=Object.getOwnPropertyDescriptor(globalThis,'window');
  try{
    Object.defineProperty(globalThis,'window',{configurable:true,value:{
      location:new URL('https://tauri.localhost'),__TAURI_INTERNALS__:{ async invoke(_:string,args:{action:string}){
        calls.push(args.action);
        return blocked?{...recovery,epoch:'1',state:'mandatory',version:'0.9.1',blocked}:recovery;
      }},
    }});
    assert.equal(enterCalculation(),undefined);
    await updateAction('status',true);
    const group=new AbortController();
    const finish=enterCalculation(group.signal,true);
    assert(finish);assert(calculationsActive());
    blocked=true;
    await updateAction('check',false);
    assert(getUpdateStatus().blocked);
    assert.equal(enterCalculation(new AbortController().signal),undefined);
    const next=enterCalculation(group.signal);
    assert(next);
    await updateAction('install',false);
    assert.deepEqual(calls,['status','check']);
    next();finish();assert.equal(calculationsActive(),false);
    assert.equal(enterCalculation(group.signal),undefined);
    await updateAction('install',false);
    assert.deepEqual(calls,['status','check','install']);
    blocked=false;
    await updateAction('status',true);
    assert(getUpdateStatus().blocked,'a late unlocked snapshot for the same installed version cannot erase an authenticated floor');
    recovery.epoch='2';
    await updateAction('status',true);
    assert.equal(getUpdateStatus().blocked,false,'higher authenticated key epoch can withdraw the floor on the same installation');
    blocked=true;
    await updateAction('status',true);
    assert.equal(getUpdateStatus().blocked,false,'an older key epoch cannot reinstate a withdrawn floor');
    blocked=false;
    for (const state of ['installing','restarting','temporaryFailure']) {
      recovery.state=state;
      await updateAction('status',true);
      assert.equal(getUpdateStatus().blocked,false);
      assert.equal(enterCalculation(),undefined);
    }
    recovery.state='recovery';
    await updateAction('status',true);
    const resumed=enterCalculation();
    assert(resumed);resumed();
  }finally{
    blocked=false;recovery.state='current';await updateAction('status',true);
    if(descriptor)Object.defineProperty(globalThis,'window',descriptor);
    else Reflect.deleteProperty(globalThis,'window');
  }
});
