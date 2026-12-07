"""Build source-bound review packages using the lockfile-pinned Tauri CLI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "apps/desktop"
CLI = ROOT / "scripts/distribution/node_modules/@tauri-apps/cli/tauri.js"
BUILD = Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "target")).resolve()
TEST_ID = "io.github.daniloatila.dars.upgradereview"
BASELINE_SOURCE = "50deaefb61cffbbd3b0a7f8369765798c5b0eda7"
AUDITED_BASELINE_SHA256 = "d7e7c63e9ea2fb07d3943603c900ecb00624e5c225d2dbd7256476838312fec7"


def run(*args, env=None):
    subprocess.run([str(arg) for arg in args], cwd=APP, env=env, check=True)


def tauri(*args, env=None):
    run("node", CLI, *args, env=env)


def capture(path, output, name=None):
    destination = output / (name or path.name)
    shutil.copyfile(path, destination)
    return destination


def single(folder, pattern):
    files = sorted(folder.glob(pattern))
    if len(files) != 1:
        raise ValueError(f"Expected one {pattern} in {folder}, found {[p.name for p in files]}")
    return files[0]


def build_desktop(args, output):
    binary_dir = BUILD / args.target / "release"
    bundle = binary_dir / "bundle"
    env = os.environ.copy()
    env.pop("DARS_UPDATE_PACKAGE", None)
    env["DARS_RELEASE_CHANNEL"] = "experimental"

    def build(packages, *, config=None, package_env=env):
        options = ["build", "--ci", "--target", args.target, "--bundles", packages]
        if config:
            options.extend(["--config", json.dumps(config, separators=(",", ":"))])
        tauri(*options, "--", "--locked", env=package_env)

    if args.kind == "windows-test":
        baseline = Path(os.environ.get("DARS_UPGRADE_BASELINE",
                            ROOT / "artifacts/objective-07/nsis-upgrade-pair-50deaef")).resolve()
        previous = baseline / "dars-upgrade-review-0.9.0-setup.exe"
        manifest = json.loads((baseline / "manifest.json").read_bytes())
        row, = (item for item in manifest["files"] if item["name"] == previous.name)
        with previous.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        if row["sha256"] != sha or row["bytes"] != previous.stat().st_size:
            raise ValueError("Previous installer does not match its build receipt")
        hosted_baseline = (env.get("GITHUB_ACTIONS") == "true"
                           and manifest["checkout_commit"] == BASELINE_SOURCE
                           and manifest["github_run"] == env.get("GITHUB_RUN_ID"))
        if not hosted_baseline and sha != AUDITED_BASELINE_SHA256:
            raise ValueError("Expected the archived physical baseline or this run's pinned baseline build")
        capture(previous, output)
        config = {"version": "0.9.1", "identifier": TEST_ID, "productName": "DARS Upgrade Review"}
        build("nsis", config=config, package_env={**env, "DARS_UPDATE_PACKAGE": "nsis"})
        source = single(bundle / "nsis", "DARS Upgrade Review_0.9.1_*-setup.exe")
        capture(source, output, "dars-upgrade-review-0.9.1-setup.exe")
    elif args.kind == "windows":
        build("msi")
        msi = single(bundle / "msi", "*0.9.1*.msi")
        capture(msi, output)
        with zipfile.ZipFile(output / f"dars-portable-{args.target}.zip", "w",
                             compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(binary_dir / "dars-desktop.exe", "dars-desktop.exe")
            archive.write(ROOT / "LICENSE", "LICENSE")
        build("nsis", package_env={**env, "DARS_UPDATE_PACKAGE": "nsis"})
        capture(single(bundle / "nsis", "Universal Calculator (DARS)_0.9.1_*-setup.exe"), output)
    elif args.kind == "linux":
        build("deb,rpm,appimage")
        for folder, pattern in (("deb", "*.deb"), ("rpm", "*.rpm"), ("appimage", "*.AppImage")):
            capture(single(bundle / folder, pattern), output)
    elif args.kind == "macos":
        build("app,dmg")
        capture(single(bundle / "dmg", "*.dmg"), output)
        app = single(bundle / "macos", "*.app")
        run("ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", app,
            output / f"dars-app-{args.target}.zip")


def ledger(output, target):
    files = []
    for path in sorted(output.iterdir()):
        if path.name == "manifest.json" or not path.is_file():
            continue
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        files.append({"name": path.name, "bytes": path.stat().st_size, "sha256": digest})
    if not files:
        raise ValueError("No review artifacts were produced")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    worktree = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    hosted = os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_SHA") == commit
    record = {"schema": 1, "candidate": True, "checkout_commit": commit,
              "source_commit": commit if hosted or not worktree else None,
              "hosted_checkout": hosted, "working_tree_changed": bool(worktree), "target": target,
              "github_run": os.environ.get("GITHUB_RUN_ID"), "files": files}
    if any(item["name"] == "dars-upgrade-review-0.9.0-setup.exe" for item in files):
        record["baseline"] = {"version": "0.9.0", "audited_source": BASELINE_SOURCE,
                              "archived_sha256": AUDITED_BASELINE_SHA256}
    (output / "manifest.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["windows", "windows-test", "macos", "linux", "manifest"])
    parser.add_argument("target")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if args.kind != "manifest":
        if any(output.iterdir()):
            parser.error("Use an empty output directory to bind the artifacts to this build")
        build_desktop(args, output)
    ledger(output, args.target)


if __name__ == "__main__":
    main()
