"""Verify candidate packages and optional replays for one exact DARS 0.9.1 source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tarfile
import tomllib

from archives import PUBLIC, ROOT, REPO, SIGNER, PREDICATE, ISSUER, api, digest, job_for, require, run_metadata, save, unpack, verify_attestation
from replays import collect_replays, revision_matrix
from signatures import authenticode, inspect

DISTRIBUTION = ROOT / "scripts/distribution"
NATIVE_COLLECTOR = runpy.run_path(str(DISTRIBUTION / "collect-native.py"))
TARGETS = NATIVE_COLLECTOR["TARGETS"]
SUFFIXES = {".exe", ".msi", ".zip", ".deb", ".rpm", ".appimage", ".dmg", ".apk", ".aab", ".ipa"}


def receipt_digest(path):
    # Tracked JSON uses LF in Git even when a Windows producer wrote CRLF.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def build_history(run, current_jobs):
    # A targeted rerun gives the untouched jobs new URLs but copies their original timestamps.
    # Keep the URL of the actual execution and the cause of each failed or cancelled attempt.
    def execution(job):
        return job["name"], job["started_at"], job["completed_at"], job["conclusion"]

    executions = {}
    for attempt in range(1, run["run_attempt"] + 1):
        jobs = current_jobs if attempt == run["run_attempt"] else api(
            f"actions/runs/{run['id']}/attempts/{attempt}/jobs?per_page=100")["jobs"]
        for job in jobs:
            executions.setdefault(execution(job), job)
    failures = []
    for job in executions.values():
        if job["conclusion"] not in {"failure", "cancelled", "timed_out"}:
            continue
        record = {"name": job["name"], "url": job["html_url"], "conclusion": job["conclusion"],
                  "attempt": job["run_attempt"], "failed_steps": [
                      s["name"] for s in job.get("steps", []) if s["conclusion"] == "failure"]}
        if job["conclusion"] == "cancelled" and not job["steps"]:
            annotations = api(f"check-runs/{job['id']}/annotations")
            if any("not acquired by Runner of type hosted" in a["message"] for a in annotations):
                record["reason"] = "GitHub could not allocate a hosted runner."
        failures.append(record)
    return [executions[execution(job)] for job in current_jobs], failures


def validate_source(commit):
    require(re.fullmatch("[0-9a-f]{40}", commit), "Supply the full source commit")
    def source(path):
        return subprocess.check_output(["git", "-C", str(ROOT), "show", f"{commit}:{path}"])
    versions = [json.loads(source("apps/web/package.json"))["version"],
                tomllib.loads(source("apps/desktop/Cargo.toml").decode())["package"]["version"],
                json.loads(source("apps/desktop/tauri.conf.json"))["version"]]
    require(versions == ["0.9.1"] * 3, "Source is not the 0.9.1 revision")


def native_record(target, folder, archive, run, jobs, archives):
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
    captures = []
    for name, member in members.items():
        if name.endswith(".png"):
            path = folder / name
            with path.open("rb") as stream:
                require(stream.read(8) == b"\x89PNG\r\n\x1a\n", "Unexpected native capture format")
            relative = f"{TARGETS[target]}/captures/{target}/{name}"
            dest = PUBLIC / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            captures.append({"path": relative, "sha256": member["sha256"]})
    receipt["captures"] = captures
    if job["conclusion"] != "success":
        receipt["failed_steps"] = [s["name"] for s in job.get("steps", []) if s["conclusion"] == "failure"]
        if target == "android":
            log = subprocess.check_output(["gh", "api", "--allow-escape-sequences", f"repos/{REPO}/actions/jobs/{job['id']}/logs"])
            match = re.search(rb"\['adb', 'shell', 'uiautomator', 'dump', [^\r\n]+?returned non-zero exit status (\d+)", log)
            if match:
                receipt["uiautomator_dump_exit"] = int(match[1])
    if target == "android":
        build = job_for(jobs, "android-build", mobile=True)
        require(build["conclusion"] == "success", "Android producer did not pass")
        inputs = archives["android-build-input"]
        original = unpack(run, inputs)
        require({p.name for p in original.iterdir() if p.suffix.lower() in {".apk", ".aab"}} ==
                {p["name"] for p in packages}, "Android producer has different package names")
        sums = {name.lstrip("*"): checksum for checksum, name in
                (line.split(maxsplit=1) for line in (original / "SHA256SUMS").read_text().splitlines() if line.strip())}
        for p in packages:
            original_file = original / p["name"]
            require(sums[p["name"]] == digest(original_file) == p["sha256"] and original_file.stat().st_size == p["bytes"],
                    "Android producer bytes differ from archived emulator inputs")
        receipt["packaging_smoke_job"] = {"url": job["html_url"], "conclusion": job["conclusion"],
            "failed_steps": receipt.pop("failed_steps", []), "uiautomator_dump_exit": receipt.pop("uiautomator_dump_exit", None)}
        receipt["producer_input"] = {"archive_id": inputs["id"], "archive_sha256": inputs["digest"],
            "archive_url": f"{run['html_url']}/artifacts/{inputs['id']}", "verified_files": packages}
        receipt["job"], receipt["conclusion"] = build["html_url"], build["conclusion"]
    return packages, receipt


def frontend(folder):
    require({p.name for p in folder.iterdir()} == {"SHA256SUMS", "frontend.tar.gz"}, "Unexpected frontend inventory")
    packed = folder / "frontend.tar.gz"
    checksum = digest(packed)
    require((folder / "SHA256SUMS").read_text().split() == [checksum, packed.name], "Frontend checksum mismatch")
    with tarfile.open(packed) as archive:
        members = [t for t in archive if t.isfile()]
        files = {t.name.removeprefix("./"): t for t in members}
        require(len({name.lower() for name in files}) == len(members), "Ambiguous frontend paths")
        wasm_count = sum(name.endswith(".wasm") for name in files)
        require(wasm_count == 22 and "index.html" in files and "dars-worker.js" in files, "Unexpected web distribution")
        runtime = hashlib.sha256()
        for name in sorted(files, key=str.lower):
            with archive.extractfile(files[name]) as member:
                file_sha = hashlib.file_digest(member, "sha256")
            runtime.update(name.encode() + b"\0" + file_sha.digest())
            if name == "dars-worker.js":
                worker_sha = file_sha.hexdigest()
    return [{"name": packed.name, "bytes": packed.stat().st_size, "sha256": checksum}], {
        "wasm_modules": wasm_count, "service_worker_sha256": worker_sha,
        "runtime_files": len(files), "sorted_path_nul_raw_sha256_set_sha256": runtime.hexdigest()}


def local_reviews(commit):
    sdk_path = PUBLIC / "sdk/verification.json"
    sdk = json.loads(sdk_path.read_bytes())
    require(not sdk["published_to_registry"] and len(sdk["packages"]) == 3, "Unexpected SDK delivery")
    packages = []
    for item in sdk["packages"]:
        name = item["file"]
        require(Path(name).name == name and "-0.9.1." in name, "Unexpected SDK filename")
        if name.endswith(".crate"):
            file = ROOT / "target/package" / name
            with tarfile.open(file) as archive:
                vcs = json.load(archive.extractfile(file.stem + "/.cargo_vcs_info.json"))
            require(vcs["git"] == {"sha1": commit}, "Crate VCS metadata mismatch")
            method = {"vcs_commit": commit}
        else:
            require(name == "dars-calculator-sdk-0.9.1.tgz", "Unexpected JavaScript archive")
            file = ROOT / "artifacts/objective-07/sdk" / name
            browser = sdk["browser"]
            require(browser["offlineNpmInstall"] and browser["version"] == "0.9.1"
                    and browser["packageSha256"] == item["sha256"], "npm consumer used another archive")
            method = {"offline_npm_install": True, "sdk_version_tested": browser["version"]}
        require(file.stat().st_size == item["bytes"] and digest(file) == item["sha256"], "Local SDK archive changed")
        packages.append({**item, **method})
    report = {"developer_packages": {"evidence": "sdk/verification.json", "evidence_sha256": receipt_digest(sdk_path),
               "packages": packages, "published_to_registry": False, "hosted_slsa_verified": False}}
    provenance_path, upgrade_path = [PUBLIC / "windows" / n for n in ("physical-provenance.json", "physical-upgrade.json")]
    if provenance_path.is_file() and upgrade_path.is_file():
        proof, observed = [json.loads(path.read_bytes()) for path in (provenance_path, upgrade_path)]
        require(proof["source"] == commit and proof["identical_before_after"] and observed["authenticated_installer"]
                and observed["previous_pe_version"] == "0.9.0" and observed["updated_pe_version"] == "0.9.1",
                "Physical update source or transition mismatch")
        pair = ROOT / "artifacts/objective-07" / ("nsis-upgrade-pair-" + commit[:7])
        require(digest(pair / "manifest.json") == proof["pair_manifest_sha256"], "Physical package manifest changed")
        packages = []
        for version, key in (("0.9.0", "previous"), ("0.9.1", "updated")):
            name = f"dars-upgrade-review-{version}-setup.exe"
            item, = [f for f in proof["files"] if f["name"] == name]
            require(digest(pair / name) == item["sha256"] == observed[key + "_setup_sha256"]
                    and (pair / name).stat().st_size == item["bytes"], "Physical installer mismatch")
            origin = proof["baseline"]["audited_source"] if key == "previous" else commit
            packages.append({**item, "version": version, "source": origin, "publisher_signature": authenticode(pair / name)})
        report["physical_upgrade_pair"] = {"environment": proof["environment"], "packages": packages,
            "hosted_slsa_verified": False, "source_verification": proof["source_verification"],
            "provenance": "windows/physical-provenance.json", "provenance_sha256": receipt_digest(provenance_path),
            "execution": "windows/physical-upgrade.json", "execution_sha256": receipt_digest(upgrade_path)}
    return report


def collect(builds, replays, commit):
    validate_source(commit)
    collected = {}
    source_runs = {}
    for spec in builds:
        run_id, _, selection = spec.partition(":")
        run, records, jobs = run_metadata(int(run_id))
        require(run["head_sha"] == commit, "The package run is from a different commit")
        jobs, failures = build_history(run, jobs)
        attest = job_for(jobs, "attest", mobile=True)
        require(attest["conclusion"] == "success", "Hosted attestation job did not pass")
        source_runs[run["id"]] = {"url": run["html_url"], "source": commit, "conclusion": run["conclusion"],
            "attestation_job": attest["html_url"], "attestation_conclusion": attest["conclusion"],
            "attempt": run["run_attempt"], "nonpassing_jobs": failures}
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
                packages, receipt = native_record(target, folder, archive, run, jobs, records)
                receipt_file = f"{TARGETS[target]}/{target}.json"
                save(PUBLIC / receipt_file, receipt)
                job = {"html_url": receipt["job"], "conclusion": receipt["conclusion"]}
                extra = {"manifest_sha256": receipt["artifact_manifest_sha256"]}
                if target == "android":
                    extra.update(producer_input=receipt["producer_input"], packaging_smoke_job=receipt["packaging_smoke_job"])
            verified = []
            for package in packages:
                attestation = verify_attestation(folder / package["name"], package["sha256"], run)
                verified.append({**package, "attestation": attestation,
                                 "publisher_signature": inspect(folder / package["name"], target)})
            if target == "android":
                require(len({p["publisher_signature"]["certificate_sha256"] for p in verified}) == 1,
                        "APK and AAB have different debug certificates")
            collected[target] = {"target": target, "source": commit, "run": run["id"], "run_url": run["html_url"],
                    "artifact_id": archive["id"], "archive_bytes": archive["size_in_bytes"],
                    "archive_sha256": archive["digest"], "archive_url": f"{run['html_url']}/artifacts/{archive['id']}",
                    "job": job["html_url"], "job_conclusion": job["conclusion"], "receipt": receipt_file,
                    "packages": verified, **extra}
    require(set(collected) == set(TARGETS) | {"frontend"}, "The complete matrix needs an archive for every target and frontend")
    replay_records = collect_replays(replays, commit, collected)
    for record in replay_records:
        collected[record["target"]].setdefault("runtime_replays", []).append(record)
    manifest = {"schema": 1, "version": "0.9.1", "source_commit": commit,
                "source_url": f"https://github.com/{REPO}/commit/{commit}", "release_channel": "development",
                "attestation_policy": {"signer_workflow": SIGNER, "predicate": PREDICATE, "issuer": ISSUER,
                                       "self_hosted_runners": False},
                "source_runs": list(source_runs.values()), "artifacts": list(collected.values()),
                "replays": replay_records, **local_reviews(commit)}
    previous = json.loads((PUBLIC.parent / "artifact-manifest.json").read_bytes())
    prior_hashes = {p["sha256"] for key in ("native_candidate_artifacts", "historical_native_artifacts")
                    for group in previous[key] for p in group["packages"]}
    prior_hashes.update(p["sha256"] for p in previous["developer_packages"])
    current_hashes = {p["sha256"] for group in collected.values() for p in group["packages"]}
    current_hashes.update(p["sha256"] for p in manifest["developer_packages"]["packages"])
    manifest["historical_digest_comparison"] = {"baseline": "../artifact-manifest.json",
        "prior_native_and_sdk_distinct_hashes": len(prior_hashes), "current_hosted_and_sdk_distinct_hashes": len(current_hashes),
        "intersection": sorted(prior_hashes & current_hashes), "physical_0_9_0_update_input_compared_separately": True}
    sbom = PUBLIC / "sbom/components.cdx.json"
    if sbom.is_file():
        component = json.loads(sbom.read_bytes()).get("metadata", {}).get("component", {})
        require(component.get("version") == "0.9.1", "Unexpected SBOM version")
        manifest["dependency_inventory"] = {"file": "sbom/components.cdx.json", "sha256": receipt_digest(sbom)}
    matrix = revision_matrix(commit, collected, replay_records)
    save(PUBLIC / "artifact-manifest.json", manifest)
    save(PUBLIC / "platform-matrix.json", matrix)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--build", action="append", required=True, metavar="RUN[:TARGET,...]")
    parser.add_argument("--replay", action="append", default=[], type=int, metavar="RUN")
    args = parser.parse_args()
    collect(args.build, args.replay, args.source)
