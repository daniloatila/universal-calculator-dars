"""Collect the individual verified artifact and package hashes into one review index."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def read(rel):
    return json.loads((ROOT/rel).read_bytes())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("source")
args=parser.parse_args()
entries=[]
historical={}
for group in ("windows","linux","macos","android","ios-ipados"):
    for p in sorted((ROOT/group).rglob("*.json")):
        r=read(p.relative_to(ROOT))
        if not all(key in r for key in ("artifact_id","target","archive_digest_github","files")):continue
        entry={"platform":r["target"],"source":r["commit"],"job":r["job"],"result":r["conclusion"],
                "receipt":p.relative_to(ROOT).as_posix(),"archive_id":r["artifact_id"],"archive_digest":r["archive_digest_github"],
                "github_archive":r["run"]+"/artifacts/"+str(r["artifact_id"]),
                "packages":[f for f in r["files"] if f["name"].lower().endswith((".exe",".msi",".zip",".dmg",".appimage",".deb",".rpm",".apk",".aab",".ipa",".tar.gz"))]}
        if p == ROOT/group/(r["target"]+".json"):
            entries.append(entry)
        else:
            historical.setdefault(r["artifact_id"],entry)
web=read("web-pwa/public-demo.json")
pages=read("web-pwa/public-publish.json")
assert web["source"]==pages["source"] and web["artifact_sha256"]==pages["archive_digest"] and web["service_worker_sha256"]==pages["service_worker_sha256"]
windows=read("updater/physical-provenance.json")
sdk=read("sdk/verification.json")
result={"schema":1,"audited_source":args.source,"native_candidate_artifacts":entries,"public_demo":pages,
        "historical_native_artifacts":[record for key,record in historical.items()
                                      if key not in {r["archive_id"] for r in entries}],
        "physical_test_installers":{"checkout":windows["checkout_commit"],"packages":windows["files"],"receipt":"updater/physical-provenance.json"},
        "developer_packages":sdk["packages"],"sdk_probe":"sdk/verification.json","registry_publication":False,
        "dependency_inventories":[{"file":p.relative_to(ROOT).as_posix(),"sha256":digest(p)} for p in sorted((ROOT/"sbom").glob("*.cdx.json"))],
        "attestation_scope":"GitHub candidate artifact subjects are distinct from locally packaged SDK archives or physical test installers."}
attestations=[]
verified={}
for proof in sorted((ROOT/"provenance").glob("native-*.json")):
    receipt=read(proof.relative_to(ROOT))
    subjects=receipt["verified_packages"]
    assert subjects and len({r["artifact"] for r in subjects})==len(subjects)
    attestations.append({"source":receipt["source"],"run":receipt["run"],
                         "verified_native_packages":len(subjects),"archives":len(receipt["native_archives"]),
                         "receipt":proof.relative_to(ROOT).as_posix(),"receipt_sha256":digest(proof)})
    for subject in subjects:
        key=(receipt["run"],receipt["source"],subject["artifact"],subject["sha256"])
        verified[key]=proof.relative_to(ROOT).as_posix()
result["verified_native_attestations"]=attestations
for entry in entries:
    run=int(entry["job"].split("/runs/")[1].split("/")[0])
    for package in entry["packages"]:
        path="candidate-"+entry["platform"]+"/"+package["name"]
        package["attestation_receipt"]=verified.get((run,entry["source"],path,package["sha256"]))
review=ROOT/"windows/hosted-executable.json"
if review.is_file():
    r=read(review.relative_to(ROOT))
    result["windows_review_executable"]={k:r[k] for k in ("artifact_id","commit","run_id","archive_sha256","exe_sha256","exe_version")}
if not entries:raise RuntimeError("No native package receipts were found")
(ROOT/"artifact-manifest.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
