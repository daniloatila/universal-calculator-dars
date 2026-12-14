"""Summarize previously measured Windows sessions bound to the hosted executable."""
import hashlib
import json
from pathlib import Path
from statistics import median
import argparse

def get(p): return json.loads(Path(p).read_bytes())
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(path,data): path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("artifact",type=int)
    parser.add_argument("--run-attempt",type=int,default=1)
    args=parser.parse_args()
    source,art=args.source,str(args.artifact)
    root=Path("evidence/objective-08/integrated-audit")
    (root/"windows").mkdir(parents=True, exist_ok=True)
    artifacts=Path("artifacts/objective-08")
    pack=artifacts/f"windows-review-{int(art)}"
    data=artifacts/("physical-"+art)
    receipt=get(pack/"verified-provenance.json")
    hosted=get(pack/"package/provenance.json")
    assert receipt["artifact_id"]==args.artifact and receipt["run_attempt"]==int(hosted["run_attempt"])==args.run_attempt
    assert receipt["run_id"]==int(hosted["run_id"]) and receipt["commit"]==hosted["commit"]
    assert receipt["exe_sha256"]==hosted["sha256"] and receipt["packaged_wasm_receipt"]==hosted["packaged_wasm"]
    assert receipt["commit"]==source and receipt["exe_version"]=="1.0.0" and receipt["windows_job_conclusion"]=="success"
    assert receipt["exe_sha256"]==digest(pack/"package/dars-desktop.exe") and receipt["archive_sha256"]==digest(pack/"dars-windows-review.zip")
    base=get(data/"paired-desktop/baseline.json")
    current=get(data/"paired-desktop/candidate.json")
    previous=get("evidence/objective-07/revision-01/windows/hosted-executable.json")
    assert base["executableSha256"]==previous["exe_sha256"] and current["executableSha256"]==receipt["exe_sha256"]
    assert base["status"]==current["status"]=="complete" and base["webview"]==current["webview"]
    assert current["packagedWasmReadback"]==receipt["packaged_wasm_receipt"] and len(current["packagedWasmReadback"])==22
    historical,grants,fin,comparison=[get(data/f) for f in ["historical.json","native-grants.json","finance-offline.json","finance-comparison/after-windows.json"]]
    f=fin["candidate"]
    for row in (historical,grants):
        assert row["executableSha256"]==receipt["exe_sha256"] and row["executableVersion"]==receipt["exe_version"]
    assert f["status"]=="complete" and f["engineVersion"]==comparison["version"]==receipt["exe_version"]
    assert historical["passed"]==17 and historical["failed"]==0
    assert current["externalHttpRequests"]==f["externalHttpRequestsDuringAudit"]==comparison["externalHttpRequests"]==0
    assert len(current["moduleIds"])==len(set(current["moduleIds"]))==25
    assert len({row["id"] for row in current["modules"]})==7 and len(f["financeExamples"])==5
    assert comparison["historicalImportReproduced"] and comparison["remaining_processes"]==0
    assert comparison["executable_sha256"]==f["executableSha256"]==receipt["exe_sha256"]
    assert grants["trainedModel"] is False and grants["panelClosureCancelledInflightSocket"]
    assert all(v["phases"]["after_close"]["processesAtEnd"]==0 for v in (current,base,f))
    for w in (current["workers"],current["productivity"]["workers"],f["financeWorkers"]):assert w["opened"]==w["closed"] and w["opened"]>0
    update=current["updateInspection"]
    assert len(update["samplesMs"])==11 and update["status"]["installed"]==receipt["exe_version"]
    assert update["status"]["channel"]=="experimental" and update["status"]["blocked"] is False
    save(root/"windows/hosted-executable.json",receipt)
    save(root/"windows/physical-regression.json",{"source":source,"exe_sha256":receipt["exe_sha256"],"webview":current["webview"],
         "historical_passed":17,"historical_failed":0,"modules":current["moduleIds"],"offline_science":sorted({row["id"] for row in current["modules"]}),
         "offline_financial":list(f["financeExamples"]) if isinstance(f["financeExamples"],dict) else [row.get("module",row.get("id")) for row in f["financeExamples"]],
         "dimensional_cases":current["dimensionalCases"],"historical_comparison_replayed":True,"external_requests_observed":0,
         "science_workers":current["workers"],"productivity_workers":current["productivity"]["workers"],"finance_workers":f["financeWorkers"],
         "remaining_processes_after_close":{"baseline_pair":base["phases"]["after_close"]["processesAtEnd"],
           "candidate_pair":current["phases"]["after_close"]["processesAtEnd"],"finance":f["phases"]["after_close"]["processesAtEnd"],
           "finance_comparison":comparison["remaining_processes"]},"trained_model":False})
    def summary(r):
        idle=r["phases"]["standard_idle"]
        tree=idle["processMemory"]["tree"]
        memory={"tree_private_resident_p50_bytes":tree["privateWorkingSetBytes"]["p50"],
                "tree_private_commit_p50_bytes":tree["privateBytes"]["p50"],"tree_working_set_p50_bytes":tree["workingSetBytes"]["p50"],
                "tree_shared_working_set_sum_p50_bytes":tree["sharedWorkingSetBytes"]["p50"],
                "system_physical_in_use_delta_idle_minus_ambient_p50_bytes":idle["systemPhysicalBytes"]["p50"]-r["phases"]["ambient"]["systemPhysicalBytes"]["p50"]}
        return {"sha256":r["executableSha256"],"webview":r["webview"],"startup_to_result_ms":r["startupToCheckedStandardMs"],
                "standard_ui_ms":r["standardTimesMs"],"median_standard_ui_ms":median(r["standardTimesMs"]),"phases":r["phases"],
                "standard_idle_memory":memory,
                "remaining_processes":r["phases"]["after_close"]["processesAtEnd"],"descendants_cleared_ms":r["descendantsClearedAfterExitMs"]}
    save(root/"windows/physical-benchmark.json",{"baseline":summary(base),"candidate":summary(current),"offline_update_status_ipc":update,
         "note":"Physical-in-use delta subtracts the ambient median of the same run from its idle median. Private resident memory and private commit measure different resources. Summing working sets can count shared pages more than once. The whole-system delta includes other applications and cannot prove DARS increment alone."})

if __name__=="__main__": main()
