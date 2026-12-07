"""Restore native review archives after checking their GitHub identity, digest and member hashes."""
import argparse
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import zipfile

PROJECT = Path(__file__).resolve().parents[3]
SHARED = runpy.run_path(str(PROJECT / "scripts/distribution/fetch-review-package.py"))
REPO, BRANCH = SHARED["REPO"], SHARED["BRANCH"]
metadata, file_hash = SHARED["metadata"], SHARED["file_hash"]
TARGETS = runpy.run_path(str(PROJECT / "scripts/distribution/collect-native.py"))["TARGETS"]


def restore(run, artifact, name, target, destination):
    archive_run = artifact["workflow_run"]
    if (archive_run["id"] != run["id"] or archive_run["head_sha"] != run["head_sha"]
            or archive_run["head_branch"] != BRANCH or artifact["expired"]):
        raise ValueError("Unexpected source or expired review archive")
    folder = destination / name
    with tempfile.TemporaryDirectory(dir=destination) as temporary:
        archive = Path(temporary) / "download.zip"
        with archive.open("xb") as stream:
            subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{artifact['id']}/zip"],
                           stdout=stream, check=True)
        if archive.stat().st_size != artifact["size_in_bytes"] or "sha256:"+file_hash(archive) != artifact["digest"]:
            raise ValueError("Downloaded archive differs from the GitHub artifact digest")
        with zipfile.ZipFile(archive) as bundle:
            manifest_file = bundle.getinfo("manifest.json")
            if manifest_file.file_size > 512 * 1024:
                raise ValueError("Unexpectedly large package manifest")
            manifest_bytes = bundle.read(manifest_file)
            manifest = json.loads(manifest_bytes)
            targets = {"android": {"android-arm64-x86_64"}, "ios-ipados": {
                "ios-arm64-simulator-and-device", "ios-simulator-and-arm64-device"}}
            if (manifest["source_commit"] != run["head_sha"] or int(manifest["github_run"]) != run["id"]
                    or manifest["target"] not in targets.get(target, {target})):
                raise ValueError("Unexpected target or source in the package manifest")
            expected = {item["name"]: item for item in manifest["files"]}
            if (len(expected) != len(manifest["files"]) or "manifest.json" in expected
                    or len(bundle.infolist()) != len(expected)+1
                    or set(bundle.namelist()) != set(expected)|{"manifest.json"}):
                raise ValueError("Unexpected package archive members")
            ready = Path(temporary)/"verified"
            ready.mkdir()
            (ready/"manifest.json").write_bytes(manifest_bytes)
            for leaf, item in expected.items():
                if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.() +\-]+", leaf) or Path(leaf).name != leaf
                        or not 0 < bundle.getinfo(leaf).file_size == item["bytes"] < 500 * 1024 * 1024):
                    raise ValueError("Unexpected package member name or size")
                path = ready/leaf
                with bundle.open(leaf) as incoming, path.open("xb") as outgoing:
                    shutil.copyfileobj(incoming, outgoing)
                if file_hash(path) != item["sha256"]:
                    raise ValueError("Individual member digest differs from the manifest")
            if folder.exists():
                if (folder.is_symlink() or {p.name for p in ready.iterdir()} != {p.name for p in folder.iterdir()}
                        or any((folder/p.name).is_symlink() or file_hash(p) != file_hash(folder/p.name) for p in ready.iterdir())):
                    raise ValueError(f"Existing local copy of {name} differs from this verified archive")
            else:
                ready.rename(folder)
    print(f"{name}: {artifact['id']}, {artifact['digest']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    parser.add_argument("targets", nargs="+", choices=sorted(TARGETS))
    args = parser.parse_args()
    run = metadata(f"actions/runs/{args.run}")
    if (run["head_repository"]["full_name"] != REPO or run["head_branch"] != BRANCH
            or run["path"].split("@")[0] != ".github/workflows/ci.yml"):
        raise ValueError("Unexpected candidate workflow, repository or branch")
    artifacts = metadata(f"actions/runs/{args.run}/artifacts?per_page=100")["artifacts"]
    destination = PROJECT / "artifacts/objective-07/native-ci-runs" / str(args.run)
    destination.mkdir(parents=True, exist_ok=True)
    for target in args.targets:
        name = "candidate-"+target
        artifact, = [item for item in artifacts if item["name"] == name and not item["expired"]]
        restore(run, artifact, name, target, destination)


if __name__ == "__main__":
    main()
