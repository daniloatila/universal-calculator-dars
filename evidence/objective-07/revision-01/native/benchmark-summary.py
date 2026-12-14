"""Aggregate measured updater and paired physical Windows runs; reads verified distribution sizes when available."""
import json
from math import ceil
from pathlib import Path
from statistics import median

OUT = Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((OUT / relative).read_bytes())


def pair(old, new, unit):
    return {"baseline": old, "candidate": new, "change": round(new - old, 6), "unit": unit}


def distribution():
    path = OUT / "artifact-manifest.json"
    if not path.exists():
        return {"status": "awaiting_evidence", "evidence": "artifact-manifest.json"}
    previous = read("../artifact-manifest.json")["native_candidate_artifacts"]
    historical = {(row["platform"], file["name"].replace("0.9.0", "{version}")): (row["source"], file)
                  for row in previous for file in row["packages"]}
    current = read("artifact-manifest.json")
    assert current["version"] == "0.9.1"
    rows = []
    for row in current["artifacts"]:
        if row["target"] == "frontend":
            continue
        assert row["source"] == current["source_commit"] and row["job_conclusion"] == "success"
        for file in row["packages"]:
            key = row["target"], file["name"].replace("0.9.1", "{version}")
            baseline_source, old = historical[key]
            assert len(file["sha256"]) == 64 and file["bytes"] > 0
            rows.append({"target": row["target"], "name": file["name"],
                         "bytes": pair(old["bytes"], file["bytes"], "bytes"),
                         "baseline_source": baseline_source, "baseline_sha256": old["sha256"],
                         "candidate_sha256": file["sha256"]})
    assert len(rows) == len(historical), "Unexpected historical/current package inventory"
    return {"status": "measured", "source": current["source_commit"], "evidence": "artifact-manifest.json",
            "historical_evidence": "../artifact-manifest.json", "packages": rows,
            "scope": "Distribution file size, independent of platform runtime, physical RAM or installed footprint."}


def windows():
    path = OUT / "windows/physical-benchmark.json"
    if not path.exists():
        return {"status": "awaiting_evidence", "evidence": "windows/physical-benchmark.json"}
    report = read("windows/physical-benchmark.json")
    a, b = report["baseline"], report["candidate"]
    previous = read("../windows/hosted-executable.json")
    current = read("windows/hosted-executable.json")
    assert a["sha256"] == previous["exe_sha256"] and b["sha256"] == current["exe_sha256"]
    assert previous["exe_version"] == "0.9.0" and current["exe_version"] == "0.9.1"
    assert a["webview"] == b["webview"] and a["remaining_processes"] == b["remaining_processes"] == 0
    idle_a, idle_b = (d["phases"]["standard_idle"] for d in (a, b))
    def samples(d):
        return {key: {"count": d["phases"][key]["count"], "first_to_last_seconds": d["phases"][key]["intervalSeconds"]}
                for key in ("ambient", "standard_idle")}
    def p95(values):
        return sorted(values)[ceil(len(values) * .95) - 1]
    ram = {key: pair(a["standard_idle_memory"][key], value, "bytes")
           for key, value in b["standard_idle_memory"].items()}
    ipc = report["offline_update_status_ipc"]
    assert len(ipc["samplesMs"]) == 11
    return {"status": "measured", "evidence": "windows/physical-benchmark.json",
            "method": "One paired run on one physical Windows x64 host using fresh WebView profiles, offline default and the same WebView runtime. The short idle window measures the bundled application between checks. It does not sample a four-hour online interval. These differences include run-to-run variation and concurrent host activity.",
            "source": current["commit"], "webview": a["webview"],
            "executables": {"baseline_sha256": a["sha256"], "candidate_sha256": b["sha256"]},
            "windows": {"baseline": samples(a), "candidate": samples(b)},
            "startup_to_first_checked_result": pair(a["startup_to_result_ms"], b["startup_to_result_ms"], "ms"),
            "startup_observations_per_version": 1,
            "standard_calculation_latency": {
                "baseline_samples": len(a["standard_ui_ms"]), "candidate_samples": len(b["standard_ui_ms"]),
                "p50": pair(median(a["standard_ui_ms"]), median(b["standard_ui_ms"]), "ms"),
                "p95_nearest_rank": pair(p95(a["standard_ui_ms"]), p95(b["standard_ui_ms"]), "ms")},
            "process_tree_idle_cpu_one_logical_core": pair(idle_a["cpuOneLogicalPercent"], idle_b["cpuOneLogicalPercent"],
                                                          "percent of one logical CPU; change in percentage points"),
            "memory": ram,
            "memory_method": "Each whole-system physical-in-use delta subtracts its own ambient median from its idle median. Private working set counts private resident pages; private commit is a separate allocation counter; shared pages may repeat in summed working sets.",
            "offline_update_status": {"calls": len(ipc["samplesMs"]), "p50_ms": median(ipc["samplesMs"]),
                                      "p95_ms": p95(ipc["samplesMs"]), "reason": ipc["status"]["reason"]},
            "remaining_processes": {"baseline": a["remaining_processes"], "candidate": b["remaining_processes"]}}


