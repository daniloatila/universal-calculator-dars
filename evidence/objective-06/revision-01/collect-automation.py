"""Extract synthetic flow proofs from a complete local Playwright JSON report and flow verifier output."""

import base64
import json
import re
import subprocess
import sys
from pathlib import Path


def specs(suite):
    yield from suite.get("specs", [])
    for nested in suite.get("suites", []):
        yield from specs(nested)


browser_path, flow_path, source = sys.argv[1:]
if not re.fullmatch("[0-9a-f]{40}", source):
    raise ValueError("Full audited source commit required")
subprocess.run(["git", "diff", "--quiet", source, "--", "apps/web/src", "apps/web/tests", "crates",
                "scripts/verify-automation-flows.mjs"], check=True)
report = json.loads(Path(browser_path).read_bytes())
flow = json.loads(Path(flow_path).read_bytes())
found = {}
cases = []
for spec in specs(report):
    if Path(spec["file"]).name != "automation-semantics.spec.ts":
        continue
    results = spec["tests"][0]["results"]
    assert len(results) == 1 and results[0]["status"] == "passed"
    cases.append(spec["title"])
    for item in results[0]["attachments"]:
        if item["name"] in {"currency-transfer.json", "irrational-transfer.json"}:
            found[item["name"]] = json.loads(base64.b64decode(item["body"], validate=True))
assert len(cases) == 4 and len(found) == 2 and not flow["external_requests"]
currency = found["currency-transfer.json"]
irrational = found["irrational-transfer.json"]
assert currency["verified"]["outputs"]["x"] == "660"
assert all(r["status"] == "failed" for r in currency["blocked"].values())
assert irrational["verified"]["outputs"]["relation"] == "unknown" and irrational["replay_equal"]
assert irrational["verified"]["outputs"]["within"] == "yes"
checks = flow["runs"]
assert checks["mixed_statistical_measures"] == "semantic_mismatch"
assert checks["cell_transfer"]["calendar"] == "2026-12-02" and checks["legacy_requires_migration"]
assert all(checks[name]["status"] == "verified" and checks[name]["historical_replay"]
           for name in ("finance", "business", "statistics", "science"))
data = {
    "source_commit": source, "browser_version": flow["browser"], "external_requests": flow["external_requests"],
    "scenarios": cases, "currency": currency, "irrational": irrational,
    "replayed_examples": {name: {key: checks[name][key] for key in
                                ("operations", "bytes_charged", "rows_charged", "proofs", "historical_replay")}
                          for name in ("finance", "business", "statistics", "science")},
    "controlled_checks": {key: checks[key] for key in
                          ("cell_transfer", "simulation_transfer", "mixed_statistical_measures",
                           "cumulative", "cumulative_rows", "request_expansion", "annotated_expansion",
                           "iterations", "cancel", "recovery", "legacy_requires_migration", "modified_history")}
}
out = Path(__file__).parent / "automation-after.json"
out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Collected four UI cases, four flow examples and bounded rejection/recovery receipts.")
