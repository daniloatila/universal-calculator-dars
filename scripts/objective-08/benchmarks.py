"""Build the performance index from independent receipts without pooling different protocols."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "evidence/objective-08"


def read(name):
    return json.loads((OUT / name).read_bytes())


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    identity = read("release-readiness/source-identity.json")
    source = identity["package_source"]
    history = read("performance/history.json")
    fixed = read("integrated-audit/windows/physical-benchmark.json")
    render = read("performance/standard-render.json")
    core = read("performance/core-web.json")
    web = read("updater/web-fix/public-publish.json")["runtime"]
    packages = read("platform-compatibility/artifact-manifest.json")
    assert source == render["source"] == core["commit"] == packages["source_commit"]
    assert web["source"] == identity["web_source"]
    assert fixed["baseline"]["sha256"] == history["builds"]["0.9.1"]["exe_sha256"]
    assert web["live_runtime_digest"] == web["sorted_path_nul_raw_sha256_set_sha256"]
    startup = {}
    for browser in ("chrome", "msedge", "firefox", "webkit"):
        receipt = read(f"updater/web-fix/{browser}.json")
        assert receipt["worker_sha256"] == web["service_worker_sha256"]
        startup[browser] = receipt["current_cold"]
    desktop = [
        {"target": target["target"], "name": package["name"], "bytes": package["bytes"],
         "below_30_decimal_MB_as_delivered": package["bytes"] < 30_000_000}
        for target in packages["artifacts"]
        for package in target["packages"]
        if package["name"].endswith((".exe", ".msi", ".AppImage", ".rpm", ".deb", ".dmg"))
    ]
    assert len(desktop) == 12
    result = {
        "source": source, "version": "1.0.0", "scope": "Review builds. Times in milliseconds unless marked otherwise.",
        "reference": {
            "0.9.1": "../objective-07/revision-01/benchmarks.json",
            "protocol": "../objective-02/revision-02/memory-debt.md",
            "original_short_fixed_order_0.9.0_then_0.9.1": read("../objective-07/revision-01/benchmarks.json")["paired_windows_repeated"]["medians"],
            "alternating_0.9.0_and_0.9.1_standard_ms": {
                k: v["measured"]["standard"]["totalMs"] for k, v in history["summary"].items()
            },
            "history": "performance/history.json",
            "observation_control": "performance/verification.json",
            "interpretation": "performance/latency.md",
            "historical_0.9.1_minus_0.9.0_paired_ms": history["delta"],
        },
        "single_pass_windows": {
            "evidence": "integrated-audit/windows/physical-benchmark.json",
            "scope": fixed["note"] + " Fixed order and a short idle interval. Keep separate from the paired study.",
            **{build: {k: fixed[which][k] for k in (
                "sha256", "startup_to_result_ms", "median_standard_ui_ms", "standard_idle_memory")}
               for build, which in (("0.9.1", "baseline"), ("1.0.0", "candidate"))},
        },
        "wasm_standard": {
            "evidence": "performance/core-web.json", "method": core["method"],
            "ms": core["milliseconds"], "at_or_above_10ms": core["atOrAbove10ms"],
        },
        "history_rendering": {
            "evidence": "performance/standard-render.json", "method": render["method"],
            "control": render["control"],
            "median_ms": {("memoized" if row["memoized"] else "control"): row["median_ms"] for row in render["stages"]},
        },
        "web": {
            "method": "Local replay of the exact review files. Sum gzip sizes once per distinct initial resource. Full deployed raw bytes measured separately.",
            "first_standard": startup, "target_bytes": 2_000_000,
            "under_target": all(row["gzip_bytes_per_unique_resource"] < 2_000_000 for row in startup.values()),
            "full_runtime_files": web["live_runtime_files"], "full_runtime_raw_bytes": web["live_runtime_bytes"],
            "source": web["source"], "evidence": "updater/web-fix/public-publish.json",
            "browsers": [f"updater/web-fix/{b}.json" for b in startup],
        },
        "desktop_installers_and_images": desktop, "sizes": "platform-compatibility/artifact-manifest.json",
        "appimage_runtime": "platform-compatibility/appimage-size.json",
    }
    candidate = read("performance/candidate.json")
    single = read("performance/single.json")
    loaded = read("memory/retention.json")
    desktop_core = read("performance/core.json")
    build = loaded["build"]
    assert source == build["commit"] == desktop_core["commit"]
    assert build == candidate["builds"]["1.0.0"] == single["builds"]["1.0.0"]
    assert fixed["candidate"]["sha256"] == build["exe_sha256"]
    assert desktop_core["artifact_id"] == build["artifact_id"]
    assert candidate["builds"]["0.9.1"] == history["builds"]["0.9.1"]
    result["desktop_wasm_standard"] = {
        "evidence": "performance/core.json", "method": desktop_core["method"],
        "ms": desktop_core["milliseconds"], "at_or_above_10ms": desktop_core["atOrAbove10ms"],
    }
    paired = {}
    for version, row in candidate["summary"].items():
        measured = row["measured"]
        assert row["interactionCount"] == sum(s["totalMs"]["n"] for s in measured.values())
        paired[version] = {
            "startup_to_checked_result_ms": row["checkedMs"], "over_1s": row["checkedOver1s"],
            "count": row["interactionCount"], "at_or_above_100ms": row["atOrAbove100ms"],
            "click_and_confirmation_ms": measured["standard"]["totalMs"],
            "click_to_dom_ms": measured["standard"]["domMs"],
            "enter_and_confirmation_ms": measured["keyboard"]["totalMs"],
            "ultra_light_4x_simulated_ms": measured["throttled"]["totalMs"],
        }
    result["windows_alternating"] = {
        "evidence": "performance/candidate.json", "pairs": len(candidate["pairs"]),
        "method": "Windows x64 WebView2. Alternate AB and BA. Compare within-pair medians separately from pooled trial percentiles. CDP slowdown is a renderer simulation.",
        "observations": paired, "standard_paired_delta_ms": candidate["delta"],
    }
    result["windows_visible_standard"] = {
        "evidence": "performance/single.json", "summary": single["summary"]["1.0.0"],
        "private_commit_bytes": [s["visible"]["tree"]["privateBytes"] for s in single["sessions"]],
        "working_set_bytes_including_shared": [s["visible"]["tree"]["workingSetBytes"] for s in single["sessions"]],
        "method": "Three isolated application launches. Shared page counts saturate at seven. Changes in the machine total include unrelated activity.",
        "physical_increment_under_100_decimal_MB": "unverified",
    }
    cohorts = {}
    for c in loaded["cohorts"]:
        v = c["validation"]
        assert v["workers"] == v["exited"] and v["residual"] == 0
        assert v["cycles"] == v["sessions"] * 20 and v["shortestIdleMs"] >= 1_800_000
        cohorts[c["name"]] = {
            "evidence": f'memory/{c["name"]}.json', "checks": v,
            "by_workload": {name: {
                "sustained": values["repeated"],
                "quiet_cpu_one_logical_percent": values["quietCpuOneLogicalPct"],
                "private_commit_above_baseline_after_rest_decimal_MB": values["results"]["tree.privateBytes"]["deltaMB"],
                "linear_bytes": values["linearBytes"],
            } for name, values in c["conclusions"].items()},
        }
    assert set(cohorts) == {"fresh", "warm"}
    observer = read("memory/observer.json")
    assert observer["build"] == build == read("memory/renderer.json")["build"]
    assert len(observer["sessions"]) == 6 and sum(s["disconnectFirst"] for s in observer["sessions"]) == 3
    for session in observer["sessions"]:
        points = session["points"]
        assert session["residual"] == 0
        assert all(points[key]["attached"] == 600 for key in ("after-20", "collected", "all-reconnected"))
        assert points["after-20"]["dom"]["nodes"] == 17571
        assert points["collected"]["dom"]["nodes"] == (1451 if session["disconnectFirst"] else 17571)
        assert points["all-reconnected"]["dom"]["nodes"] == 1451
    result["windows_longitudinal"] = {
        "build": build, "evidence": "memory/retention.json", "method": "memory/protocol.md",
        "interpretation": "memory/README.md", "cohorts": cohorts,
        "incomplete_attempts": ["memory/preliminary.json", "memory/attempt-01.json"],
        "diagnostic_only": ["memory/renderer.json", "memory/observer.json", "memory/renderer.md"],
        "decision": "memory/decision.md",
        "caveat": "The observer connection affected retained DOM counts. Elevated renderer commit still needs separate attribution. Treat private commit, private working set and physical increment separately.",
    }
    (OUT / "benchmarks.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
