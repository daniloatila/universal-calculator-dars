"""Reduce the physical Windows test logs to portable review records without user paths."""
import argparse
import hashlib
import json
import platform
import re
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "artifacts/objective-08"
OUT = ROOT / "evidence/objective-08"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((RAW / path).read_bytes())


def logs(name):
    return (RAW / name).read_text(encoding="utf-8-sig")


def specs(suite):
    for spec in suite.get("specs", []):
        assert spec["ok"] and all(t["status"]=="expected" and len(t["results"]) == 1
                                  and t["results"][0]["status"] == "passed" for t in spec["tests"])
        yield [spec["file"].replace("\\","/"), spec["title"]]
    for child in suite.get("suites", []):
        yield from specs(child)


def summarize(name, output):
    tree = read(name + ".json")["data"][0]
    rows = {}
    for f in tree["files"]:
        path = Path(f["filename"])
        text, = list((RAW / output / "text/coverage").rglob("dars-core/src/" + path.name + ".txt"))
        missing = re.findall(r"(?m)^ *(\d+)\| *0\|",text.read_text(encoding="utf8"))
        data = f["summary"]["lines"]
        assert len(missing) == data["count"] - data["covered"]
        rows[path.name] = {**data,"missed_lines":list(map(int, missing))}
    result = dict(tree["totals"]["lines"])
    result["files"]=rows
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    source = parser.parse_args().source
    def save(name, **data):
        path = OUT/name
        path.write_text(json.dumps(dict(source=source,**data),indent=2,ensure_ascii=False)+"\n", encoding="utf8", newline="\n")
    subprocess.run(["git","diff","--quiet",source,"--","apps/web","apps/desktop","crates",
                    "Cargo.lock"],cwd=ROOT,check=True)
    verified = summarize("core-verified", "verified-lines")
    baseline = summarize("core","lines")
    assert verified["covered"] == 731 and baseline["covered"] == 726
    assert verified["count"] == baseline["count"] == 733
    assert verified["files"]["arithmetic.rs"]["missed_lines"] == [85,97]
    extra = ROOT/"crates/dars-core/tests/preflight.rs"
    save("mathematical-audit/core-coverage.json", platform="Windows x64", original=baseline, extended=verified,
         added_test_sha256_lf=hashlib.sha256(extra.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
         command="cargo llvm-cov --locked -p dars-core --json --output-path <output> ; cargo llvm-cov report --text --output-dir <folder>",
         scope="Only dars-core library lines. Both original and extended instrumented the same five source files. Four additional integration tests in preflight.rs are verification-only.",
         failed_control="A first positive case used noncanonical 2/100 as an upper bound. The decoder correctly rejected it. The final test checks rejection and then passes reduced 1/50.",
         remaining="Two unreachable Power arms after dispatch to power(). No lines suppressed or subtracted.")
    initial = logs("workspace.log")
    assert not re.search(r"test result: FAILED",initial)
    rust = re.findall(r"(?m)^test ([^\s]+) \.\.\. ok$",initial)
    release = re.findall(r"(?m)^test ([^\s]+) \.\.\. ok$", logs("desktop.log"))
    node = re.findall(r"(?m)^✔ (.+) \([\d.]+ms\)$",logs("node.log"))
    if not node:
        node = re.findall(r"(?m)^ok \d+ - (.+)$",logs("node.log"))
    web = read("chrome.json")
    cases = sorted(specs(web))
    assert len(cases)==272 and len(node)==132 and len(release)==36, (len(cases),len(node),len(release))
    save("integrated-audit/case-ids.json", method="Passed identities by surface, no cross-surface sum. Debug tests include preflight.rs. Release includes ignored tests and overlaps debug.",
         rust_debug_workspace=rust, rust_release_desktop=release, node=node, browser=cases,
         raw={key:sha(RAW/key) for key in ("chrome.json","node.log","desktop.log","workspace.log")})
    save("integrated-audit/session.json",capability_session=read("session.log"), bridge=read("distribution-native.log"))
    save("intelligence/provider-scope.json", observed=read("intelligence.json"),
         inference="BLOCKED_EXTERNAL_DEPENDENCY", classification="experimental, off by default",
         native=[name for name in release if name.startswith("intelligence::")],
         browser=[case for case in cases if "intelligence" in case[0]],
         limits="Only configured locations and authorized loopback inventory. No provider starts, external inference, paid calls, downloads or claim about every possible custom endpoint.")
    save("platform-compatibility/windows-build.json", previous_source="e7088da8af732d4da2050efe400095dc8ac9127c",
         historical_failure="0xc0000374 STATUS_HEAP_CORRUPTION in dars-desktop build_script_build before the timing test. Application execution was not reached.",
         evidence=read("heap-events.json"), query="Windows Application log, IDs 1000, 1001, 1002 within three minutes either side of the historical log timestamp",
         concurrency=3, checks=["workspace debug", "release clippy", "release desktop tests including ignored", "isolated x64 NSIS package"],
         hashes={file:sha(RAW/file) for file in ("clippy.log","workspace.log","build-nsis.log","desktop.log")},
         status="Not reproduced. The log timestamp approximates the exit time. No dump was acquired or uploaded. Parallelism, memory pressure, toolchain and system policy are not established causes.")
    profile=read("history-control.json")
    stages=[]
    for idx in [0,1]:
        batch=[x for x in profile["samples"] if x["index"]==idx]
        assert len(batch)==6
        stages.append({"memoized":bool(idx), "gzip_bytes":sorted({b["gzip"] for b in batch}),
            "asset_sha256":{x["resource"]:x["sha256"] for x in batch[0]["initial"]},
            "median_ms":{k:{m:round(statistics.median(x[k][m] for x in batch),3) for m in batch[0][k]} for k in ("empty","full")}})
    def rows(data):
        return [{k:v for k,v in x.items() if k!="initial"} for x in data["samples"]]
    save("performance/standard-render.json", browser=profile["browser"], method=profile["method"],
        control="The Vite pre-transform removes only the history row useMemo call in the control. Local browser, not WebView2. Six AB/BA pairs with warm-up. ScriptDuration is aggregate renderer time, not latency per click.",
        stages=stages, samples=rows(profile), pilot=rows(read("profile-0.json")), preliminary=rows(read("profile-1.json")),
        pilot_limit="Prior to this candidate, the pilot and first comparison also differed in accessibility markup. It is retained for transparency and excluded from the single-variable result.")


if __name__ == "__main__":
    main()
