"""Bind a physical Chromium-browser run, production asset snapshot and notation comparisons to HEAD.

Run from the repository root. The local working directory contains potentially private raw
Playwright reports. Only selected test measurements and synthetic screenshots are exported.
"""
import argparse
import collections
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path

# The immutable 0.6.0 collector defines stable case, fixture and asset identities.
# Keep imports from creating generated files in the archived evidence tree.
sys.dont_write_bytecode = True
baseline_script = Path(__file__).resolve().parents[1] / "integrated-audit/collect-browser.py"
spec = importlib.util.spec_from_file_location("dars_baseline_browser",baseline_script)
baseline_tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline_tools)
read, write, digest, hash_file, git = (getattr(baseline_tools,n) for n in ("read","write","digest","hash_file","git"))
manifest, passed, payloads, decoded = (getattr(baseline_tools,n) for n in ("manifest","passed","payloads","decoded"))
pair_index, canonical_math, previous_reference = (getattr(baseline_tools,n) for n in ("pair_index","canonical_math","previous_reference"))


def notation(rows, reference, baseline, build):
    base_pairs = pair_index(baseline["matrix"])
    locales = sorted(baseline["locales"])
    pairs = {(a, b) for a in locales for b in locales if a != b}
    assert pairs == set(base_pairs) and len(pairs) == 42
    math = pair_index(decoded(rows, "locale-transition-pair"))
    legacy_math = pair_index(reference["canonical_math"])
    science = pair_index(decoded(rows, "science-locale-transition"))
    finance = [row for group in decoded(rows, "finance-language-matrix") for row in group]
    product = collections.defaultdict(dict)

    def add_product(row, module):
        pair = (row["source"], row["target"])
        assert pair in pairs and module not in product[pair]
        assert re.fullmatch(r"[0-9a-f]{64}", row["proof_sha256"])
        product[pair][module] = {"module": module, **{k: v for k, v in row.items() if k not in ("source", "target")}}

    for group in decoded(rows, "formula-matrix"):
        for row in group:
            add_product(row, "formula-studio")
    for name in ["automation-locales.json", "math-notebook-locales.json"]:
        for group in decoded(rows, name):
            assert len(group["comparisons"]) == group["total"]
            for row in group["comparisons"]:
                add_product(row, group["module"])
    assert set(math) == set(legacy_math) == set(science) == set(product) == pairs
    assert len(finance) == 210
    matrix = []
    browser = next(iter(math.values()))["browser"]
    assert browser["channel"] in {"chrome","msedge"}
    for source, target in sorted(pairs):
        pair = (source, target)
        m, s = math[pair], science[pair]
        assert m["browser"] == browser and s["browser"] == browser["version"]
        assert canonical_math(m) == legacy_math[pair]["canonical_sha256"], pair
        row = {"source": source, "target": target,
               "mathematics": [{"module": v["module"], "operation": v["operation"], "request_sha256": v["requestSha256"],
                                "proof_sha256": v["proofSha256"], "earlier_normalized_input_and_result_match": True}
                               for v in m["modules"]],
               "finance": [{"module": v["module"], "complete_proof_equal": True} for v in finance if (v["from"], v["to"]) == pair],
               "science": [{"module": v["module"], "proof_sha256": v["proofSha256"], "complete_proof_equal": True} for v in s["checks"]],
               "productivity": [product[pair][k] for k in sorted(product[pair])]}
        for group in ["mathematics", "finance", "science", "productivity"]:
            assert sorted(v["module"] for v in row[group]) == sorted(v["module"] for v in base_pairs[pair][group])
        names = [v["module"] for group in ["mathematics", "finance", "science", "productivity"] for v in row[group]]
        assert len(names) == len(set(names)) == 25
        matrix.append(row)
    counts = {group: sum(len(row[group]) for row in matrix) for group in ["mathematics", "finance", "science", "productivity"]}
    assert counts == {"mathematics": 420, "finance": 210, "science": 294, "productivity": 126}
    return browser, {"schema": 1, "source_commit": build["source_commit"], "build_asset_set_sha256": build["asset_set_sha256"],
                     "locales": locales, "categories": counts, "directed_language_pairs": len(pairs), "modules": 25,
                     "unique_proof_comparisons": sum(counts.values()), "earlier_mathematics_inputs_and_results_match": 420,
                     "method": "Each module checks the original notation and deterministic calculation across all 42 ordered language pairs. Financial proofs are compared in full by the browser test. The digest of a multistep automation covers its flow, trace and outputs.",
                     "matrix": matrix}


