"""Bind a measured 1.0.0 regression to its Git checkout and original case identities."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
LOCAL = ROOT / "artifacts/objective-08"
HISTORICAL = ROOT / "evidence/objective-07"
PREVIOUS = ROOT / "evidence/objective-06"


def read(path):
    return json.loads(path.read_bytes())


def save(name, record):
    (OUT / name).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def module(file):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(file.stem, file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def run(*args):
    return subprocess.check_output(args, cwd=ROOT)


def local_browser(source):
    audit = module(PREVIOUS / "revision-01/collect-browser.py")
    report = read(LOCAL / "chrome.json")
    rows = audit.passed(report)
    assert all(report["stats"][key] == 0 for key in ("unexpected", "skipped", "flaky"))
    base = read(PREVIOUS / "revision-01/chrome-0.6.0-reference.json")
    additional = read(PREVIOUS / "revision-02/browser-0.6.1-reference.json")
    historical = set(map(tuple, base["test_file_and_title"]
                          + additional["additional_0_6_1_test_file_and_title"]
                          + read(PREVIOUS / "revision-02/browser.json")["playwright"]["new_cases"]))
    assert len(historical) == 272 and historical.issubset(rows)
    assets = audit.manifest(ROOT / "apps/web/dist")
    assert assets["wasm_count"] == 22
    browser, matrix = audit.notation(rows, base, read(PREVIOUS / "revision-01/locale-transition-matrix.json"), assets)
    intelligence, = audit.decoded(rows, "language-transitions")
    assert matrix["unique_proof_comparisons"] == 1050 and len(set(intelligence["pairs"])) == 42
    flows = read(LOCAL / "flows.json")
    assert flows["external_requests"] == 0 and all(row["status"] == "verified" and row["historical_replay"]
        for row in (flows["runs"][key] for key in ("finance", "business", "statistics", "science")))
    offline = [json.loads(line) for line in (LOCAL / "offline.log").read_text(encoding="utf-8-sig").splitlines()
               if line.startswith("{")]
    assert [(row["passed"], row["failed"]) for row in offline] == [(10, 0), (5, 0)]
    node = (LOCAL / "node.log").read_text(encoding="utf-8-sig")
    count = re.search(r"(?m)^(?:ℹ |# )pass (\d+)$", node)
    assert count and int(count[1]) >= 123 and re.search(r"(?m)^(?:ℹ |# )fail 0$", node)
    save("browser.json", {"source":source, "browser":browser, "runtime":assets["asset_set_sha256"],
         "worker_sha256":audit.hash_file(ROOT/"apps/web/dist/dars-worker.js"), "tests_passed":len(rows),
         "previous_identities_verified":len(historical), "node_passed":int(count[1]),
         "raw_sha256":audit.hash_file(LOCAL/"chrome.json"), "locales":matrix["locales"],
         "module_language_checks":matrix["unique_proof_comparisons"], "locale_categories":matrix["categories"],
         "intelligence_language_checks":len(set(intelligence["pairs"])), "offline":offline,
         "flows":{name:flows["runs"][name]["status"] for name in ("finance","business","statistics","science")}})


def formats(source):
    # Keep the relative module imports in the versioned 0.6.2 oracle valid.
    staged = ROOT / "artifacts/objective-08/format-replay-100"
    staged.mkdir(exist_ok=True, parents=True)
    original = (PREVIOUS/"revision-02/collect-dimensional.mts").read_text(encoding="utf8")
    expected = "engine_version==='0.6.2'"
    assert original.count(expected) == 2
    script = staged / "oracle.mts"
    script.write_text(original.replace(expected, "engine_version==='1.0.0'"), encoding="utf8")
    run("node", "--experimental-strip-types", script, source, staged/"dimensions.json")
    dimensions = read(staged/"dimensions.json")
    financial = json.loads(run("node", "--experimental-strip-types", PREVIOUS/"revision-01/verify-finance-transfers.mjs"))
    assert len(dimensions["verified"]) == 17 and len(dimensions["rejected"]) == 13
    assert financial["total_top_level_projections"] == 306 and financial["valid_recipes"] == 108
    assert dimensions["cli_sha256"] == financial["release_cli_sha256"]
    save("current-formats.json", {"source":source, "cli_sha256":dimensions["cli_sha256"], "valid_plans":17,
         "invalid_plans":13, "targeted_node_passed":dimensions["targeted_tests_passed"],
         "financial_projections":306, "valid_recipes":108, "fixtures_sha256":financial["fixtures_sha256"]})


def hosted(source, run_id):
    assert run_id
    identity = read(OUT.parent / "release-readiness/source-identity.json")
    assert source in {identity["package_source"], identity["web_source"]}
    prefix = "web-" if source == identity["web_source"] else ""
    audit = module(HISTORICAL / "integrated-audit/collect.py")
    audit.PRIVATE = LOCAL
    audit.save = lambda name, record, suffix="": save(prefix + name, record)
    sys.argv = [sys.argv[0], source, str(run_id)]
    audit.main()
    regression = read(OUT / (prefix + "regression.json"))
    assert regression["cli"]["version"] == regression["installed_sdk"]["version"] == "1.0.0"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("browser","formats","hosted"))
    parser.add_argument("source")
    parser.add_argument("run", nargs="?", type=int)
    args = parser.parse_args()
    assert re.fullmatch("[0-9a-f]{40}", args.source)
    assert read(ROOT / "apps/desktop/tauri.conf.json")["version"] == "1.0.0"
    inputs = ["apps/web", "crates", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "schemas", "tests", "scripts", ":(exclude)scripts/objective-08"]
    run("git", "diff", "--quiet", args.source, "--", *inputs)
    assert not run("git", "ls-files", "--others", "--exclude-standard", "--", *inputs)
    if args.suite == "hosted":
        hosted(args.source, args.run)
    elif args.suite == "browser":
        local_browser(args.source)
    else:
        formats(args.source)
