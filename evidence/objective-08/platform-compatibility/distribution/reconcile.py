"""Recheck the hosted manifests and compare every package against the DARS 0.9.1 inventory."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from archives import CACHE, PREVIOUS, PUBLIC, ROOT, REPO, SIGNER, PREDICATE, ISSUER, digest, require, save
from collect import receipt_digest, validate_source
from replays import compare_inputs, verify_rendered_replay, revision_matrix


def read(path):
    return json.loads(path.read_bytes())


def reconcile(base, source, previous, with_cache):
    candidate = read(base / "artifact-manifest.json")
    require(candidate["source_commit"] == source and candidate["version"] == "1.0.0", "Source or version mismatch")
    require(candidate["attestation_policy"] == {"signer_workflow": SIGNER, "issuer": ISSUER,
             "predicate": PREDICATE, "self_hosted_runners": False}, "Unexpected attestation policy")
    inventory = candidate["dependency_inventory"]
    require(inventory["file"] == "evidence/objective-08/security-audit/components.cdx.json"
            and inventory["sha256"] == receipt_digest(ROOT / inventory["file"]), "Wrong dependency inventory")
    require(candidate["historical_digest_comparison"]["baseline_sha256"] == receipt_digest(PREVIOUS / "artifact-manifest.json"),
            "Changed baseline")
    records = {item["target"]: item for item in candidate["artifacts"]}
    history = read(PUBLIC / "hosted-attempts.json")
    require(history["source"] == source, "Attempt history belongs to another source")
    runs = {r["run"]: r for r in history["runs"] if r["scope"] == "candidate" and r["source"] == source}
    expected = set(previous) if base == PUBLIC else {"frontend", "ios-ipados"}
    require(set(records) == expected and len(records) == len(candidate["artifacts"]), "Missing or duplicate target")
    comparisons, producers = [], []
    for target, row in records.items():
        require(row["source"] == source and row["run_url"] == f"https://github.com/{REPO}/actions/runs/{row['run']}",
                "Package producer identity mismatch")
        require(any(run["url"] == row["run_url"] and run["source"] == source
                    and run["attestation_conclusion"] == "success" for run in candidate["source_runs"]), "Missing producer run")
        run = runs[row["run"]]
        job, = [item for item in run["jobs"] if item["url"] == row["job"]]
        artifact, = [item for item in run["retained_artifacts"] if item["id"] == row["artifact_id"]]
        require(artifact["name"] == "candidate-" + target and artifact["digest"] == row["archive_sha256"]
                and artifact["bytes"] == row["archive_bytes"], "Retained artifact metadata changed")
        producer_attempt = next(item for item in run["attempts"] if item["attempt"] == job["attempt"])
        require(any(j["id"] == job["job_id"] for j in producer_attempt["executed_jobs"]),
                "Missing original job execution")
        later = [a for a in run["attempts"] if a["attempt"] > job["attempt"]]
        require(artifact["created_at"] >= producer_attempt["started_at"]
                and all(artifact["created_at"] <= a["started_at"] for a in later), "Conflicting archive time")
        producers.append({"target": target, "original_attempt": job["attempt"], "original_job": job["job_id"],
                          "latest_displayed_job": job["id_in_latest_listing"], "artifact_id": artifact["id"],
                          "archive_sha256": artifact["digest"], "retained_across_retry": bool(later)})
        archive = CACHE / str(row["run"]) / str(row["artifact_id"])
        if with_cache:
            raw = archive.with_suffix(".zip")
            require(raw.stat().st_size == row["archive_bytes"] and "sha256:" + digest(raw) == row["archive_sha256"],
                    "Changed GitHub ZIP")
        if row["receipt"]:
            native = read(base / row["receipt"])
            require(native["commit"] == source and native["archive_digest_github"] == row["archive_sha256"]
                    and native["artifact_manifest_sha256"] == row["manifest_sha256"], "Native receipt mismatch")
            if with_cache:
                require(digest(archive / "manifest.json") == row["manifest_sha256"], "Changed package inventory")
                for item in native["files"]:
                    require(digest(archive / item["name"]) == item["sha256"], "Changed native byte stream")
            for capture in native["captures"]:
                require(digest(base / capture["path"]) == capture["sha256"], "Changed capture")
        prior = {p["name"].replace("0.9.1", "1.0.0"): p for p in previous[target]["packages"]}
        require(len(row["packages"]) == len(prior) and {p["name"] for p in row["packages"]} == set(prior),
                "Package inventory changed for " + target)
        for package in row["packages"]:
            name = package["name"]
            attestation = package["attestation"]
            require(Path(attestation["subject"]).name == name and package["publisher_signature"]
                    and re.fullmatch(re.escape(row["run_url"]) + r"/attempts/\d+", attestation["invocation"]),
                    "Package provenance does not match the selected run")
            signed_on = int(attestation["invocation"].rsplit("/", 1)[-1])
            require(any(a["attempt"] == signed_on and any(j["name"].split(" / ")[-1] == "attest"
                        and j["conclusion"] == "success" for j in a["executed_jobs"]) for a in run["attempts"]),
                    "No successful attestation job on the reported attempt")
            if with_cache:
                path = archive / name
                require(digest(path) == package["sha256"] and path.stat().st_size == package["bytes"],
                        "Package bytes changed after collection")
            old = prior[name]
            comparisons.append({"target": target, "candidate": name, "sha256": package["sha256"],
                                "baseline": old["name"], "previous_sha256": old["sha256"],
                                "equal": old["sha256"] == package["sha256"], "delta_bytes": package["bytes"] - old["bytes"]})
    for replay in candidate["replays"]:
        record = read(base / replay["receipt"])
        require(record["harness_commit"] == replay["harness_commit"] == source, "Replay source mismatch")
        runtime, = [run for run in history["runs"] if run["scope"] == "runtime replay" and run["run"] == replay["run"]]
        job, = [j for attempt in runtime["attempts"] for j in attempt["executed_jobs"] if j["url"] == record["job"]]
        require(job["url"] == replay["job"] and job["conclusion"] == record["conclusion"] == replay["conclusion"],
                "Replay was reassigned to a different attempt")
        if with_cache:
            zip_file = CACHE / str(replay["run"]) / (str(record["archive_id"]) + ".zip")
            require("sha256:" + digest(zip_file) == record["archive_sha256"], "Replay ZIP changed")
        compare_inputs(record["target"], record["source"], records)
        for name, checksum in record["captures"].items():
            require(digest((base / replay["receipt"]).with_name(name)) == checksum, "Changed replay frame")
        if record["conclusion"] == "success":
            verify_rendered_replay(record["target"], record["observations"], record["captures"])
    retained = []
    if base == PUBLIC:
        first = read(base / "retained-attempt-1.json")
        require(first["source"] == source and first["run"] in runs, "Unexpected retained source")
        run = runs[first["run"]]
        require(any(j["url"] == first["attestation_job"] and j["conclusion"] == "success"
                    for j in run["attempts"][0]["executed_jobs"]), "Missing original attestation job")
        for item in first["artifacts"]:
            current = records[item["target"]]
            # Android's build job produces the binaries. The emulator job archives the same bytes with its receipts.
            upload_job = current["packaging_smoke_job"]["url"] if item["target"] == "android" else current["job"]
            require(current["run"] == first["run"] and upload_job == item["job"]
                    and current["artifact_id"] == item["artifact_id"]
                    and current["archive_sha256"] == item["archive_sha256"],
                    "A previous successful producer was replaced")
            for initial in item["packages"]:
                require(initial["signed"]["invocation"] == run["url"] + "/attempts/1"
                        and any(all(p[k] == initial[k] for k in ("name", "bytes", "sha256"))
                                for p in current["packages"]), "Retained artifact mismatch after retry")
                retained.append(initial["sha256"])
        require(len(set(retained)) == first["verified_subjects"] == 19, "Incomplete first-attempt inventory")
    return {"comparisons": comparisons, "producers": producers, "prior_attempt_matches": len(retained),
            "same_as_baseline": sum(item["equal"] for item in comparisons),
            "verified_package_subjects": len(comparisons), "archives": len(records),
            "replays": dict(Counter(replay["conclusion"] for replay in candidate["replays"]))}


def refresh_matrix():
    manifest = read(PUBLIC / "artifact-manifest.json")
    records = {item["target"]: item for item in manifest["artifacts"]}
    matrix = revision_matrix(manifest["source_commit"], records, manifest["replays"])
    simulators = read(PUBLIC / "apple-simulators.json")
    require(simulators["source"] == manifest["source_commit"], "Simulator comparison source mismatch")
    target_map = {"iOS simulator": "iPhone/native", "iPadOS simulator": "iPad/native",
                  "Safari iPhone": "iPhone/safari", "Safari iPad": "iPad/safari"}
    for row in matrix["targets"]:
        surface = target_map.get(row["target"])
        if not surface:
            continue
        row["touch_checks"] = []
        row["evidence"].extend(["apple-simulators.json", "apple-resume.json"])
        for architecture in simulators["runs"]:
            for replay in architecture["replays"]:
                confirmed = surface in replay["touch_confirmed"]
                check = {"architecture": architecture["architecture"], "surface": surface,
                         "job": replay["job"], "receipt": replay["receipt"], "confirmed": confirmed}
                if not confirmed and "incident" in replay and replay["incident"]["surface"] == surface:
                    check["observation"] = replay["incident"]["observation"]
                    check["incident_record"] = replay["incident_record"]
                    row["evidence"].append(replay["incident_record"])
                    limit = ("Intel simulator XCUITest could not tap 6 in iPhone Safari. "
                             "The separate DOM calculation reached 42. See individual replay outcomes.")
                    if limit not in row["limits"]:
                        row["limits"].append(limit)
                row["touch_checks"].append(check)
        for name in row["evidence"]:
            require((PUBLIC / name).is_file(), "Missing simulator evidence")
    save(PUBLIC / "platform-matrix.json", matrix)
    return {key: sum(row[key] for row in matrix["targets"]) for key in
            ("compiled", "packaged", "tested", "installation_verified", "update_verified", "distributed", "officially_supported")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--with-cache", action="store_true", help="Also rehash retained private GitHub ZIPs and members")
    args = parser.parse_args()
    validate_source(args.source)
    baseline = read(PREVIOUS / "artifact-manifest.json")
    require(baseline["version"] == "0.9.1" and baseline["source_commit"] == "e7088da8af732d4da2050efe400095dc8ac9127c",
            "Unexpected 0.9.1 source")
    prior = {item["target"]: item for item in baseline["artifacts"]}
    output = {"source": args.source, "baseline": baseline["source_commit"], "retained_bytes_rechecked": args.with_cache,
              "scope": "The collector verifies hosted attestations. This reconciliation checks receipt consistency and optionally rehashes the retained bytes."}
    for name, base in (("primary", PUBLIC), ("intel_supplement", PUBLIC / "intel")):
        output[name] = reconcile(base, args.source, prior, args.with_cache)
        print(name, output[name]["verified_package_subjects"], output[name]["same_as_baseline"], output[name]["replays"])
    output["platform_counts"] = refresh_matrix()
    save(PUBLIC / "reconciliation.json", output)
    print(output["platform_counts"])