def main():
    timing = read("native/timing.json")
    phy = read("windows/physical-upgrade.json")
    manifest = read("windows/physical-provenance.json")
    old, new = manifest["files"]
    assert (old["sha256"], new["sha256"]) == (phy["previous_setup_sha256"], phy["updated_setup_sha256"])
    assert phy["authenticated_manifest"] and phy["authenticated_installer"] and phy["offline_install"]
    assert phy["local_only_http_gets"] == 4 and len(phy["launches"]) == 3
    ipc = [{"phase": s["phase"], "installed": s["statusProbe"]["state"]["installed"],
            "samples": len(s["statusProbe"]["samplesMs"]), "p50_ms": median(s["statusProbe"]["samplesMs"]),
            "reason": s["statusProbe"]["state"]["reason"]} for s in phy["launches"]]
    package = {"sizes": pair(old["bytes"], new["bytes"], "bytes"), "baseline_sha256": old["sha256"],
               "candidate_sha256": new["sha256"], "evidence": "windows/physical-provenance.json"}
    native = {"evidence": "native/timing.json", "source": timing["source_commit"], "profile": timing["profile"],
              "empty_store_first_status": timing["empty_journal_first_status"],
              "signed_store_first_status": timing["signed_journal_first_status"],
              "signed_store_warm_local_poll": timing["unchanged_signed_journal_poll"],
              "signed_envelope_authentication": timing["ed25519_authenticate_envelope"],
              "loopback_gets_and_durable_commit_us": timing["signed_feed_and_verified_artifact_us"],
              "artifact_bytes": timing["artifact_bytes"], "loopback_gets": timing["loopback_requests"],
              "offline_gets": timing["offline_requests"],
              "request_line_and_headers_bytes": timing["request_line_and_headers_bytes"],
              "response_body_bytes": timing["response_body_bytes"],
              "scope": timing["scope"]}
    physical = {"evidence": "windows/physical-upgrade.json", "physical_installer_bytes": new["bytes"],
                "first_signed_check_to_durable_lock_ms": phy["loopback_signed_check_ms"],
                "timing_profile": phy["loopback_benchmark_profile"], "loopback_gets_including_recovery": phy["local_only_http_gets"],
                "offline_final_install": phy["offline_install"],
                "external_requests_during_three_calculation_probes": sum(s["externalRequestsDuringCalculation"] for s in phy["launches"]),
                "local_status_ipc": ipc,
                "latency_scope": "The full-size loopback check includes download, signatures, hashing, re-verification and journal I/O; Internet latency was not measured."}
    paired = windows()
    identity = read("source-identity.json")
    assert identity["package_source"] == manifest["source"]
    assert identity["difference"] == ["evidence/objective-07/revision-01/sbom/components.cdx.json"]
    assert timing["source_commit"] in (manifest["source"], identity["verification_commit"])
    if paired["status"] == "measured":
        assert paired["source"] in (identity["verification_commit"], identity["package_source"])
    repeats = read("windows/paired-runs.json")
    assert len(repeats["pairs"]) == 3
    for label in ("baseline", "candidate"):
        assert repeats["executables"][label]["sha256"] == read("windows/physical-benchmark.json")[label]["sha256"]
    sizes = distribution()
    assert sizes["source"] == manifest["source"]
    result = {"schema": 1, "version": "0.9.1", "source": manifest["source"],
              "paired_windows_repeated": {"evidence": "windows/paired-runs.json", "sessions_per_build": 3,
                                          "medians": repeats["medians"], "limits": repeats["limits"]},
              "source_comparison": "source-identity.json",
              "previous_version": "0.9.0", "paired_windows": paired, "review_nsis": package,
              "updater_native": native, "full_installer_rehearsal": physical, "distribution": sizes,
              "incremental_physical_ram_under_100_MB": {"status": "open",
                 "reason": "A same-host system physical-in-use delta cannot attribute incremental memory to DARS alone. Process private resident bytes and private commit answer different questions. A paired short run does not close the target or establish long-term retention."}}
    (OUT / "benchmarks.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result["paired_windows"]["status"], result["distribution"]["status"])


if __name__ == "__main__":
    main()
