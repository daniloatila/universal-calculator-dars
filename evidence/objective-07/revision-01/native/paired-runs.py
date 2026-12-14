"""Summarize all three same-host pairs, retaining the first pair as the full regression record."""
import json
from pathlib import Path
from statistics import median
import sys

OUT = Path(__file__).resolve().parents[1] / "windows"
LABELS = ("baseline", "candidate")


def read(path):
    return json.loads(path.read_bytes())


def observation(path, reference):
    sample = read(path)
    assert sample["executableSha256"] == reference["sha256"]
    assert sample["webview"] == reference["webview"]
    phases = sample["phases"]
    assert phases["after_close"]["processesAtEnd"] == 0
    idle = phases["standard_idle"]
    times = sample["standardTimesMs"]
    assert len(times) == 12 and min(times) > 0
    return {
        "startup_ms": sample["startupToCheckedStandardMs"],
        "standard_p50_ms": median(times),
        "idle_cpu_one_logical_percent": idle["cpuOneLogicalPercent"],
        "idle_private_resident_bytes": idle["processMemory"]["tree"]["privateWorkingSetBytes"]["p50"],
        "system_idle_delta_bytes": idle["systemPhysicalBytes"]["p50"] - phases["ambient"]["systemPhysicalBytes"]["p50"],
        "standard_samples_ms": times,
        "remaining_processes": 0,
    }


def main(folders):
    assert len({path.resolve() for path in folders}) == len(folders) == 3
    first = read(OUT / "physical-benchmark.json")
    pairs = [{key: observation(folder / (key + ".json"), first[key]) for key in LABELS} for folder in folders]
    for key in LABELS:
        assert pairs[0][key]["standard_samples_ms"] == first[key]["standard_ui_ms"]
        assert len({pair[key]["startup_ms"] for pair in pairs}) == len(pairs)
    metrics = ("startup_ms", "standard_p50_ms", "idle_cpu_one_logical_percent",
               "idle_private_resident_bytes", "system_idle_delta_bytes")
    report = {
        "method": "Three successive pairs on physical Windows x64. Each pair starts 0.9.0 then 0.9.1. Median of three session measurements per version. Each UI session uses 12 interactions.",
        "limits": "Fixed order, short windows and other system activity limit attribution. The system delta is not a per-app counter.",
        "first_pair": "physical-benchmark.json",
        "executables": {key: {field: first[key][field] for field in ('sha256', 'webview')} for key in LABELS},
        "pairs": pairs,
        "medians": {metric: {key: median(p[key][metric] for p in pairs) for key in LABELS} for metric in metrics},
    }
    (OUT / "paired-runs.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(report["medians"], indent=2))


if __name__ == "__main__":
    main([Path(arg) for arg in sys.argv[1:]])
