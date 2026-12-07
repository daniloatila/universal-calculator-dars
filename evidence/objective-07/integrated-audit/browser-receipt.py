"""Extract public counts and validated proof digests from the complete local Chrome run."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OLD=ROOT/"evidence/objective-06"
OUT=Path(__file__).resolve().parent
raw=ROOT/"artifacts/objective-07"
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("previous_browser",OLD/"revision-01/collect-browser.py")
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
read=old.read
sha=sys.argv[1]
assets=old.manifest(ROOT/"apps/web/dist")
inputs=["apps/web","crates","Cargo.toml","Cargo.lock","rust-toolchain.toml","scripts/build-wasm.mjs","scripts/verify-automation-flows.mjs","tests"]
subprocess.run(["git","diff","--quiet",sha,"--",*inputs],cwd=ROOT,check=True)
assert not subprocess.check_output(["git","ls-files","--others","--exclude-standard","--",*inputs],cwd=ROOT)
assert assets["wasm_count"]==22
worker=old.hash_file(ROOT/"apps/web/dist/dars-worker.js")
assert worker==read(OUT.parent/"web-pwa/chrome.json")["worker_sha256"]
report=read(raw/"source-chrome.json")
rows=old.passed(report)
assert len(rows)==272 and all(report["stats"][k]==0 for k in ("unexpected","skipped","flaky"))
base=read(OLD/"revision-01/chrome-0.6.0-reference.json")
added=read(OLD/"revision-02/browser-0.6.1-reference.json")
prior=set(map(tuple,base["test_file_and_title"]+added["additional_0_6_1_test_file_and_title"]+read(OLD/"revision-02/browser.json")["playwright"]["new_cases"]))
assert len(prior)==272 and prior==set(rows)
browser,matrix=old.notation(rows,base,read(OLD/"revision-01/locale-transition-matrix.json"),assets)
ai,=old.decoded(rows,"language-transitions")
assert len(set(ai["pairs"]))==42 and matrix["unique_proof_comparisons"]==1050
receipts=read(raw/"source-flows.json")
assert receipts["external_requests"]==0
flows={}
for name in ["finance","business","statistics","science"]:
    row=receipts["runs"][name]
    assert row["status"]=="verified" and row["historical_replay"]
    flows[name]={k:row[k] for k in ("status","operations","proofs","historical_replay","bytes_charged")}
offline=[json.loads(l) for l in (raw/"source-offline.log").read_text(encoding="utf-8-sig").splitlines() if l.startswith("{")]
assert [(r["passed"],r["failed"]) for r in offline]==[(10,0),(5,0)]
node=(raw/"source-node.log").read_text(encoding="utf-8-sig")
assert re.search(r"(?m)^ℹ pass 123$",node) and re.search(r"(?m)^ℹ fail 0$",node)
def save(name,record):
    (OUT/name).write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
save("browser.json",{"source":sha,"worker_sha256":worker,"asset_set_sha256":assets["asset_set_sha256"],"browser":browser,
     "collection_checkout":assets["source_commit"],"verified_source_paths":inputs,
     "playwright":{"passed":len(rows),"failed":0,"flaky":0,"skipped":0,"previous_suite_identities_matched":len(prior),
                   "raw_report_sha256":old.hash_file(raw/"source-chrome.json"),"duration_ms":report["stats"]["duration"]},
     "locale_pairs":matrix["directed_language_pairs"],"locales":matrix["locales"],"compared_module_proofs":matrix["unique_proof_comparisons"],
     "categories":matrix["categories"],"additional_intelligence_language_pairs":len(ai["pairs"]),"historical_flows":flows,
     "recovery":receipts["runs"]["recovery"],"node_tests":123,"offline":offline})
