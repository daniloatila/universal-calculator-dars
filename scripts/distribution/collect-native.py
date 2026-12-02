"""Verify downloaded GitHub native package artifacts before exporting small review receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "evidence/objective-07"
REPOSITORY = "daniloatila/universal-calculator-dars"
TARGETS = {
    "x86_64-pc-windows-msvc": "windows", "aarch64-pc-windows-msvc": "windows",
    "x86_64-unknown-linux-gnu": "linux", "aarch64-unknown-linux-gnu": "linux",
    "x86_64-apple-darwin": "macos", "aarch64-apple-darwin": "macos",
    "android": "android", "ios-ipados": "ios-ipados",
}
SMOKES = ("smoke.json", "fedora-rpm.json", "hosted-upgrade.json", "hosted-gui-upgrade.json",
          "hosted-webview-availability.json", "emulator-startup.json", "android-webview.json", "android-insets.json",
          "android-insets-diagnostic.json", "safari-macOS.json",
          "safari-iPhone.json", "safari-iPad.json")


def get(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/{endpoint}"]))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def collect(run_id, selected):
    run = get(f"actions/runs/{run_id}")
    if run["head_branch"] != "codex/objective-07-distribution-updates":
        raise RuntimeError("Expected the Objective 07 review branch")
    artifacts = {x["name"]: x for x in get(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]}
    jobs = get(f"actions/runs/{run_id}/jobs?per_page=100")["jobs"]
    for target in selected:
        name = "candidate-" + target
        record = artifacts[name]
        if record["expired"]:
            raise RuntimeError("Cannot validate an expired artifact")
        folder = ROOT / f"artifacts/objective-07/native-ci-runs/{run_id}/{name}"
        manifest = json.loads((folder / "manifest.json").read_bytes())
        if manifest["source_commit"] != run["head_sha"] or int(manifest["github_run"]) != run_id:
            raise RuntimeError("Manifest's source/run differs from GitHub")
        mobile_job = {"ios-ipados": "ios", "android": "android"}.get(target)
        matches = [job for job in jobs if (job["name"].split(" / ")[-1] == mobile_job
                   if mobile_job else target in job["name"])]
        if len(matches) != 1:
            raise RuntimeError("Missing or ambiguous platform job")
        job = matches[0]
        if job["status"] != "completed":
            raise RuntimeError("Platform job still running")
        expected = {f["name"]: f for f in manifest["files"]}
        if set(expected) != {f.name for f in folder.iterdir() if f.name != "manifest.json"}:
            raise RuntimeError("Archive directory differs from manifest")
        for item in expected.values():
            f = folder / item["name"]
            if (f.parent != folder or not f.is_file() or f.is_symlink() or
                    f.stat().st_size != item["bytes"] or digest(f) != item["sha256"]):
                raise RuntimeError("Artifact size, identity or digest mismatch")
        summary = {
            "schema": 1, "target": target, "commit": run["head_sha"], "run": run["html_url"],
            "job": job["html_url"], "conclusion": job["conclusion"], "artifact_id": record["id"],
            "archive_digest_github": record["digest"], "artifact_manifest_sha256": digest(folder / "manifest.json"),
            "files": manifest["files"], "smoke": {f: json.loads((folder/f).read_bytes())
                for f in SMOKES if f in expected},
        }
        summary["inspected_binary_headers"] = json.loads(subprocess.check_output([
            sys.executable, str(Path(__file__).with_name("inspect-packages.py")), target, str(folder)]))
        if target == "android":
            builds = [j for j in jobs if j["name"].split(" / ")[-1] == "android-build"]
            if builds:
                if len(builds) != 1 or builds[0]["conclusion"] != "success":
                    raise RuntimeError("No successful Android build supplying the tested binaries")
                summary["build_job"] = builds[0]["html_url"]
                summary["input_archive_digest_github"] = artifacts["android-build-input"]["digest"]
        if job["conclusion"] != "success":
            summary["failed_steps"] = [s["name"] for s in job["steps"] if s["conclusion"] == "failure"]
        output = PUBLIC / TARGETS[target]
        output.mkdir(parents=True, exist_ok=True)
        for item in expected.values():
            f = folder / item["name"]
            if f.suffix == ".png":
                shutil.copyfile(f, output / (target + "-" + f.name))
        write(output / (target + ".json"), summary)
        print(f"{target}: verified {len(expected)} artifact hashes, job {job['conclusion']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=int)
    p.add_argument("targets", nargs="+", choices=sorted(TARGETS))
    options = p.parse_args()
    collect(options.run, options.targets)
