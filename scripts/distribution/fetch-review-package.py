"""Restore verified Linux or Android packages from an existing candidate build for UI replay."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-07-distribution-updates"
TARGETS = {"x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "android"}


def metadata(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{endpoint}"]))


def file_hash(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restore(run_id, target, output):
    if target not in TARGETS or not re.fullmatch(r"[1-9][0-9]{0,12}", run_id):
        raise ValueError("Expected a numeric run ID and a supported review target")
    run = metadata("actions/runs/"+run_id)
    if (run["head_repository"]["full_name"] != REPO or run["head_branch"] != BRANCH
            or run["path"].split("@")[0] != ".github/workflows/ci.yml"):
        raise ValueError("Unexpected source for a candidate archive")
    jobs = metadata(f"actions/runs/{run_id}/jobs?per_page=100")["jobs"]
    selected = ([j for j in jobs if j["name"]=="distribution / android-build"] if target=="android" else
                [j for j in jobs if j["name"].startswith("distribution / desktop (") and target in j["name"]])
    if len(selected) != 1 or selected[0]["conclusion"] != "success":
        raise ValueError("Expected a successful original packaging job")
    artifacts = metadata(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    candidates = [a for a in artifacts if a["name"] == "candidate-"+target and not a["expired"]]
    if len(candidates) != 1:
        raise ValueError("Cannot identify an unexpired candidate package")
    artifact = candidates[0]
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp)/"candidate.zip"
        with archive.open("wb") as file:
            subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{artifact['id']}/zip"], stdout=file,check=True)
        if archive.stat().st_size != artifact["size_in_bytes"] or "sha256:"+file_hash(archive) != artifact["digest"]:
            raise ValueError("Hosted archive digest/size mismatch")
        with zipfile.ZipFile(archive) as bundle:
            if bundle.getinfo("manifest.json").file_size > 131072:
                raise ValueError("Oversized candidate manifest")
            manifest=json.loads(bundle.read("manifest.json"))
            expected_target="android-arm64-x86_64" if target=="android" else target
            if (manifest["source_commit"] != run["head_sha"] or manifest["target"] != expected_target
                    or str(manifest["github_run"]) != run_id):
                raise ValueError("Candidate manifest source/target mismatch")
            extensions={".apk",".aab"} if target=="android" else {".deb",".rpm",".appimage"}
            packages = [f for f in manifest["files"] if Path(f["name"]).suffix.lower() in extensions]
            if len(packages)!=len(extensions) or {Path(f["name"]).suffix.lower() for f in packages}!=extensions:
                raise ValueError("Candidate package formats differ from the target contract")
            for item in packages:
                name=item["name"]
                if not re.fullmatch(r"[A-Za-z0-9_.+() -]+",name) or name in {".",".."}:
                    raise ValueError("Unsafe candidate filename")
                info=bundle.getinfo(name)
                if not 0 < info.file_size == item["bytes"] < 500*1024*1024:
                    raise ValueError("Package size mismatch")
                dest=output/name
                with bundle.open(info) as src, dest.open("xb") as file:
                    shutil.copyfileobj(src,file)
                if file_hash(dest)!=item["sha256"]:
                    raise ValueError("Package hash mismatch")
    if target=="android":
        (output/"SHA256SUMS").write_text("".join(f"{p['sha256']}  {p['name']}\n" for p in packages),encoding="ascii",newline="\n")
    record={"source":run["head_sha"],"target":target,"run":run["html_url"],"job":selected[0]["html_url"],
            "archive_id":artifact["id"],"archive_digest":artifact["digest"],"packages":packages}
    (output/"source.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf8")
    print(f"Verified the {target} archive and {len(packages)} package hashes from {run['head_sha']}.")


if __name__=="__main__":
    restore(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
