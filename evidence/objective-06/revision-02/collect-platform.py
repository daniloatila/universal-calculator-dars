"""Collect sanitized observations from the two export tests and the audited Windows package."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

root = Path('evidence/objective-06/revision-02')
raw = Path('artifacts/objective-06/revision-02')
previous = root.parent / 'revision-01'
def read(path):
    return json.loads(path.read_bytes())
def save(file, data):
    (root/file).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def bundle_sha(folder):
    assets = [{'path': p.relative_to(folder).as_posix(), 'sha256': sha(p)} for p in folder.rglob('*') if p.is_file()]
    assets.sort(key=lambda a:a['path'])
    return hashlib.sha256(json.dumps(assets,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def edge_report(report):
    stats = report['stats']
    assert stats['expected'] == 3 and not any(stats[k] for k in ['unexpected','flaky','skipped'])
    observations = {}
    for suite in report['suites']:
        for spec in suite['specs']:
            assert spec['ok'] and len(spec['tests']) == 1
            test = spec['tests'][0]
            assert len(test['results']) == 1 and test['results'][0]['status'] == 'passed'
            for att in test['results'][0]['attachments']:
                if att['name'] not in ('date-time-zone-proof','integrated-standard-proof'): continue
                evidence = json.loads(base64.b64decode(att['body'],validate=True))
                assert not evidence['externalRequests']
                assert set(evidence['browserUi']) <= {'edge://downloads-hub','edge://resources','edge://fileicon'}
                observations[att['name']] = evidence
            if spec['file'].endswith('export-network.spec.ts'):
                observations['intercepted_external_request_control'] = {
                    'observed': 'https://export-observer.invalid',
                    'transport':'Intercepted and aborted locally before network transmission.'
                }
    assert len(observations) == 3
    return {'start_utc':stats['startTime'],'passed':stats['expected'],'failed':stats['unexpected'],'observations':observations}

def collect_edge(source, version):
    baseline = read(previous/'browser.json')
    original = raw/'original-dist'
    assert bundle_sha(original) == baseline['asset_set_sha256']
    data = {'source_commit':source,'browser':{'channel':'msedge','version':version},
            'method':'Installed Edge on physical Windows. The context-level request recorder accepts same-origin app HTTP(S) and attributes a small list of internal WebUI requests to the separate privileged downloads frame. Other requests, including unknown or worker-initiated foreign requests, are reported. Only scheme, authority and counts leave the raw run.',
            'earlier_unattributed_run':'../revision-01/edge-first-run.json'}
    for label,folder in [('original',original),('candidate',Path('apps/web/dist'))]:
        report = raw/('edge-'+label+'-bundle.json')
        data[label] = {**edge_report(read(report)),'raw_report_sha256':sha(report),'asset_set_sha256':bundle_sha(folder),
                       'product_source_commit':baseline['source_commit'] if label=='original' else source}
    assert data['candidate']['asset_set_sha256'] != baseline['asset_set_sha256']
    save('edge-exports.json',data)

def collect_windows(source, receipt_path):
    package = read(receipt_path)
    assert package['commit'] == source and package['exe_version']=='0.6.2' and package['windows_job_conclusion']=='success'
    exe = receipt_path.parent/'package'/'dars-desktop.exe'
    assert sha(exe) == package['exe_sha256'] and sha(receipt_path.parent/'dars-windows-review.zip') == package['archive_sha256']
    files = {'paired-baseline':raw/'paired-desktop/baseline.json','paired-candidate':raw/'paired-desktop/candidate.json',
             'historical':raw/'historical.json','native-grants':raw/'native-grants.json','finance':raw/'finance-offline.json',
             'comparator':raw/'finance-comparison/after-windows.json'}
    base, current, historical, grants, finance, comparator = [read(f) for f in files.values()]
    older = read(previous/'windows-artifact.json')
    assert base['executableSha256'] == older['exe_sha256']
    assert base['status'] == current['status'] == 'complete'
    assert base['webview'] == current['webview'] and current['packagedWasmReadback'] == package['packaged_wasm_receipt']
    assert package['packaged_wasm_receipt_count']==22 and len(current['moduleIds'])==len(set(current['moduleIds']))==25
    assert historical['passed']==17 and historical['failed']==0
    assert current['externalHttpRequests']==0 and all(v['phases']['after_close']['processesAtEnd']==0 for v in (current,base))
    assert len(current['modules'])==11 and len(set(v['id'] for v in current['modules']))==7
    assert len(current['dimensionalCases'])==4
    for name,case in current['dimensionalCases'].items():
        proof=case['proof']
        if name.startswith('incorrect_'):
            assert proof['status']=='failed' and proof['error']=='unit' and not any('proof' in stage for stage in proof['trace'])
        else:
            expected={'square_velocity':('25','m^2/s^2'),'travel_time':('3','s')}[name]
            assert proof['status']=='verified' and proof['outputs']['result']==dict(zip(('value','unit'),expected))
            assert proof['trace'][0]['proof']['engine_version']=='0.6.2'
    assert current['productivity']['intelligence']['provider_mode']=='disabled'
    assert current['intelligenceLocal']['externalProviderCalls']==0 and grants['trainedModel'] is False
    assert grants['panelClosureCancelledInflightSocket'] and grants['malformedProposalDeclined']
    f = finance['candidate']
    assert finance['status']=='candidate_only' and len(f['financeExamples'])==5 and f['engineVersion']=='0.6.2'
    assert f['externalHttpRequestsDuringAudit']==comparator['externalHttpRequests']==0
    assert f['executableSha256']==current['executableSha256']==comparator['executable_sha256']==package['exe_sha256']
    assert comparator['historicalImportReproduced'] and comparator['retainedAfterSwitch'] and comparator['remaining_processes']==0
    for v in (current['workers'], current['productivity']['workers'], f['financeWorkers']):
        assert v['opened']==v['closed'] and v['opened']>0
    save('windows-artifact.json',package)
    save('windows-dimensional-proofs.json',{
        'source_commit':source,'executable_sha256':package['exe_sha256'],'cases':current['dimensionalCases']})
    save('windows-regression.json',{
        'audited_source_commit':source,'run_id':package['run_id'],'artifact_id':package['artifact_id'],
        'executable_sha256':package['exe_sha256'],'webview2':current['webview'],
        'passed':historical['passed'],'failed':historical['failed'],'modules':len(current['moduleIds']),'module_ids':current['moduleIds'],
        'packaged_wasm_matched':len(current['packagedWasmReadback']),'offline_finance':len(f['financeExamples']),
        'financial_cases':[{k:v[k] for k in ('module','operation','checked')} for v in f['financeExamples']],
        'offline_science':len(set(v['id'] for v in current['modules'])),'scientific_cases':current['modules'],
        'finance_comparator':{'historical_import':comparator['historicalImportReproduced'],'retained_after_switch':comparator['retainedAfterSwitch']},
        'dimensional_proofs':'windows-dimensional-proofs.json','productivity':current['productivity'],'native_synthetic_grant_controls':grants,
        'workers':{'science':current['workers'],'finance':f['financeWorkers'],'productivity':current['productivity']['workers']},
        'observed_external_webview_http':current['externalHttpRequests'],'host_descendants_remaining':current['phases']['after_close']['processesAtEnd'],
        'raw_receipts_sha256':{key:sha(path) for key,path in files.items()}})

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('edge','windows'))
    parser.add_argument('source')
    parser.add_argument('receipt_or_browser_version')
    args=parser.parse_args()
    assert subprocess.check_output(['git','rev-parse',args.source+'^{commit}'],text=True).strip()==args.source
    if args.phase=='edge':
        collect_edge(args.source,args.receipt_or_browser_version)
    else:
        collect_windows(args.source,Path(args.receipt_or_browser_version))
