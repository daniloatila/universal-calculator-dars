"""Record sanitized job outcomes independently of package acceptance."""
import argparse
import re

from archives import PUBLIC, api, run_metadata, save, require
from collect import build_history


def history(run_id, source, scope):
    run, artifacts, current = run_metadata(run_id, replay_history=True)
    require(re.fullmatch("[a-f0-9]{40}", source) and run["head_sha"] == source,
            "Source mismatch in hosted execution history")
    jobs, failures = build_history(run, current)
    results = [{"name": job["name"], "url": job["html_url"], "status": job["status"],
                "conclusion": job["conclusion"], "attempt": job["run_attempt"],
                "job_id": job["id"], "id_in_latest_listing": displayed["id"]}
               for job, displayed in zip(jobs, current, strict=True)]
    attempts = []
    executed = set()
    for number in range(1, run["run_attempt"] + 1):
        row = run if number == run["run_attempt"] else api(f"actions/runs/{run_id}/attempts/{number}")
        require(row["id"] == run_id and row["head_sha"] == source and row["run_attempt"] == number,
                "Attempt identity mismatch")
        listing = current if number == run["run_attempt"] else api(
            f"actions/runs/{run_id}/attempts/{number}/jobs?per_page=100")["jobs"]
        actual_jobs = []
        for item in listing:
            key = item["name"], item["started_at"], item["completed_at"], item["conclusion"]
            if key not in executed and item["conclusion"] != "skipped":
                actual_jobs.append({"name": item["name"], "url": item["html_url"], "id": item["id"],
                                    "status": item["status"], "conclusion": item["conclusion"]})
            executed.add(key)
        attempts.append({"attempt": number, "started_at": row["run_started_at"], "status": row["status"],
                         "conclusion": row["conclusion"], "executed_jobs": actual_jobs})
    retained = []
    for name, item in sorted(artifacts.items()):
        require(item["workflow_run"]["head_sha"] == source and item["workflow_run"]["id"] == run_id,
                "Wrong archive producer")
        retained.append({"name": item["name"], "id": item["id"], "digest": item["digest"],
                         "bytes": item["size_in_bytes"], "created_at": item["created_at"]})
    return {"scope": scope, "run": run["id"], "url": run["html_url"], "source": source,
            "attempt": run["run_attempt"], "status": run["status"], "conclusion": run["conclusion"],
            "jobs": results, "attempts": attempts, "nonpassing": failures, "retained_artifacts": retained}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--build", action="append", type=int, default=[])
    parser.add_argument("--replay", action="append", type=int, default=[])
    parser.add_argument("--superseded", action="append", metavar="SOURCE:RUN", default=[])
    args = parser.parse_args()
    records = []
    for pair in args.superseded:
        source, run_id = pair.split(":")
        records.append(history(int(run_id), source, "superseded before package verification"))
    for scope, runs in (("candidate", args.build), ("runtime replay", args.replay)):
        for run_id in runs:
            records.append(history(run_id, args.source, scope))
    for record in records:
        print(record["run"], record["status"], record["conclusion"], len(record["retained_artifacts"]))
    save(PUBLIC / "hosted-attempts.json", {"source": args.source, "runs": records})
