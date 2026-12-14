// Single-variable control. Re-render the same 32 rows on every keystroke.
// The production source tree stays unchanged.
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';

const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {build}=await import(pathToFileURL(require.resolve('vite')).href);
const root=fileURLToPath(new URL('../../apps/web/',import.meta.url));
const outDir=fileURLToPath(new URL('../../artifacts/objective-08/unmemoized-final/',import.meta.url));
let changes=0;
await build({root,build:{outDir,emptyOutDir:false},logLevel:'error',plugins:[{
  name:'history-control',enforce:'pre',
  transform(code,id){
    if(!id.replaceAll('\\','/').endsWith('/src/standard.tsx'))return;
    const start='const historyRows = useMemo(() =>';
    const end='}), [history, historyId, m.useHistory, format]);';
    assert(code.includes(start)&&code.includes(end));
    changes++;
    return code.replace(start,'const historyRows =').replace(end,'});');
  },
}]});
assert.equal(changes,1);
execFileSync(process.execPath,['apps/web/tests/history-profile.mjs',
  'artifacts/objective-08/history-control.json',outDir,'apps/web/dist'],{stdio:'inherit'});
