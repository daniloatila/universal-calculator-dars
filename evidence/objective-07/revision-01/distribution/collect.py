"""Verify candidate packages and optional replays for one exact DARS 0.9.1 source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tarfile
import tomllib

from archives import PUBLIC, ROOT, REPO, SIGNER, PREDICATE, ISSUER, digest, job_for, require, run_metadata, save, unpack, verify_attestation
from replays import collect_replays, revision_matrix

DISTRIBUTION = ROOT / "scripts/distribution"
NATIVE_COLLECTOR = runpy.run_path(str(DISTRIBUTION / "collect-native.py"))
TARGETS = NATIVE_COLLECTOR["TARGETS"]
SUFFIXES = {".exe", ".msi", ".zip", ".deb", ".rpm", ".appimage", ".dmg", ".apk", ".aab", ".ipa"}


def validate_source(commit):
    require(re.fullmatch("[0-9a-f]{40}", commit), "Supply the full source commit")
    def source(path):
        return subprocess.check_output(["git", "-C", str(ROOT), "show", f"{commit}:{path}"])
    versions = [json.loads(source("apps/web/package.json"))["version"],
                tomllib.loads(source("apps/desktop/Cargo.toml").decode())["package"]["version"],
                json.loads(source("apps/desktop/tauri.conf.json"))["version"]]
    require(versions == ["0.9.1"] * 3, "Source is not the 0.9.1 revision")


def native_record(target, folder, archive, run, jobs):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    require(manifest["source_commit"] == manifest["checkout_commit"] == run["head_sha"]
            and manifest["hosted_checkout"] is True and str(manifest["github_run"]) == str(run["id"]),
            "Native manifest source or build run mismatch")
    declared_target = {"android": "android-arm64-x86_64",
                       "ios-ipados": "ios-simulator-and-arm64-device"}.get(target, target)
    require(manifest["target"] == declared_target, "Unexpected target declared by package manifest")
    members = {f["name"]: f for f in manifest["files"]}
    require(len(members) == len(manifest["files"]) and set(members) ==
            {f.name for f in folder.iterdir() if f.name != "manifest.json"}, "Native file inventory mismatch")
    for name, member in members.items():
        path = folder / name
        require(member["bytes"] == path.stat().st_size and member["sha256"] == digest(path), "Native member mismatch: " + name)
    packages = [item for item in manifest["files"] if Path(item["name"]).suffix.lower() in SUFFIXES]
    require(packages, "No native packages")
    job = job_for(jobs, target, mobile=target in {"android", "ios-ipados"})
    receipt = {"target": target, "commit": run["head_sha"], "run": run["html_url"],
               "job": job["html_url"], "conclusion": job["conclusion"], "artifact_id": archive["id"],
               "archive_digest_github": archive["digest"], "artifact_manifest_sha256": digest(folder / "manifest.json"),
               "files": manifest["files"], "smoke": {n: json.loads((folder / n).read_bytes())
               for n in NATIVE_COLLECTOR["SMOKES"] if n in members},
               "inspected_binary_headers": json.loads(subprocess.check_output(
                   [sys.executable, str(DISTRIBUTION / "inspect-packages.py"), target, str(folder)]))}
    for binary in receipt["inspected_binary_headers"].values():
        if isinstance(binary, dict) and "version" in binary:
            require(binary["version"] == "0.9.1", "Native binary version differs from source")
    if target == "android":
        build = job_for(jobs, "android-build", mobile=True)
        require(build["conclusion"] == "success", "Android producer did not pass")
        receipt["build_job"] = build["html_url"]
    return packages, receipt


def frontend(folder):
    require({p.name for p in folder.iterdir()} == {"SHA256SUMS", "frontend.tar.gz"}, "Unexpected frontend inventory")
    packed = folder / "frontend.tar.gz"
    checksum = digest(packed)
    require((folder / "SHA256SUMS").read_text().split() == [checksum, packed.name], "Frontend checksum mismatch")
    with tarfile.open(packed) as archive:
        files = {t.name.removeprefix("./"): t for t in archive if t.isfile()}
        wasm_count = sum(name.endswith(".wasm") for name in files)
        require(wasm_count == 22 and "index.html" in files and "dars-worker.js" in files, "Unexpected web distribution")
        with archive.extractfile(files["dars-worker.js"]) as worker:
            worker_sha = hashlib.file_digest(worker, "sha256").hexdigest()
    return [{"name": packed.name, "bytes": packed.stat().st_size, "sha256": checksum}], {
        "wasm_modules": wasm_count, "service_worker_sha256": worker_sha}


def collect(builds, replays, commit):
    validate_source(commit)
    collected = {}
    for spec in builds:
        run_id, _, selection = spec.partition(":")
        run, records, jobs = run_metadata(int(run_id))
        require(run["head_sha"] == commit, "The package run is from a different commit")
        selected = selection.split(",") if selection else [t for t in [*TARGETS, "frontend"] if "candidate-"+t in records]
        require(set(selected) <= set(TARGETS) | {"frontend"}, "Unknown target")
        for target in selected:
            require(target not in collected, f"Select only one producer per target: {target}")
            archive = records["candidate-" + target]
            folder = unpack(run, archive)
            if target == "frontend":
                job = job_for(jobs, "frontend", mobile=True)
                require(job["conclusion"] == "success", "Frontend producer did not pass")
                packages, extra = frontend(folder)
                receipt_file = None
            else:
                packages, receipt = native_record(target, folder, archive, run, jobs)
                receipt_file = f"{TARGETS[target]}/{target}.json"
                save(PUBLIC / receipt_file, receipt)
                job = {"html_url": receipt["job"], "conclusion": receipt["conclusion"]}
                extra = {"manifest_sha256": receipt["artifact_manifest_sha256"]}
            verified = []
            for package in packages:
                attestation = verify_attestation(folder / package["name"], package["sha256"], run)
                verified.append({**package, "attestation": attestation})
            collected[target] = {"target": target, "source": commit, "run": run["id"], "run_url": run["html_url"],
                    "artifact_id": archive["id"], "archive_bytes": archive["size_in_bytes"],
                    "archive_sha256": archive["digest"], "archive_url": f"{run['html_url']}/artifacts/{archive['id']}",
                    "job": job["html_url"], "job_conclusion": job["conclusion"], "receipt": receipt_file,
                    "packages": verified, **extra}
    require(set(collected) == set(TARGETS) | {"frontend"}, "The complete matrix needs an archive for every target and frontend")
    replay_records = collect_replays(replays, commit, collected)
    manifest = {"schema": 1, "version": "0.9.1", "source_commit": commit,
                "source_url": f"https://github.com/{REPO}/commit/{commit}", "release_channel": "development",
                "attestation_policy": {"signer_workflow": SIGNER, "predicate": PREDICATE, "issuer": ISSUER,
                                       "self_hosted_runners": False},
                "artifacts": list(collected.values()), "replays": replay_records}
    sbom = PUBLIC / "sbom/components.cdx.json"
    if sbom.is_file():
        component = json.loads(sbom.read_bytes()).get("metadata", {}).get("component", {})
        require(component.get("version") == "0.9.1", "Unexpected SBOM version")
        manifest["dependency_inventory"] = {"file": "sbom/components.cdx.json", "sha256": digest(sbom)}
    save(PUBLIC / "artifact-manifest.json", manifest)
    save(PUBLIC / "platform-matrix.json", revision_matrix(commit, collected, replay_records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--build", action="append", required=True, metavar="RUN[:TARGET,...]")
    parser.add_argument("--replay", action="append", default=[], type=int, metavar="RUN")
    args = parser.parse_args()
    collect(args.build, args.replay, args.source)
