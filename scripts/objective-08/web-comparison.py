"""Check both published web builds and replay the late offline decision on the prior assets."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/objective-08"
OLD = OUT / "updater/web-pwa"
NEW = OUT / "updater/web-fix"


def load(path):
    return json.loads(path.read_bytes())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def files(folder):
    return {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file() and p.name != "source.json"}


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", help="Unpacked previous 0.9.1 Pages candidate")
    baseline = Path(parser.parse_args().baseline).resolve(strict=True)
    unpack = runpy.run_path(str(OLD / "verify-cache-transition.py"))["unpack"]
    raw = ROOT / "artifacts/objective-08"
    raw.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="policy-review-", dir=raw) as name:
        local = Path(name)
        before, after = local / "before", local / "after"
        prior = load(OLD / "public-publish.json")
        final = load(NEW / "public-publish.json")
        for record, folder in [(prior, before), (final, after)]:
            receipt = unpack(record["candidate_tree"], folder)
            assert receipt["source"] == record["source"]
            assert receipt["runtime_sha256"] == record["runtime"]["live_runtime_digest"]
        original, revised = files(before), files(after)
        assert len(original) == len(revised) == 114
        wasm = {k: v for k, v in original.items() if k.endswith(".wasm")}
        assert len(wasm) == 22 and wasm == {k: v for k, v in revised.items() if k.endswith(".wasm")}
        assert (baseline / "dars-worker.js").read_bytes()
        assert sha256((baseline / "dars-worker.js").read_bytes()).hexdigest() == load(NEW / "chrome.json")["prior_worker_sha256"]
        suite = "apps/web/tests/distribution.mjs"
        assert not git("diff", "--name-only", final["source"], "--", suite)
        failure = subprocess.run(["node", suite, "chrome", str(local / "unexpected-success.json")],
                                 cwd=ROOT, capture_output=True, env={
                                     **os.environ, "DARS_WEB_PREVIOUS_DIST": str(baseline),
                                     "DARS_WEB_DIST": str(before)})
        expected = "The new worker must honor a later offline decision"
        assert failure.returncode == 1 and expected.encode() in failure.stderr and b"false !== true" in failure.stderr
    source = final["source"]
    assert load(NEW / "ux/binding.json")["source"] == source
    assert load(NEW / "ux/comparison.json")["sameAuditImportsAndCatalogsExcludingBuildIdentifiers"]
    short = []
    for file, rec in [("short-screen-original", prior), ("short-screen", final)]:
        probe = load(OUT / "accessibility" / (file + ".json"))
        assert probe["source"] == rec["source"] and probe["runtime_sha256"] == rec["runtime"]["live_runtime_digest"]
        assert len(probe["subjects"]) == 12
        assert all([key["text"] for key in s["keys"]] == ["6","6*","6*7","42"] and not s["waiting"]
                   for s in probe["subjects"])
        short.append({"source": rec["source"], "evidence": "../../accessibility/" + file + ".json",
                      "cold_notices_without_replacement": sum(s["notice"] for s in probe["subjects"])})
    assert short[0]["cold_notices_without_replacement"] > 0 and short[1]["cold_notices_without_replacement"] == 0
    replay = {}
    for browser in ("chrome","msedge","firefox","webkit","cache-transition"):
        r = load(NEW / (browser + ".json"))
        assert r["worker_sha256"] == final["service_worker_sha256"] and r["results"]
        assert all(row["passed"] for row in r["results"]) and not r["external_origins"]
        assert not r["current_cold"]["spurious_update_panel"]
        replay[browser] = {"browser": r["browser"], "version": r["version"], "checks": len(r["results"])}
    result = {"source": source, "package_source": prior["source"], "test": suite,
              "test_git_blob": git("rev-parse", source + ":" + suite), "same_wasm_sha256": wasm,
              "changed_product_paths": git("diff", "--name-only", prior["source"], source, "--", "apps").splitlines(),
              "late_policy_control": {"target": prior["source"], "from": load(baseline / "source.json")["commit"],
                                      "platform": "Windows, Chrome", "assertion": expected,
                                      "actual_offline": False, "expected_offline": True, "exit": failure.returncode},
              "corrected_replays": replay, "cold_checks": short}
    (NEW / "comparison.json").write_text(json.dumps(result,indent=2) + "\n",encoding="utf8",newline="\n")
    print("Compared both web builds, reproduced the former failure and checked the new results.")


if __name__ == "__main__":
    main()
