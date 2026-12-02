"""Collect current Chrome and Node regression, using the original suite identities."""
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
public = Path('evidence/objective-06/revision-02')
previous = public.with_name('revision-01')
raw = Path('artifacts/objective-06/revision-02')
spec = importlib.util.spec_from_file_location('browser_reference', previous/'collect-browser.py')
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)
read, write = reference.read, reference.write
phase, source = sys.argv[1:]
assert reference.git('rev-parse','HEAD') == source
assert not reference.git('status','--porcelain','--','apps','crates','Cargo.toml','Cargo.lock','scripts','tests','schemas','.github')
build = reference.manifest(Path('apps/web/dist'))
assert build['wasm_count'] == 22
if phase == 'snapshot':
    write(raw/'assets.json',build)
    print(source, build['asset_set_sha256'], build['files_count'])
    sys.exit()
assert phase == 'collect' and build == read(raw/'assets.json')
base = read(previous/'chrome-0.6.0-reference.json')
extension = read(public/'browser-0.6.1-reference.json')
previous_browser = read(previous/'browser.json')
assert extension['full_0_6_1_report_sha256'] == previous_browser['playwright']['report_sha256']
inherited = set(map(tuple, base['test_file_and_title'] + extension['additional_0_6_1_test_file_and_title']))
report = read(raw/'playwright.json')
rows = reference.passed(report)
assert len(inherited) == 267 and inherited <= rows.keys(), sorted(inherited - rows.keys())
browser, matrix = reference.notation(rows, base, read(previous/'locale-transition-matrix.json'), build)
assert browser['channel'] == 'chrome'
ai, = reference.decoded(rows,'language-transitions')
assert len(ai['pairs']) == 42 and set(ai['pairs']) == {x['source']+' → '+x['target'] for x in matrix['matrix']}
matrix['intelligence_separate'] = ai
write(public/'locale-transition-matrix.json',matrix)
science, = reference.decoded(rows,'science-offline')
assert len(science['modules']) == len(science['proofHashes']) == 7 and science['external'] == []
node = (raw/'node.log').read_text(encoding='utf-8-sig')
node_names = sorted(re.findall(r'^✔ (.+?) \([\d.]+ms\)\s*$', node, re.M))
assert len(node_names) == len(set(node_names))
n = int(re.search(r'^(?:ℹ |# )?pass (\d+)\s*$', node, re.M)[1])
assert n == len(node_names) and re.search(r'^(?:ℹ |# )?fail 0\s*$', node, re.M)
node_reference = read(public/'node-0.6.1-reference.json')
assert node_reference['report_sha256'] == previous_browser['node']['log_sha256']
assert len(node_reference['names']) == 100 and set(node_reference['names']) <= set(node_names)
offline = [json.loads(line) for line in (raw/'offline.log').read_text(encoding='utf-8-sig').splitlines() if line.startswith('{')]
assert [(v['passed'],v['failed']) for v in offline] == [(10,0),(5,0)]
write(public/'browser.json', {
    'source_commit':source, 'asset_set_sha256':build['asset_set_sha256'],'file_count':build['files_count'],
    'browser':browser,'playwright':{'passed':len(rows),'failed':0,'skipped':0,'flaky':0,
    'mapped_0_6_1':len(inherited),'new_cases':sorted([list(key) for key in rows.keys()-inherited]),
    'started_utc':report['stats']['startTime'],'duration_ms':report['stats']['duration'],'report_sha256':reference.hash_file(raw/'playwright.json')},
    'node':{'passed':n,'mapped_0_6_1':100,'added':sorted(set(node_names)-set(node_reference['names'])),
    'log_sha256':reference.hash_file(raw/'node.log')},'standalone_offline':{'results':offline},
    'offline_science':science,'language_proof_comparisons':matrix['unique_proof_comparisons'],
    'additional_intelligence_pairs':len(ai['pairs'])})
flow = read(raw/'flows.json')
limits = flow['runs']
assert flow['external_requests'] == 0
examples = {key:{field:limits[key][field] for field in ('status','operations','proofs','historical_replay','bytes_charged')} for key in ('finance','business','statistics','science')}
assert all(ex['status']=='verified' and ex['historical_replay'] for ex in examples.values())
assert (limits['cumulative'],limits['cumulative_rows'],limits['cancel'],limits['recovery']) == ('resource_budget','row_limit','cancelled','verified')
assert all(limits[k]['worker_requests']==0 for k in ('request_expansion','annotated_expansion'))
write(public/'automation-regression.json',{'source_commit':source,'external_requests':0,'replayed_examples':examples,
      'controlled_checks':{k:v for k,v in limits.items() if k not in examples}})
print('Chrome',len(rows),'Node',n,'mapped 267 and 100. Four flows replayed.')
