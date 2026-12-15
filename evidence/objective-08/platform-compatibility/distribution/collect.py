"""Verify candidate packages and optional replays for one exact DARS 1.0.0 source."""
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

from archives import PUBLIC, ROOT, PREVIOUS, REPO, SIGNER, PREDICATE, ISSUER, api, digest, job_for, require, run_metadata, save, unpack, verify_attestation
from replays import LINUX, collect_replays, revision_matrix, verify_rendered_replay
from signatures import inspect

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
        if job["conclusion"] == "failure" and job["name"].endswith(("android-build", "ios-runtime")):
            logs = subprocess.run(["gh", "api", "--allow-escape-sequences",
                                   f"repos/{REPO}/actions/jobs/{job['id']}/logs"], capture_output=True)
            if logs.returncode == 0 and re.search(
                    rb"Could not GET 'https://repo\.maven\.apache\.org/maven2/org/jetbrains/kotlin/[^\r\n]+"
                    rb"\r?\n[^\r\n]+Received status code 429 from server", logs.stdout):
                record["reason"] = "Maven Central returned HTTP 429 for the Kotlin Gradle dependencies."
            if logs.returncode == 0 and job["name"].endswith("ios-runtime") and re.search(
                    rb'Get "https://api\.github\.com/repos/' + re.escape(REPO.encode())
                    + rb'/actions/runs/[0-9]+/artifacts\?per_page=100":[^\r\n]+read: operation timed out',
                    logs.stdout):
                record["reason"] = "GitHub artifact metadata request timed out before the simulator download."
        failures.append(record)
    return [executions[execution(job)] for job in current_jobs], failures


def validate_source(commit):
    require(re.fullmatch("[0-9a-f]{40}", commit), "Supply the full source commit")
    def source(path):
        return subprocess.check_output(["git", "-C", str(ROOT), "show", f"{commit}:{path}"])
    versions = [json.loads(source("apps/web/package.json"))["version"],
                tomllib.loads(source("apps/desktop/Cargo.toml").decode())["package"]["version"],
                json.loads(source("apps/desktop/tauri.conf.json"))["version"]]
    require(versions == ["1.0.0"] * 3, "Source is not the 1.0.0 revision")


def hosted_baseline(run, jobs, archives):
    job = job_for(jobs, "upgrade-baseline", mobile=True)
    require(job["conclusion"] == "success", "Missing audited baseline build")
    archive = archives["previous-isolated-installer"]
    folder = unpack(run, archive)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    prior = json.loads((PREVIOUS / "windows/physical-provenance.json").read_bytes())
    file, = manifest["files"]
    name = "dars-upgrade-review-0.9.1-setup.exe"
    require(manifest["checkout_commit"] == manifest["source_commit"] == prior["source"]
            == "e7088da8af732d4da2050efe400095dc8ac9127c" and not manifest["working_tree_changed"]
            and int(manifest["github_run"]) == run["id"] and manifest["target"] == "x86_64-pc-windows-msvc"
            and file["name"] == name and (folder / name).stat().st_size == file["bytes"]
            and digest(folder / name) == file["sha256"], "Hosted baseline identity or digest mismatch")
    previous, = [p for p in prior["files"] if p["name"] == name]
    return {"archive_id": archive["id"], "archive_sha256": archive["digest"],
            "source": manifest["source_commit"], "job": job["html_url"], "rebuilt": file,
            "historical_physical_sha256": previous["sha256"], "identical_bytes": previous["sha256"] == file["sha256"],
            "scope": "Isolated test application rebuilt from the 0.9.1 source. Excluded from candidate package counts."}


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
            require(binary["version"] == "1.0.0", "Native binary version differs from source")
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
    if job["conclusion"] == "success" and (target in LINUX or target == "android"):
        verify_rendered_replay(target, receipt["smoke"], {Path(frame["path"]).name for frame in captures})
    if target == "x86_64-pc-windows-msvc":
        history = hosted_baseline(run, jobs, archives)
        if "hosted-upgrade.json" in receipt["smoke"]:
            upgrade = receipt["smoke"]["hosted-upgrade.json"]
            require(upgrade["previous_setup_sha256"] == history["rebuilt"]["sha256"],
                    "Hosted upgrade did not use this workflow's rebuilt baseline")
        receipt["hosted_baseline"] = history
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


def collect(builds, replays, commit, *, intel=False):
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
            print(f"Checking {target} from run {run_id}", flush=True)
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
    expected_targets = {"ios-ipados", "frontend"} if intel else set(TARGETS) | {"frontend"}
    require(set(collected) == expected_targets, "Incomplete package matrix")
    apple = json.loads((PUBLIC / collected["ios-ipados"]["receipt"]).read_bytes())
    architecture = apple["inspected_binary_headers"]["simulator"]["architecture"]
    require(architecture == ("x86_64" if intel else "aarch64"), "Unexpected simulator architecture")
    replay_records = collect_replays(replays, commit, collected)
    for record in replay_records:
        collected[record["target"]].setdefault("runtime_replays", []).append(record)
    manifest = {"schema": 1, "version": "1.0.0", "source_commit": commit,
                "source_url": f"https://github.com/{REPO}/commit/{commit}", "release_channel": "development",
                "attestation_policy": {"signer_workflow": SIGNER, "predicate": PREDICATE, "issuer": ISSUER,
                                       "self_hosted_runners": False},
                "source_runs": list(source_runs.values()), "artifacts": list(collected.values()),
                "replays": replay_records, "scope": "Intel simulator supplement" if intel else "Hosted review packages"}
    previous_path = PREVIOUS / "artifact-manifest.json"
    previous = json.loads(previous_path.read_bytes())
    require(previous["source_commit"] == "e7088da8af732d4da2050efe400095dc8ac9127c"
            and previous["version"] == "0.9.1", "Unexpected comparison baseline")
    prior_hashes = {p["sha256"] for group in previous["artifacts"] for p in group["packages"]}
    current_hashes = {p["sha256"] for group in collected.values() for p in group["packages"]}
    manifest["historical_digest_comparison"] = {
        "baseline": previous_path.relative_to(ROOT).as_posix(), "baseline_sha256": receipt_digest(previous_path),
        "prior_hosted_distinct_hashes": len(prior_hashes), "current_hosted_distinct_hashes": len(current_hashes),
        "intersection": sorted(prior_hashes & current_hashes)}
    sbom = ROOT / "evidence/objective-08/security-audit/components.cdx.json"
    component = json.loads(sbom.read_bytes()).get("metadata", {}).get("component", {})
    require(component.get("version") == "1.0.0", "Unexpected SBOM version")
    manifest["dependency_inventory"] = {"file": sbom.relative_to(ROOT).as_posix(), "sha256": receipt_digest(sbom)}
    print(f"Verified {len(current_hashes)} distinct hosted digests against {len(prior_hashes)} older digests.")
    if intel:
        save(PUBLIC / "artifact-manifest.json", manifest)
        return
    matrix = revision_matrix(commit, collected, replay_records)
    save(PUBLIC / "artifact-manifest.json", manifest)
    save(PUBLIC / "platform-matrix.json", matrix)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--build", action="append", required=True, metavar="RUN[:TARGET,...]")
    parser.add_argument("--replay", action="append", default=[], type=int, metavar="RUN")
    parser.add_argument("--intel", action="store_true", help="Verify the separate x86_64 Apple simulator build")
    args = parser.parse_args()
    if args.intel:
        import replays
        PUBLIC = PUBLIC / "intel"
        replays.PUBLIC = PUBLIC
    collect(args.build, args.replay, args.source, intel=args.intel)
