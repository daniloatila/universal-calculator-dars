"""Run in a project toolchain shell: python evidence/objective-07/revision-01/native/collect.py."""
import hashlib
import argparse
import json
import platform
import re
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
BASE = ["cargo", "test", "--locked", "-p", "dars-desktop", "--lib"]


def run(args):
    proc = subprocess.run(args, cwd=ROOT, text=True, encoding="utf-8", errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if proc.returncode:
        raise SystemExit(proc.stdout)
    return proc.stdout


def save(filename, value):
    (OUT / filename).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests-only", action="store_true", help="Preserve an earlier source-bound timing run")
    args = parser.parse_args()
    suite_cmd = [*BASE, "updater::"]
    suite = run(suite_cmd)
    tests = re.findall(r"^test (updater::\S+) \.\.\. ok$", suite, re.MULTILINE)
    counts = re.search(r"test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored", suite)
    assert counts and len(tests) == int(counts[1]) and counts[2] == "0"
    timing_cmd = [*BASE, "--release", "updater::tests::revision::native_timing",
                  "--", "--exact", "--ignored", "--nocapture"]
    lint_cmd = ["cargo", "clippy", "--locked", "-p", "dars-desktop", "--all-targets", "--", "-D", "warnings"]
    run(lint_cmd)
    src = ROOT / "apps/desktop/src/updater"
    files = sorted([src.with_suffix(".rs"), *src.rglob("*.rs"), src / "trust.json"])
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(
        p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}
    source = run(["git", "rev-parse", "HEAD"]).strip()
    for path, expected in hashes.items():
        blob = subprocess.check_output(["git", "show", f"{source}:{path}"], cwd=ROOT)
        assert hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest() == expected, path
    save("tests.json", {
        "source_commit": source,
        "system": platform.system(), "architecture": platform.machine(),
        "rust": run(["rustc", "--version"]).strip(), "command": " ".join(suite_cmd),
        "passed": len(tests), "failed": 0, "ignored_by_default": int(counts[3]),
        "tests": sorted(tests), "source_sha256_lf": hashes,
        "clippy": {"command": " ".join(lint_cmd), "result": "passed"},
        "notes": [
            "concurrent_processes_observe_new_floor starts the ignored observer_process in a second executable process.",
            "The browser bridge and physical NSIS rehearsal have separately driven integration receipts.",
        ],
    })
    if not args.tests_only:
        timed = run(timing_cmd)
        match = re.search(r"^DARS_NATIVE_TIMING (.+)$", timed, re.MULTILINE)
        assert match and "1 passed; 0 failed;" in timed
        save("timing.json", {**json.loads(match[1]), "command": " ".join(timing_cmd), "source_commit": source})


if __name__ == "__main__":
    main()
