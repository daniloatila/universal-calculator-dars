"""Verify the two original builds and the separately rebuilt decimal corrections."""
import json
import subprocess
from pathlib import Path

if not __debug__:
    raise RuntimeError("Python assertions are required")
root = Path(__file__).resolve().parents[3]
evidence = root / "evidence/objective-08/cli-sdk"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def load(name):
    return json.loads((evidence / name).read_bytes())


paths = ["Cargo.toml", "Cargo.lock", "crates", "sdk/javascript", "scripts/build-sdk.mjs", "scripts/build-wasm.mjs",
         "apps/web/package-lock.json", "apps/web/src/capability-catalog.ts", "schemas/cli-capabilities-v1.json"]


def check(folder):
    catalog = load(folder / "catalog.json")
    browser, rust = load(folder / "sdk/browser.json"), load(folder / "sdk/rust.json")
    packages = load(folder / "sdk/verification.json")
    math = Path("../mathematical-audit") / folder
    native, wasm = load(math / "native.json"), load(math / "wasm.json")
    commit = catalog["commit"]
    objects = {path: git("rev-parse", commit + ":" + path) for path in paths}
    assert browser["commit"] == rust["commit"] == commit
    assert git("rev-parse", native["commit"] + ":crates") == objects["crates"]
    assert native["commit"] == wasm["commit"]
    assert not native["sources_modified_since_commit"] and not wasm["sources_modified_since_commit"]
    assert native["cli_sha256"] == wasm["cli_sha256"] == catalog["cli_sha256"]
    assert native["vectors_sha256"] == wasm["vectors_sha256"] and native["passed"] == wasm["passed"]
    assert catalog["passed"] == rust["matched_proofs"] == browser["proof_round_trips"] == 191
    assert catalog["vectors_sha256"] == rust["vectors_sha256"] == browser["vectors_sha256"]
    assert browser["package_sha256"] == packages["browser"]["packageSha256"]
    hashes = {item["file"]: item["sha256"] for item in packages["packages"]}
    assert all(hashes[name] == digest for name, digest in rust["packages"].items())
    assert browser["package_sha256"] == hashes["dars-calculator-sdk-1.0.0.tgz"]
    differences = browser["result_differences"]
    return {
        "commit": commit, "git_objects": objects, "math_engine_commit_with_identical_crates": native["commit"],
        "cli_sha256": catalog["cli_sha256"], "npm_archive_sha256": browser["package_sha256"],
        "catalog_vectors_sha256": catalog["vectors_sha256"], "browser_numeric_differences": len(differences),
        "max_relative_difference": max((abs((v["browser"] - v["cli"]) / v["cli"]) for v in differences), default=0.0),
    }


before = load("first-round.json")
initial = before["summary"]
prior = Path("prior-22526c6")
original, corrected = check(prior), check(Path("."))
first, second, last = before["commit"], original["commit"], corrected["commit"]
for path, old in original["git_objects"].items():
    assert old == git("rev-parse", first + ":" + path)
assert original["cli_sha256"] == initial["catalog.json"]["cli_sha256"]
assert original["npm_archive_sha256"] == initial["sdk/browser.json"]["package_sha256"]
assert original["catalog_vectors_sha256"] == initial["catalog.json"]["vectors_sha256"]
assert original["git_objects"]["crates"] != corrected["git_objects"]["crates"]
assert original["cli_sha256"] != corrected["cli_sha256"]
assert original["npm_archive_sha256"] != corrected["npm_archive_sha256"]
assert load(prior / "catalog.json")["operations"] == load("catalog.json")["operations"]
consumer = load("sdk/rust.json")
assert consumer["fresh_target"] and set(consumer["matching_source_files"]) == {"dars-core", "dars-universal"}
for package, count in consumer["matching_source_files"].items():
    files = git("ls-tree", "-r", "--name-only", last, "--", f"crates/{package}/src").splitlines()
    assert sum(path.endswith(".rs") for path in files) == count > 0
summary = {
    "first": first, "second": second, "original_matching_builds": original,
    "changed_web_sources": git("diff", "--name-only", first, second, "--", "apps/web/src").splitlines(),
    "corrected_build": corrected, "matching_operation_descriptors": 191,
    "changed_inputs_since_second": git("diff", "--name-only", second, last, "--", *paths).splitlines(),
}
(evidence / "identity.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
print("Verified the original matching inputs and the independently rebuilt correction.")
