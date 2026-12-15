"""Check source identities before assembling a review-only delivery ledger."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/objective-08"


def read(name):
    return json.loads((OUT / name).read_bytes())


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf8", newline="\n")


def safari_checks(identity, pages):
    """Bind each retained XCTest trace and screenshot to the tested Pages inventory."""
    history = read("accessibility/safari-attempts.json")
    assert history["pages"] == pages["published_commit"] == identity["development_demo_commit"]
    assert history["product_web"] == identity["web_source"]
    attempts = history["attempts"]
    assert len({(a["workflow"], a["attempt"]) for a in attempts}) == len(attempts)
    assert attempts[-1]["harness"] == identity["short_screen_harness"]
    assert attempts[-1]["workflow"] == identity["short_screen_run"]
    traces = []
    for row in attempts:
        if "evidence" not in row:
            assert row["conclusion"] != "success" and not row["touch_attempted"]
            if "screenshot" in row:
                image = OUT / "accessibility" / row["screenshot"]
                assert sha256(image.read_bytes()).hexdigest() == row["screenshot_sha256"]
            continue
        path = "accessibility/" + row["evidence"]
        trace = read(path)
        assert trace["run"] == row["workflow"] and trace["attempt"] == row["attempt"]
        assert trace["url"] == row["url"] and trace["url"].endswith(f'/job/{row["job"]}')
        assert trace["harness"] == row["harness"] and trace["source"] == history["product_web"]
        assert trace["pages"] == history["pages"] and trace["files"] == pages["runtime"]["live_runtime_files"]
        assert trace["runtime_sha256"] == pages["runtime"]["live_runtime_digest"]
        image = OUT / "accessibility" / row["screenshot"]
        assert sha256(image.read_bytes()).hexdigest() == trace["screenshot_sha256"]
        for item in trace.get("frames", []):
            assert item["name"] in ("readback", "first", "settled")
            path_png = OUT / "accessibility" / ("dars-" + item["name"] + ".png")
            assert sha256(path_png.read_bytes()).hexdigest() == item["sha256"]
        assert trace["success"] is (row["conclusion"] == "success")
        if trace["success"]:
            assert trace["exit"] == 0 and trace["readback"] == ["6", "6*", "6*7", "42"]
            assert [r["key"] for r in trace["observations"] if r["hittable"]] == ["6", "Multiply", "7", "Calculate"]
        traces.append({"evidence": path, "success": trace["success"], "readback": trace["readback"]})
    return {"history": "accessibility/safari-attempts.json", "simulator_only": True, "traces": traces}


def main():
    if not __debug__:
        raise RuntimeError("Enable validation assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", action="store_true")
    options = parser.parse_args()
    identity = read("release-readiness/source-identity.json")
    source = identity["package_source"]
    web_source = identity["web_source"]
    changed = subprocess.check_output(["git", "diff", "--name-only", source, web_source, "--", "apps",
                                       "crates", "sdk", "schemas", "Cargo.lock", "Cargo.toml",
                                       "rust-toolchain.toml", "scripts/distribution", "tests"], cwd=ROOT)
    assert changed.decode().splitlines() == ["apps/web/offline-worker.js", "apps/web/src/offline.ts",
                                             "apps/web/tests/distribution.mjs"]
    subprocess.run(["git", "diff", "--exit-code", web_source, "--", "apps", "crates", "Cargo.toml",
                    "Cargo.lock", "rust-toolchain.toml", "sdk", "schemas"], cwd=ROOT, check=True)
    approval = read("acceptance.json")
    assert source == approval["audited_source_commit"] and approval["score"] is None
    assert all(read(row["record"])["status"] == "APPROVED" for row in approval["prior"])
    assert len(approval["prior"]) == 7 and not approval["launch_authorized"]
    assert not read("release-blockers.json")["stable_authorized"]
    assert sum(category["maximum"] for category in approval["rubric"]) == 100
    tests = read("integrated-audit/tests.json")
    assert tests["source"] == tests["windows_source"] == tests["linux_source"] == source
    assert sum(x["historical_positions"] for x in tests["mapping"]) == tests["positions"] == 602
    for suite in tests["mapping"]:
        suite["evidence"] = "integrated-audit/" + suite["evidence"]
        assert (OUT / suite["evidence"]).is_file()
    tests["receipts"] = {}
    for path, passed in [("mathematical-audit/native.json", 925),
                         ("mathematical-audit/wasm.json", 925),
                         ("mathematical-audit/workspaces.json", 29),
                         ("cli-sdk/sdk/browser.json", 191)]:
        data = read(path)
        assert data["commit"] == source and data["passed"] == passed
        tests["receipts"][path] = passed
    native = read("mathematical-audit/native.json")
    wasm = read("mathematical-audit/wasm.json")
    assert native["vectors_sha256"] == wasm["vectors_sha256"]
    assert native["cli_sha256"] == wasm["cli_sha256"] == read("integrated-audit/historical-native.json")["cli_sha256"]
    assert not (native["sources_modified_since_commit"] or wasm["sources_modified_since_commit"])
    assert len(set(native["case_ids"])) == 925
    assert len(tests["modules"]) == 25 and wasm["identical"] == 913
    assert read("cli-sdk/identity.json")["matching_operation_descriptors"] == 191
    rust = read("cli-sdk/sdk/rust.json")
    js = read("cli-sdk/sdk/browser.json")
    assert rust["commit"] == source and sum(rust["matching_source_files"].values()) == 85
    assert rust["matched_proofs"] == js["proof_round_trips"] == read("cli-sdk/cli/verification.json")["operations"] == 191
    assert not js["external_requests"] and js["strict_typecheck"]
    tests["catalog"] = {"cli": 191, "rust_sdk": 191, "browser_sdk": 191,
                        "evidence": "cli-sdk/README.md"}
    cases = read("integrated-audit/case-ids.json")
    assert cases["source"] == source
    tests["local_suite_sizes"] = {k: len(v) for k, v in cases.items() if isinstance(v, list)}
    ux = read("accessibility/audit.json")
    assert ux["worker"] == read("integrated-audit/browser.json")["worker_sha256"]
    assert ux["worker"] == read("internationalization/imports.json")["worker"]
    assert len(ux["scans"]) == 75 and all(row["violations"] == 0 for row in ux["scans"])
    tests["automated_accessibility"] = {"scans": len(ux["scans"]), "violations": 0,
                                        "journeys": len(ux["journeys"]), "conformance_claim": False}
    assert read("updater/web/ci-frontend/periodic.json")["blocked_http_503_retry_ms"] == 60000
    assert read("updater/updater-regression.json")["native_source_commit"] == source
    security = read("security-audit/audit.json")
    assert security["source"] == source and not security["vulnerabilities"]["found"]
    assert security["trust"] == {"stable": None, "experimental": None}
    assert all(x["vulnerabilities"]["total"] == 0 for x in security["npm"].values())
    assert len(read("security-audit/components.cdx.json")["components"]) == 562
    assert len(read("security-audit/notices/inventory.json")["components"]) == 562
    pages = read("updater/web-pwa/public-publish.json")
    live = pages["runtime"]
    assert source == live["source"] == read("updater/web-pwa/public-demo.json")["source"]
    assert live["runtime_files"] == live["live_runtime_files"] == 114
    assert live["live_runtime_digest"] == live["sorted_path_nul_raw_sha256_set_sha256"]
    tests["offline_pwa"] = {}
    for browser in ("chrome", "msedge", "firefox", "webkit"):
        pwa = read(f"updater/web-pwa/{browser}.json")
        assert pwa["worker_sha256"] == live["service_worker_sha256"]
        assert pwa["results"] and all(row["passed"] for row in pwa["results"])
        tests["offline_pwa"][browser] = len(pwa["results"])
    pages = read("updater/web-fix/public-publish.json")
    live = pages["runtime"]
    assert web_source == live["source"] == read("updater/web-fix/public-demo.json")["source"]
    assert live["runtime_files"] == live["live_runtime_files"] == 114
    assert live["live_runtime_digest"] == live["sorted_path_nul_raw_sha256_set_sha256"]
    tests["revised_web"] = {"source": web_source, "ci": identity["web_ci"], "browsers": {}}
    tests["revised_web"]["safari_se"] = safari_checks(identity, pages)
    for browser in ("chrome", "msedge", "firefox", "webkit"):
        pwa = read(f"updater/web-fix/{browser}.json")
        assert pwa["worker_sha256"] == live["service_worker_sha256"]
        assert pwa["results"] and all(row["passed"] for row in pwa["results"])
        assert pwa["current_cold"]["spurious_update_panel"] is False
        tests["revised_web"]["browsers"][browser] = len(pwa["results"])
    assert read("updater/web-fix/ci-frontend/periodic.json")["blocked_http_503_retry_ms"] == 60000
    web_ci = read("integrated-audit/web-source-ci.json")
    newer = read("integrated-audit/web-regression.json")
    older = read("integrated-audit/regression.json")
    assert web_ci["source"] == newer["source"] == web_source and web_ci["conclusion"] == "success"
    assert web_ci["run"] == newer["run"] == identity["web_ci"]
    assert {k for k in newer if newer[k] != older[k]} == {"coverage", "source", "run"}
    assert set(older) == set(newer)
    later = read("security-audit/web-fix.json")
    assert later["source"] == web_source and set(later) == set(security)
    assert all(later[k] == security[k] for k in later if k not in {"source", "utc", "rustsec"})
    checks = {"security-audit/recheck/audit.json": source,
              "security-audit/recheck/web-fix.json": web_source,
              "security-audit/verification.json": "d2999567a21e89eff7187e3b9f6bdd3fe1d17328"}
    for path, revision in checks.items():
        repeat = read(path)
        assert repeat["source"] == revision and repeat.keys() == security.keys()
        assert all(repeat[k] == security[k] for k in security if k not in {"source", "utc", "rustsec"})
        assert repeat["rustsec"]["last-commit"] == "e38d1f9528843c0beafa140dfd9f646e74728dec"
    tests["security_rechecks"] = checks
    tests["revised_web"].update(regression="integrated-audit/web-regression.json", security="security-audit/web-fix.json")
    core = read("mathematical-audit/core-coverage.json")
    assert core["source"] == source and core["extended"]["percent"] > 95
    assert all(row["percent"] > 95 for row in tests["line_coverage"].values())
    coverage = {"source": source, "unit": "instrumented production lines within each declared suite",
                "scope": "Windows dars-core and Ubuntu hosted finance and science. No pooled percentage or branch-coverage claim.",
                "core": core["extended"], "before_preflight": core["original"]["percent"],
                "hosted": tests["line_coverage"], "ci_run": identity["ci"],
                "core_evidence": "mathematical-audit/core-coverage.json",
                "hosted_evidence": "integrated-audit/regression.json",
                "reference_science": "../objective-05/revision-01/coverage.json",
                "reference_science_percent": read("../objective-05/revision-01/coverage.json")["percent"]}
    extra = OUT / "integrated-audit/extra-coverage.json"
    if extra.is_file():
        more = read("integrated-audit/extra-coverage.json")
        assert more["source"] == source and more["before"]["run"] == identity["ci"]
        assert more["verification_commit"] == identity["additional_coverage_commit"]
        assert more["after"]["run"] == identity["additional_coverage_ci"]
        assert all(more["before"][key] == value for key, value in tests["line_coverage"]["science"].items())
        assert more["preserves_reference_exact_ratio"]
        assert all(more["after"][key] == value for key, value in newer["coverage"]["science"].items())
        assert newer["coverage"]["finance"] == tests["line_coverage"]["finance"]
        coverage["web_follow_up"] = {"source":web_source, "run":web_ci["run"], "lines":newer["coverage"]}
        tests["additional_science_cli"] = {
            "requests": more["additional_cli_requests"], "by_domain": more["outcomes"],
            "verification_only": more["verification_commit"], "run": more["after"]["run"],
            "evidence": "integrated-audit/extra-coverage.json", "add_to_historical_total": False
        }
        coverage["extended_science"] = more
    save("tests.json", tests)
    save("coverage.json", coverage)
    if not options.manifest:
        return
    assert "extended_science" in coverage
    assert not read("documentation/links.json")["missing"]
    assert read("benchmarks.json")["source"] == source
    assert read("platform-compatibility/artifact-manifest.json")["source_commit"] == source
    for article in approval["rubric"]:
        assert all((OUT / path).is_file() for path in article["evidence"])
    for row in read("findings.json")["findings"]:
        assert (OUT / row["evidence"]).is_file()
    manifest = {"version": "1.0.0", "status": approval["status"], "source": source,
                "branch": identity["branch"], "main": identity["main"], "origin": identity,
                "development_demo": {"url": "https://daniloatila.github.io/universal-calculator-dars/candidate/",
                                     "source": web_source, "pages": pages["published_commit"], "source_run": pages["run"],
                                     "sha256": live["live_runtime_digest"], "runtime_files": 114},
                "packages": "platform-compatibility/artifact-manifest.json",
                "platforms": "platform-compatibility/platform-matrix.json",
                "sbom": "security-audit/components.cdx.json",
                "signing": "Review only. Neither channel has a production root.",
                "stable_release": False, "official_updates": False, "registry_publication": False,
                "sha256_scope": "Git-index bytes of the Objective 08 evidence tree and bilingual screenshots, excluding the manifest itself.",
                "sha256": {}}
    for path in [manifest[k] for k in ("packages", "platforms", "sbom")] + ["REPORT.md","REPORT.pt-BR.md","benchmarks.json"]:
        assert (OUT / path).is_file()
    staged = subprocess.check_output(["git","ls-files","-z","--stage","--","evidence/objective-08","docs/images/objective-08"],cwd=ROOT)
    blobs = {}
    for entry in staged.decode().split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t",1)
        mode, oid, stage = meta.split()
        assert stage == "0" and mode in ("100644", "100755")
        if path != "evidence/objective-08/release-manifest.json":
            blobs[path] = oid
    assert len(blobs) > 100
    result = subprocess.check_output(["git","cat-file","--batch"],cwd=ROOT,
                                     input="".join(oid+"\n" for oid in blobs.values()).encode())
    pos = 0
    for path, oid in blobs.items():
        start = result.index(b"\n",pos)
        name, kind, size = result[pos:start].decode().split()
        assert name == oid and kind == "blob"
        pos = start + 1 + int(size)
        manifest["sha256"][path] = sha256(result[start+1:pos]).hexdigest()
        pos += 1
    assert pos == len(result)
    save("release-manifest.json", manifest)


if __name__ == "__main__":
    main()
