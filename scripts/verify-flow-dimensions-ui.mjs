import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';

const quantity = (value,unit) => ({value,unit});
const velocity = quantity('5','m/s');
const cases = [
  {id:'square_velocity', left:velocity, operator:'^', right:'2', unit:'m^2/s^2', expected:'25'},
  {id:'incorrect_square', left:velocity, operator:'^', right:'2', unit:'m/s^2', expected:null},
  {id:'travel_time', left:quantity('6','m'), operator:'/', right:quantity('2','m/s'), unit:'s', expected:'3'},
  {id:'incorrect_reciprocal', left:quantity('6','m'), operator:'/', right:quantity('2','m/s'), unit:'1/s', expected:null},
];

export async function runDimensionalCases(page, before=false, expectedEngineVersion=before?'0.6.1':'0.6.2') {
  const records={};
  for (const {id,left,operator,right,unit,expected} of cases) {
    const flow = {format:'dars-flow',version:2,id,inputs:{},steps:[{id:'result',op:'arithmetic',left,operator,right,unit}],outputs:['result']};
    await page.getByTestId('flow-editor').fill(JSON.stringify(flow));
    await page.getByTestId('flow-run').click();
    await page.getByTestId('flow-results').waitFor();
    const status=(await page.getByTestId('flow-status').innerText()).trim();
    const file=page.waitForEvent('download');
    await page.getByTestId('flow-proof').click();
    const bytes=await readFile(await (await file).path());
    const proof=JSON.parse(bytes);
    const valid=before ? expected===null : expected!==null;
    assert.equal(proof.status,valid?'verified':'failed',id);
    if (valid) {
      const amount = operator==='^'?'25':'3';
      assert.deepEqual(proof.outputs.result,{value:amount,unit});
      assert.equal(proof.values['/result/value'].transfer.unit,unit);
      assert.equal(proof.trace[0].proof.result,amount);
      assert.equal(proof.trace[0].proof.engine_version,expectedEngineVersion);
    } else {
      assert.equal(proof.error,'unit',id);
      assert.equal(proof.used.operations,1); // Counts the flow statement even if it rejects before dispatch.
      assert.equal(proof.trace[0]?.proof,undefined);
    }
    records[id]={status_message:status,export_sha256:createHash('sha256').update(bytes).digest('hex'),proof};
  }
  return records;
}