def collect(args, build):
    previous_evidence = Path("evidence/objective-06")
    old_meta = read(previous_evidence / "integrated-audit" / "browser.json")
    reference = read(args.public / "chrome-0.6.0-reference.json")
    assert reference["source_commit"] == old_meta["source_commit"] and reference["raw_report_sha256"] == old_meta["playwright"]["report_sha256"]
    if args.previous_report.exists():
        assert previous_reference(args.previous_report, old_meta) == reference
    assert read(args.raw / "assets.json") == build
    report = read(args.raw / "playwright.json")
    rows = passed(report)
    old = {tuple(key) for key in reference["test_file_and_title"]}
    assert len(old) == 261 and len(rows)>len(old) and old <= rows.keys(), sorted(old - rows.keys())
    browser, matrix = notation(rows, reference, read(previous_evidence / "locale-transition-matrix.json"), build)
    screenshots = []
    captures = args.public / "browser-captures"
    captures.mkdir(exist_ok=True)
    for name, target in {"math-notebook-financial.png": "math-notebook.png", "formula-studio": "formula-studio.png",
                         "automation-preview.png": "automation-studio.png", "verified-investment": "intelligence-investment.png",
                         "reviewed-printed-expression": "reviewed-printed-expression.png"}.items():
        png, = payloads(rows, name)
        assert png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR"
        (captures / target).write_bytes(png)
        width, height = struct.unpack(">II", png[16:24])
        screenshots.append({"path": "browser-captures/" + target, "sha256": digest(png), "width": width, "height": height})
    stats = report["stats"]
    counts = dict(sorted(collections.Counter(file for file, title in rows).items()))
    node = (args.raw / "node.log").read_text(encoding="utf-8-sig")
    n = re.search(r"(?m)^(?:ℹ |# )?pass (\d+)\s*$", node)
    assert n and int(n[1]) >= old_meta["node"]["passed"]
    assert re.search(r"(?m)^(?:ℹ |# )?fail 0\s*$", node)
    offline = [json.loads(line) for line in (args.raw / "offline.log").read_text(encoding="utf-8-sig").splitlines() if line.startswith("{")]
    assert [(v["suite"], v["passed"], v["failed"]) for v in offline] == [("production-web-offline-and-lazy-locales", 10, 0), ("production-finance-offline", 5, 0)]
    science, = decoded(rows, "science-offline")
    assert len(science["modules"]) == len(science["proofHashes"]) == 7 and science["external"] == []
    matrix_path = args.public / "locale-transition-matrix.json"
    ai, = decoded(rows, "language-transitions")
    assert len(ai["pairs"]) == len(set(ai["pairs"])) == 42
    assert set(ai["pairs"]) == {row["source"]+" → "+row["target"] for row in matrix["matrix"]}
    assert ai["results"], "No replayed Intelligence outputs"
    matrix["intelligence_separate"] = ai
    write(matrix_path, matrix)
    write(args.public / "browser.json", {
        "schema": 1, **{k: v for k, v in build.items() if k != "assets"}, "asset_digest_method": old_meta["asset_digest_method"],
        "browser": browser, "source_scope": "Production build of the identified 0.6.1 source on physical Windows. The recorded channel distinguishes installed Edge and Chrome.",
        "playwright": {"started_utc": stats["startTime"], "duration_ms": stats["duration"], "passed": len(rows), "failed": 0, "skipped": 0, "flaky": 0,
                       "report_sha256": hash_file(args.raw / "playwright.json"), "suites": counts,
                       "inherited_0_6_0": {"mapped_and_passed": len(old), "earlier_report_sha256": reference["raw_report_sha256"],
                                           "public_reference": "chrome-0.6.0-reference.json"},
                       "new_cases": len(rows) - len(old)},
        "notation": {**matrix["categories"], "total": matrix["unique_proof_comparisons"], "receipt": matrix_path.name, "sha256": hash_file(matrix_path)},
        "standalone_offline": {"results": offline, "log_sha256": hash_file(args.raw / "offline.log")},
        "offline_science": science, "node": {"passed": int(n[1]), "log_sha256": hash_file(args.raw / "node.log")},
        "screenshots": screenshots, "synthetic_screenshot_inputs": True})
    print(browser, len(rows), "installed browser cases,", len(old), "inherited,", matrix["unique_proof_comparisons"], "notation checks,", n[1], "Node cases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["snapshot", "collect"])
    parser.add_argument("source", help="Full audited Git SHA")
    parser.add_argument("--raw", type=Path, default=Path("artifacts/objective-06/revision-01"))
    parser.add_argument("--public", type=Path, default=Path("evidence/objective-06/revision-01"))
    parser.add_argument("--previous-report", type=Path, default=Path("artifacts/objective-06/integrated-run/playwright.json"))
    arguments = parser.parse_args()
    assert re.fullmatch(r"[0-9a-f]{40}", arguments.source) and git("rev-parse", "HEAD") == arguments.source
    assert not git("status", "--porcelain", "--untracked-files=all", "--", "apps", "crates", "Cargo.toml", "Cargo.lock", "scripts", "tests", ".github/workflows/ci.yml", "community")
    assets = manifest(Path("apps/web/dist"))
    assert assets["wasm_count"] == 22
    if arguments.phase == "snapshot":
        arguments.raw.mkdir(parents=True, exist_ok=True)
        write(arguments.raw / "assets.json", assets)
        print("Source", assets["source_commit"], "asset digest", assets["asset_set_sha256"])
    else:
        collect(arguments, assets)
