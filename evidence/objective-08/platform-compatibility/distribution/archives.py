"""Read GitHub-hosted candidate and replay archives without executing their contents."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

PUBLIC = Path(__file__).resolve().parents[1]
ROOT = PUBLIC.parents[2]
PREVIOUS = ROOT / "evidence/objective-07/revision-01"
CACHE = ROOT / "artifacts/objective-08/distribution"
REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-08-global-audit"
SIGNER = REPO + "/.github/workflows/distribution.yml"
PREDICATE = "https://slsa.dev/provenance/v1"
ISSUER = "https://token.actions.githubusercontent.com"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def api(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{endpoint}"]))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        pending = Path(staging) / path.name
        pending.write_text(content, encoding="utf-8", newline="\n")
        pending.replace(path)


def run_metadata(run_id, *, replay_history=False):
    run = api(f"actions/runs/{run_id}")
    require(run["head_branch"] == BRANCH and run["head_repository"]["full_name"] == REPO
            and run["path"].split("@")[0] in {".github/workflows/ci.yml", ".github/workflows/distribution.yml"},
            "Run must originate in the DARS review branch and its distribution or verification workflow")
    records = api(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    jobs = api(f"actions/runs/{run_id}/jobs?per_page=100")["jobs"]
    require(len(records) < 100 and len(jobs) < 100, "Paginated run requires explicit collection")
    inventory = {}
    for item in records:
        key = item["name"]
        if key in inventory:
            require(replay_history and key == "rendered-ios-ipados" and run["run_attempt"] > 1,
                    "Ambiguous artifact inventory")
            key += "-" + str(item["id"])
        require(key not in inventory and all(r["id"] != item["id"] for r in inventory.values()),
                "Ambiguous artifact identity")
        inventory[key] = item
    return run, inventory, jobs


def job_for(jobs, name, mobile=False):
    suffix = "ios" if name == "ios-ipados" else name
    matching = [j for j in jobs if (j["name"].split(" / ")[-1] == suffix if mobile
                else suffix in j["name"])]
    require(len(matching) == 1 and matching[0]["status"] == "completed",
            f"Missing, ambiguous or incomplete job for {name}")
    return matching[0]


def unpack(run, record):
    require(isinstance(record["id"], int) and isinstance(run["id"], int)
            and not record["expired"] and record["workflow_run"]["head_sha"] == run["head_sha"]
            and int(record["workflow_run"]["id"]) == run["id"], "Archive and workflow identity differ")
    folder = CACHE / str(run["id"]) / str(record["id"])
    folder.mkdir(parents=True, exist_ok=True)
    packed = folder.with_suffix(".zip")
    if not packed.is_file() or packed.stat().st_size != record["size_in_bytes"] or "sha256:" + digest(packed) != record["digest"]:
        partial = packed.with_suffix(".part")
        with partial.open("wb") as stream:
            subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{record['id']}/zip"], stdout=stream, check=True)
        require(partial.stat().st_size == record["size_in_bytes"] and "sha256:" + digest(partial) == record["digest"],
                "Downloaded ZIP size or SHA-256 differs from GitHub")
        partial.replace(packed)
    with zipfile.ZipFile(packed) as archive:
        members = archive.infolist()
        names = {item.filename for item in members}
        require(len({name.casefold() for name in names}) == len(members), "Duplicate archive member")
        require(0 < len(members) <= 100 and sum(m.file_size for m in members) < 2 * 1024**3, "Unexpected ZIP scope")
        for item in members:
            name = item.filename
            require(re.fullmatch(r"[\w ().+_-]+", name) and Path(name).name == name
                    and name.rstrip(" .") == name and not getattr(os.path, "isreserved", lambda _: False)(name)
                    and not item.is_dir() and item.file_size < 1024**3
                    and not (folder / name).is_symlink(), "Unexpected archive member")
        for item in members:
            name = item.filename
            with archive.open(item) as src, (folder / name).open("wb") as dst:
                shutil.copyfileobj(src, dst)
    require({p.name for p in folder.iterdir()} == names, "Extracted directory differs from the archive")
    return folder


def verify_attestation(path, checksum, run):
    command = ["gh", "attestation", "verify", str(path), "--repo", REPO,
               "--source-ref", "refs/heads/" + BRANCH, "--source-digest", run["head_sha"],
               "--signer-workflow", SIGNER, "--cert-oidc-issuer", ISSUER,
               "--deny-self-hosted-runners", "--predicate-type", PREDICATE, "--format", "json"]
    for result in json.loads(subprocess.check_output(command)):
        statement = result["verificationResult"]["statement"]
        invocation = statement["predicate"]["runDetails"]["metadata"]["invocationId"]
        if not re.fullmatch(re.escape(run["html_url"]) + r"/attempts/\d+", invocation):
            continue
        for subject in statement["subject"]:
            if subject["digest"].get("sha256") == checksum and Path(subject["name"]).name == path.name:
                return {"subject": subject["name"], "invocation": invocation}
    raise ValueError("Missing SLSA subject matching the package, run and digest")
