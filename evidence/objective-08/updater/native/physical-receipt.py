"""Validate and record one completed local Windows rehearsal: python physical-receipt.py PAIR RUN."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[2]
LOCAL = ROOT / "artifacts/objective-08"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def snapshot(phase):
    scopes = ["apps/desktop", "apps/web", "crates", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml",
              "scripts/distribution/package.py", "scripts/distribution/probe-review-webview.mjs",
              "scripts/distribution/updater-review-windows.py"]
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    tree = subprocess.check_output(["git", "ls-tree", "-rz", source, "--", *scopes], cwd=ROOT)
    status = subprocess.check_output(["git", "status", "--porcelain", "--", *scopes], cwd=ROOT)
    if status:
        raise ValueError("Packaging inputs differ from the specified checkout")
    dist = ROOT / "apps/web/dist"
    resources = {path.relative_to(dist).as_posix(): digest(path)
                 for path in dist.rglob("*") if path.is_file()}
    wasm = {name: value for name, value in resources.items() if name.endswith(".wasm")}
    assert len(wasm) == 22 and "index.html" in resources
    combined = hashlib.sha256()
    for name in sorted(resources, key=str.lower):
        combined.update(name.encode() + b"\0" + bytes.fromhex(resources[name]))
    record = {"source": source, "tracked_scopes": scopes, "scope_paths": tree.count(b"\0"),
              "scope_git_tree_sha256": hashlib.sha256(tree).hexdigest(), "missing_or_changed_inputs": [],
              "current_checkout": source, "web_generation_sha256": resources["dars-worker.js"],
              "web_resource_count": len(resources), "web_resource_set_sha256": combined.hexdigest(),
              "packed_wasm": dict(sorted(wasm.items()))}
    path = LOCAL / "inputs" / f"nsis-inputs-{phase}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", choices=("before", "after"))
    parser.add_argument("pair", nargs="?")
    parser.add_argument("run", nargs="?")
    args = parser.parse_args()
    if args.snapshot:
        return snapshot(args.snapshot)
    if not args.pair or not args.run:
        parser.error("Supply both the installer directory and the rehearsal directory")
    pair = (LOCAL / args.pair).resolve()
    stage = (LOCAL / "updater-rehearsal" / args.run).resolve()
    assert pair.parent == LOCAL and pair.name.startswith("nsis-upgrade-pair")
    assert stage.parent == LOCAL / "updater-rehearsal" and stage.name.startswith("run-")
    manifest = read(pair / "manifest.json")
    report = read(stage / "physical-upgrade.json")
    before = read(LOCAL / "inputs/nsis-inputs-before.json")
    after = read(LOCAL / "inputs/nsis-inputs-after.json")
    assert before == after and not before["missing_or_changed_inputs"]
    source = before["source"]
    assert source == after["current_checkout"] == manifest["checkout_commit"]
    tree = subprocess.check_output(["git", "ls-tree", "-rz", source, "--", *before["tracked_scopes"]], cwd=ROOT)
    assert hashlib.sha256(tree).hexdigest() == before["scope_git_tree_sha256"]
    assert tree.count(b"\0") == before["scope_paths"] and before["web_resource_count"] > 0
    historical = read(ROOT / "evidence/objective-07/revision-01/windows/physical-provenance.json")
    previous, candidate = manifest["files"]
    assert [row["name"] for row in (previous, candidate)] == [
        "dars-upgrade-review-0.9.1-setup.exe", "dars-upgrade-review-1.0.0-setup.exe"]
    for row in previous, candidate:
        file = pair / row["name"]
        assert digest(file) == row["sha256"] and file.stat().st_size == row["bytes"]
    assert previous in historical["files"]
    assert historical["source"] == manifest["baseline"]["audited_source"]
    assert previous["sha256"] == manifest["baseline"]["archived_sha256"] == report["previous_setup_sha256"]
    assert candidate["sha256"] == report["updated_setup_sha256"]
    assert (report["installed_before"], report["target"]) == ("0.9.1", "1.0.0")
    assert report["authenticated_mandatory"] and report["offline_install"] and report["recovered_interrupted_staging"]
    assert report["test_registry_absent"] and report["reinstallation"] and report["synthetic_credential_cleaned"]
    assert [s["phase"] for s in report["launches"]] == ["before", "after", "reinstalled"]
    assert all(p["exited"] and p["surviving_observed_processes"] == 0 for p in report["processes"])
    assert all(s["statusProbe"]["state"]["reason"] == "trustUnavailable" for s in report["launches"])
    provenance = {
        "schema": 1, "source": source, "target": manifest["target"], "environment": report["environment"],
        "pair_manifest_sha256": digest(pair / "manifest.json"), "files": manifest["files"],
        "baseline": {**manifest["baseline"], "record": "../../../objective-07/revision-01/windows/physical-provenance.json"},
        "before_snapshot_sha256": digest(LOCAL / "inputs/nsis-inputs-before.json"),
        "after_snapshot_sha256": digest(LOCAL / "inputs/nsis-inputs-after.json"),
        "identical_before_after": True, "build_inputs": before,
        "source_verification": "Scoped tracked source tree and generated WebView input hashes matched before and after packaging; unrelated working-tree changes preclude a clean-checkout manifest declaration.",
        "installation_identity": "io.github.daniloatila.dars.upgradereview",
        "signing": "Only the Rust review manager held ephemeral updater trust. The three launched programs reported trustUnavailable for the unprovisioned experimental root.",
        "scope": "Physical update launched with an explicit action from the native test manager. Automatic discovery via the browser-to-Rust integration has separate receipts in web/.",
    }
    directory = OUT / "windows"
    directory.mkdir(exist_ok=True)
    for name, data in [("physical-upgrade.json", report), ("physical-provenance.json", provenance)]:
        (directory / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
