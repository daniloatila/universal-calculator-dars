"""Reconcile the hosted science coverage runs on the unchanged calculator."""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/objective-08"
REPO = "daniloatila/universal-calculator-dars"
STEP = "Measure scientific engine line coverage"


def capture(*args):
    return subprocess.check_output(args, cwd=ROOT, encoding="utf8")


def read_coverage(run, sha):
    info = json.loads(capture("gh", "run", "view", str(run), "-R", REPO,
                              "--json", "headSha,event,headBranch,conclusion,jobs"))
    assert info["headSha"] == sha and info["conclusion"] == "success"
    assert info["headBranch"] == "codex/objective-08-global-audit" and info["event"] == "push"
    job, = (j for j in info["jobs"] if j["name"] == "verify (ubuntu-latest)")
    assert job["conclusion"] == "success"
    step, = (s for s in job["steps"] if s["name"] == STEP)
    assert step["conclusion"] == "success"
    raw = capture("gh", "run", "view", str(run), "-R", REPO, "--job", str(job["databaseId"]), "--log")
    lines = "\n".join(re.sub(r"^.*?Z ", "", line, count=1) for line in raw.splitlines() if STEP in line)
    token = '"suite": "science-rust-line-coverage"'
    assert lines.count(token) == 1
    start = lines.rindex("{", 0, lines.index(token))
    record = json.JSONDecoder().raw_decode(lines[start:])[0]
    for key in ("total", "covered"):
        assert record[key] == sum(row[key] for row in record["files"])
    record["job_url"] = job["url"]
    record["run"] = run
    record["commit"] = sha
    return record, lines


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("verification_run", type=int)
    args = p.parse_args()
    identity = json.loads((OUT / "release-readiness/source-identity.json").read_bytes())
    source = identity["package_source"]
    run = args.verification_run
    head = capture("gh", "run", "view", str(run), "-R", REPO, "--json", "headSha", "--jq", ".headSha").strip()
    assert re.fullmatch(r"[0-9a-f]{40}", head)
    changed = capture("git", "diff", "--name-only", source, head).splitlines()
    assert changed == [".github/workflows/ci.yml", "scripts/objective-08/math/coverage.py"]
    before, previous = read_coverage(identity["ci"], source)
    after, current = read_coverage(run, head)
    assert "additional CLI requests:" not in previous
    match, = re.findall(r"Verified (\d+) additional CLI requests: (\{.*\})", current)
    count, outcomes = int(match[0]), ast.literal_eval(match[1])
    assert count == 179 and sum(outcomes.values()) == count
    prior = json.loads((OUT.parent / "objective-05/revision-01/coverage.json").read_bytes())
    assert before["total"] == after["total"]
    assert {f["path"]: f["total"] for f in before["files"]} == {f["path"]: f["total"] for f in after["files"]}
    assert before["target_percent"] == after["target_percent"] == prior["target_percent"]
    record = {
        "source": source, "verification_commit": head, "changed": changed,
        "method": "Ubuntu hosted LLVM line summaries with identical path and line denominators. Additional CLI requests can overlap other suites.",
        "reference": {key: prior[key] for key in ("source_commit", "covered", "total", "percent", "run_url")},
        "before": before, "after": after, "additional_cli_requests": count, "outcomes": outcomes,
        "additional_lines": after["covered"] - before["covered"],
        "preserves_reference_exact_ratio": after["covered"] * prior["total"] >= prior["covered"] * after["total"],
    }
    (OUT / "integrated-audit/extra-coverage.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf8", newline="\n")
    print(before["percent"], after["percent"], record["additional_lines"], record["preserves_reference_exact_ratio"])


if __name__ == "__main__":
    main()
