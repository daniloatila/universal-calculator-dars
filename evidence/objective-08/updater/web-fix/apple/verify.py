"""Reconcile the separate Apple Silicon Safari replay with the corrected web deployment."""
import argparse
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BUILD = 49416426242
SOURCE = "a2722b8a5c0390441436f0a4c7748c14be114ad3"
DIST = HERE.parents[2] / "platform-compatibility/distribution"
sys.path.insert(0, str(DIST))
import archives

# This CLI owns only its local evidence subtree. The archive cache and repository
# location still come from the existing collector. Never run the native matrix writer.
archives.PUBLIC = HERE
from archives import job_for, require, run_metadata, save, unpack, verify_attestation
from collect import build_history, frontend, native_record, validate_source
from replays import collect_replays
from resume import current
from signatures import inspect


def read(path):
    return json.loads(path.read_bytes())


def deployed(web):
    preflight, published, demo, ux = [
        read(HERE.parent / file) for file in ("pages-preflight.json", "public-publish.json",
                                               "public-demo.json", "ux/binding.json")]
    runtime = published["runtime"]
    key = "sorted_path_nul_raw_sha256_set_sha256"
    require(web["source"] == preflight["source"] == published["source"] == demo["source"] == ux["source"] == SOURCE
            and web["run"] == BUILD and web["run_url"] == preflight["run"] == published["run"]
            and web["archive_sha256"] == preflight["archive_digest"] == published["archive_digest"] == demo["artifact_sha256"]
            and web["service_worker_sha256"] == preflight["service_worker_sha256"]
            == published["service_worker_sha256"] == demo["service_worker_sha256"] == ux["worker"]
            and web["runtime_files"] == preflight["runtime"]["runtime_files"] == runtime["live_runtime_files"]
            == runtime["runtime_files"] == ux["runtime_files"] == 114
            and web["wasm_modules"] == ux["wasm_modules"] == 22
            and web[key] == preflight["runtime"][key] == runtime["live_runtime_digest"] == runtime[key] == ux[key]
            and runtime["pages_commit"] == published["published_commit"] == published["deployment"]["head_sha"]
            and published["deployment"]["conclusion"] == "success", "Replay frontend differs from Pages or UX")
    return {"source": SOURCE, "pages_commit": runtime["pages_commit"], "runtime_files": web["runtime_files"],
            "runtime_sha256": web[key], "service_worker_sha256": web["service_worker_sha256"],
            "archive_id": web["artifact_id"], "archive_sha256": web["archive_sha256"],
            "frontend_tar_sha256": web["packages"][0]["sha256"]}


def collect(replay):
    validate_source(SOURCE)
    run, inventory, jobs = run_metadata(BUILD)
    require(run["head_sha"] == SOURCE and run["conclusion"] == "success"
            and run["path"].split("@")[0] == ".github/workflows/ci.yml"
            and run["event"] == "workflow_dispatch", "Unexpected Apple build")
    jobs, incidents = build_history(run, jobs)
    attest = job_for(jobs, "attest", mobile=True)
    require(attest["conclusion"] == "success", "Missing provenance job")
    records = {}
    for target in ("frontend", "ios-ipados"):
        job = job_for(jobs, target, mobile=True)
        require(job["conclusion"] == "success", "Apple producer did not pass")
        archive = inventory["candidate-" + target]
        folder = unpack(run, archive)
        if target == "frontend":
            packages, details = frontend(folder)
        else:
            packages, receipt = native_record(target, folder, archive, run, jobs, inventory)
            details = {"receipt": "ios-ipados/ios-ipados.json"}
            save(HERE / details["receipt"], receipt)
        verified = [{**p, "attestation": verify_attestation(folder / p["name"], p["sha256"], run),
                     "publisher_signature": inspect(folder / p["name"], target)} for p in packages]
        records[target] = {"target": target, "source": SOURCE, "run": BUILD, "run_url": run["html_url"],
                           "job": job["html_url"], "job_conclusion": job["conclusion"],
                           "artifact_id": archive["id"], "archive_sha256": archive["digest"],
                           "packages": verified, **details}
    deployed(records["frontend"])
    require(len({p["sha256"] for r in records.values() for p in r["packages"]}) == 3, "Unexpected subjects")
    replay_run, _, replay_jobs = run_metadata(replay, replay_history=True)
    require(replay_run["head_sha"] == SOURCE and replay_run["path"].split("@")[0] == ".github/workflows/ci.yml"
            and replay_run["event"] == "workflow_dispatch",
            "Unexpected replay source")
    _, replay_incidents = build_history(replay_run, replay_jobs)
    observations = collect_replays([replay], SOURCE, records)
    require(len(observations) == 1 and observations[0]["target"] == "ios-ipados", "Expected one iOS replay")
    records["ios-ipados"]["runtime_replays"] = observations
    save(HERE / "artifact-manifest.json", {
        "source_commit": SOURCE, "build": BUILD, "attestation_job": attest["html_url"],
        "build_attempt": run["run_attempt"], "replay": replay, "replay_attempt": replay_run["run_attempt"],
        "nonpassing_jobs": incidents + replay_incidents, "artifacts": list(records.values()),
        "scope": "Additional Safari replay inputs only. Excluded from the native package inventory."})


def reconcile():
    architecture = runpy.run_path(str(DIST / "verify-intel.py"))["architecture"]
    apple, web = architecture(HERE, "aarch64")
    replay, = apple["replays"]
    returns = current(HERE, SOURCE)
    result = {"deployment": deployed(web), "observations": apple, "returns": returns,
              "scope": "Simulator loopback test. The public demo and update transitions have separate receipts."}
    save(HERE / "reconciliation.json", result)
    print("Safari", replay["safari"], "XCUITest", apple["xcui_observations"])
    print("Confirmed returns", sum(row["confirmed_returns"] or 0 for row in returns))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=int, help="Fetch this replay and verify the build's three attested inputs")
    args = parser.parse_args()
    if args.replay:
        collect(args.replay)
    reconcile()
