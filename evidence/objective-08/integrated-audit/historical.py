"""Re-run the bounded Objective 02 oracle, native credential and capability cases on Windows."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True, encoding="utf8")


def rust(*args):
    log = run("cargo", "test", "--locked", *args)
    names = re.findall(r"(?m)^test (.+?) \.\.\. ok$", log)
    assert names and "test result: FAILED" not in log
    return names


def oracle(expected, *args):
    receipt = json.loads(run(*args))
    assert receipt["passed"] == expected and receipt["failed"] == 0
    return receipt


if __name__ == "__main__":
    source = sys.argv[1]
    assert run("git", "rev-parse", "--verify", source+"^{commit}").strip() == source
    run("git", "diff", "--quiet", source, "--", "Cargo.toml", "Cargo.lock", "crates", "apps/desktop", "tests")
    identities = json.loads((ROOT/"evidence/objective-07/tests.json").read_bytes())["hosted_windows_credential_and_sensor_identities"]
    exe = ROOT / "target/release/dars.exe"
    assert run(exe, "--version").strip() == "dars 1.0.0"
    standard = rust("-p", "dars-core", "--test", "standard", "--test", "structured_values")
    credentials = rust("-p", "dars-desktop", "--lib", "credentials::tests::", "--", "--include-ignored")
    sensors = rust("-p", "dars-desktop", "--bin", "dars-desktop", "capabilities::")
    assert len(standard) >= 16
    assert set(identities["windows_credential_checks"]) <= set(credentials)
    assert set(identities["windows_capability_checks"]) <= set(sensors)
    receipt = {"source":source, "platform":"physical Windows x64", "cli_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),
               "rust_core":standard, "credentials":credentials, "sensors":sensors,
               "cli":oracle(157, sys.executable, "-B", "tests/oracle.py", exe),
               "structured":oracle(291, sys.executable, "-B", "crates/dars-core/tests/structured-oracle.py"),
               "parity":oracle(20, "node", "tests/check-targets.mjs", exe)}
    (OUT/"historical-native.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf8")
