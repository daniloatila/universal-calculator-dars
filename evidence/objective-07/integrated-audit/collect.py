"""Read the hosted regression results without publishing raw logs or runner paths."""
import argparse
from datetime import datetime, timedelta
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "evidence/objective-07"
PRIVATE = ROOT / "artifacts/objective-07"

def gh(*arguments):
    return subprocess.check_output(["gh", *map(str, arguments)], cwd=ROOT).decode("utf8", errors="replace")

def save(name, record, suffix=""):
    target=Path(name)
    name=target.stem+suffix+target.suffix
    (EVIDENCE / "integrated-audit" / name).write_text(json.dumps(record, indent=2, ensure_ascii=False)+"\n",encoding="utf8",newline="\n")

def step(lines, name):
    return "\n".join(re.sub(r"^.*?\d\d:\d\d:\d\d\.\d+Z ", "", line) for line in lines if "\t"+name+"\t" in line)

def objects(data):
    values = []
    for m in re.finditer(r"(?m)^\{", data):
        try:
            value = json.JSONDecoder().raw_decode(data[m.start():])[0]
        except ValueError:
            continue
        values.append(value)
    return values

def completed_job_log(run, job):
    """A finished job already exposes its raw log while sibling jobs wait for runners."""
    if run["status"] == "completed":
        return gh("run", "view", run["databaseId"], "--job", job["databaseId"], "--log")
    api = f"repos/daniloatila/universal-calculator-dars/actions/jobs/{job['databaseId']}"
    details = json.loads(gh("api", api))
    assert details["run_id"] == run["databaseId"] and details["head_sha"] == run["headSha"]
    assert details["conclusion"] == "success" and details["name"] == job["name"]
    steps = [s for s in details["steps"] if s["conclusion"] == "success"
             and s["name"] not in ("Set up job", "Complete job") and not s["name"].startswith("Post ")]
    raw = gh("api", "--allow-escape-sequences", api + "/logs").lstrip("\ufeff")
    rows = []
    index = -1
    for line in raw.splitlines():
        timestamp, _, message = line.partition(" ")
        if message.startswith("##[group]Run "):
            index += 1
            assert index < len(steps)
            step = steps[index]
            opened = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            tolerance = timedelta(seconds=3)
            assert datetime.fromisoformat(step["started_at"]) - tolerance <= opened <= datetime.fromisoformat(step["completed_at"]) + tolerance
        if index >= 0:
            rows.append(f"{job['name']}\t{steps[index]['name']}\t{line}")
    assert index + 1 == len(steps)
    return "\n".join(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("run", type=int)
    parser.add_argument("--archive-revision", action="store_true", help="Keep this additional run next to the package-source receipts")
    parser.add_argument("--jobs-only", action="store_true", help="Refresh the workflow status without replacing the regression receipt")
    args=parser.parse_args()
    suffix="-"+args.source[:7] if args.archive_revision else ""
    run=json.loads(gh("run","view",args.run,"--json","databaseId,headSha,url,attempt,status,conclusion,jobs"))
    assert run["headSha"]==args.source
    jobs={j["name"]:j for j in run["jobs"]}
    base=["verify (ubuntu-latest)","verify (windows-latest)","verify (macos-latest)","security"]
    public_jobs=[{k:j[k] for k in ["name","databaseId","url","status","conclusion","startedAt","completedAt"]} for j in jobs.values()]
    save("source-ci.json", {"source":args.source,"run":args.run,"url":run["url"],"attempt":run["attempt"],"status":run["status"],"conclusion":run["conclusion"],"jobs":public_jobs},suffix)
    for job in base:
        assert job in jobs,job
    if args.jobs_only:
        return
    assert jobs[base[0]]["conclusion"]=="success","The Ubuntu job must complete successfully before exporting its regression results"
    raw=completed_job_log(run,jobs[base[0]])
    (PRIVATE/f"{args.run}-ubuntu.log").write_text(raw,encoding="utf8")
    lines=raw.splitlines()
    oracle=objects(step(lines,"Verify advanced mathematics with independent references"))
    comparisons=objects(step(lines,"Compare native and WebAssembly against independent calculations"))
    records={r["suite"]:r for r in oracle+comparisons if "suite" in r}
    independent={r["suite"]:r["passed"] for r in oracle if "passed" in r and re.search("sympy|mpmath|python-integers|datetime-calendar-zoneinfo",r.get("suite",""))}
    modules=["scientific","algebra","calculus","linear_algebra","geometry","discrete-mathematics","programmer","converter","date-time"]
    parity={module:records[module+"-cli-wasm"]["passed"] for module in modules}
    assert sum(independent.values())==2355 and sum(parity.values())==305
    finance=[next(r[key] for r in oracle if cond(r)) for key,cond in [
        ("total",lambda r:r.get("status")=="pass" and "total" in r),
        ("total",lambda r:r.get("ok") and "total" in r),
        ("count",lambda r:r.get("ok") and "count" in r)]]
    assert sum(finance)==577
    semantic=records["financial-semantic-comparison"]
    bilateral=records["semantic-comparison-cli-wasm"]
    assert semantic["passed"]==bilateral["cases"]==84 and semantic["independent_proof_replays"]==bilateral["proof_replays"]==79
    chunks=records["statistics-probability-simulation-target-parity"]["modules"]["simulation"]["chunks"]
    data=records["data-lab-revision-contract"]
    assert len(chunks)==36 and data["passed"]==23 and data["native_wasm_request_comparisons"]==31
    for suite in oracle+comparisons:
        assert suite.get("failed",0)==0
    browser=step(lines,"Browser verification (Linux)")
    match=re.search(r"\b(272) passed\b",browser)
    node=re.search(r"(?m)^(?:ℹ |# )?pass (\d+)\s*$",step(lines,"Build WebAssembly and frontend"))
    assert match and node and int(node[1])>=122
    covs={}
    for key, title, suite in [("science","Measure scientific engine line coverage","science-rust-line-coverage"),("finance","Measure financial line coverage from tests and independent oracles","finance-line-coverage")]:
        cov=next(r for r in objects(step(lines,title)) if r.get("suite")==suite)
        assert cov["total"]==sum(r["total"] for r in cov["files"]) and cov["covered"]==sum(r["covered"] for r in cov["files"])
        assert cov["covered"]*100>cov["total"]*95
        covs[key]={k:cov[k] for k in ("covered","total","percent")}
    cli_step=objects(step(lines,"Verify distribution CLI, packaged SDK and locked component graph"))
    cli=next(r for r in cli_step if "posix_sigint" in r)
    assert cli["posix_sigint"] and cli["bounded_stdin"] and cli["operations"]==191
    wrappers=next(r for r in cli_step if r.get("offlineNpmInstall"))
    assert wrappers["vite"]["modifiedEngineRejected"] and wrappers["initialWasm"]==0
    save("regression.json",{"source":args.source,"run":args.run,"advanced_math_independent":independent,"math_cli_wasm":parity,
         "finance_independent":{"finance_loans":finance[0],"investment_business":finance[1],"tax":finance[2]},
         "financial_comparison":{"independent":semantic["passed"],"cli_wasm":bilateral["cases"],"replays":bilateral["proof_replays"]},
         "simulation_replays":len(chunks),"data_lab":{"groups":data["passed"],"native_wasm_requests":data["native_wasm_request_comparisons"]},
         "hosted_chromium":int(match[1]),"node":int(node[1]),"coverage":covs,"cli":cli,"installed_sdk":wrappers},suffix)
if __name__=="__main__":
    main()
