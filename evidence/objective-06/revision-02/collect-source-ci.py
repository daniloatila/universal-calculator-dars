"""Publish only selected results, test names and CI identities from a completed Actions run."""
import argparse
import json
import re
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('sha')
parser.add_argument('runid')
parser.add_argument('--platforms-only', action='store_true',
    help='Extract completed Ubuntu and Windows measurements while other jobs are pending.')
args = parser.parse_args()
sha, runid = args.sha, args.runid
root = Path('evidence/objective-06/revision-02')
private = Path('artifacts/objective-06/revision-02')
def gh(*args):
    return subprocess.check_output(['gh', *args]).decode('utf-8', errors='replace')
def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def successful_tests(log, step, component):
    tests = []
    for line in log.splitlines():
        if step not in line:
            continue
        m = re.search(r'\btest ('+component+r'::[A-Za-z0-9_:]+) \.\.\. ok\s*$', line)
        if m:
            tests.append(m[1])
    return sorted(set(tests))
info = json.loads(gh('run','view',runid,'--json','databaseId,headSha,createdAt,updatedAt,url,status,conclusion,attempt'))
assert info['headSha']==sha
if not args.platforms_only:
    assert info['conclusion']=='success' and info['status']=='completed'
jobs, history = {}, []
for attempt in range(1, info['attempt']+1):
    view = json.loads(gh('run','view',runid,'--attempt',str(attempt),'--json','headSha,conclusion,status,attempt,jobs'))
    assert view['headSha']==sha and view['attempt']==attempt
    entries, reused = [], []
    for j in view['jobs']:
        # GitHub can assign a new job ID to an earlier successful job on a selective
        # rerun. Identical execution timestamps show which job actually ran the tests.
        previous = jobs.get(j['name'])
        if previous and previous['conclusion']=='success' and all(
            previous[k]==j[k] for k in ('conclusion','startedAt','completedAt')
        ):
            reused.append({'name':j['name'], 'listed_job_id':j['databaseId'],
                           'executed_job_id':previous['databaseId'], 'executed_attempt':previous['attempt']})
            continue
        job = {k: j[k] for k in ('name','databaseId','url','startedAt','completedAt','status','conclusion')}
        job['attempt']=attempt
        if job['conclusion']=='cancelled':
            checks = json.loads(gh('api', f'repos/{{owner}}/{{repo}}/check-runs/{job["databaseId"]}/annotations'))
            messages = [item.get('message','') for item in checks]
            if any('not acquired by Runner of type hosted' in message for message in messages):
                job['runner_allocation']='GitHub reported that a hosted runner did not acquire this job.'
            if any('capacity constraints' in message for message in messages):
                job['hosted_capacity_notice']=True
        jobs[j['name']]=job
        entries.append(job)
    history.append({'attempt':attempt,'status':view['status'],'conclusion':view['conclusion'],'jobs':entries,'carried_forward':reused})
assert {j['name'] for j in jobs.values()}=={'security','verify (windows-latest)','verify (macos-latest)','verify (ubuntu-latest)'}
required_jobs = ['verify (windows-latest)','verify (ubuntu-latest)'] if args.platforms_only else jobs
assert all(jobs[name]['conclusion']=='success' for name in required_jobs)
logs = {}
for platform in ['windows','ubuntu']:
    job = jobs[f'verify ({platform}-latest)']
    jid = str(job['databaseId'])
    raw_path = private / f'{runid}-{platform}.log'
    logs[platform]=gh('run','view',runid,'--attempt',str(job['attempt']),'--job',jid,'--log')
    raw_path.write_text(logs[platform], encoding='utf-8')
credential = successful_tests(logs['windows'],'Verify Windows release lint and credential round trip','credentials')
sensors = successful_tests(logs['windows'],'Build the Windows and macOS desktop targets','capabilities')
assert len(credential)==2 and len(sensors)==5, (credential,sensors)
broker = successful_tests(logs['windows'],'Verify Windows release lint and credential round trip','intelligence')
broker_source = subprocess.check_output(['git', 'show', sha + ':apps/desktop/src/intelligence_tests.rs'], text=True)
expected_broker = re.findall(r'#\[(?:tokio::)?test\]\s+(?:async )?fn (\w+)\(', broker_source)
assert expected_broker and {item.split('::')[-1] for item in broker} == set(expected_broker)
linux_text='\n'.join(re.sub(r'^.*?\d\d:\d\d:\d\d\.\d+Z ', '', ln)
                     for ln in logs['ubuntu'].splitlines() if 'Measure scientific engine line coverage\t' in ln)
suite=linux_text.index('"suite": "science-rust-line-coverage"')
coverage,_ = json.JSONDecoder().raw_decode(linux_text[linux_text.rindex('{',0,suite):])
assert sum(row['covered'] for row in coverage['files']) == coverage['covered']
assert sum(row['total'] for row in coverage['files']) == coverage['total']
assert coverage['covered'] <= coverage['total'] and coverage['total'] > 5000 and 100 * coverage['covered'] > 95 * coverage['total']
optimization = [r for r in coverage['files'] if r['module'] == 'optimization']
assert optimization
optimization_covered = sum(r['covered'] for r in optimization)
optimization_total = sum(r['total'] for r in optimization)
coverage['optimization'] = {'covered': optimization_covered, 'total': optimization_total,
                            'uncovered': optimization_total - optimization_covered,
                            'percent': round(100*optimization_covered/optimization_total, 2),
                            'tracking': 'File-level gaps are reported in files. See the defensive paths documented in Objective 05 revision 01.'}

found = [int(v) for line in logs['ubuntu'].splitlines() if 'Browser verification (Linux)' in line
         for v in re.findall(r'\b(\d+) passed\b', line)]
assert found and max(found)>=267, ('Expected inherited and revision browser assertions',found)
chromium=max(found)
save(private/'completed-platforms.json' if args.platforms_only else root/'ci.json',{
    **info, 'jobs':list(jobs.values()), 'attempts':history,
    'windows_credential_checks':credential, 'windows_capability_checks':sensors,
    'windows_intelligence_tests':broker,
    'ubuntu_chromium_passed':chromium,'hosted_scientific_line_coverage':{k:v for k,v in coverage.items() if k!='files'},
})
save(root/'coverage.json',{**coverage,'source_commit':sha,'run_url':info['url']})
print(info['url'], 'completed checks:', ', '.join(required_jobs), 'Windows',len(credential),len(sensors),'Ubuntu',chromium,coverage['percent'])
