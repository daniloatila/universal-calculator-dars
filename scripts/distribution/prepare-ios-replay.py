"""Verify both hosted archives and stage the original iOS simulator app and frontend."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import runpy
import subprocess
import sys
import tarfile
import zipfile

shared = runpy.run_path(str(Path(__file__).with_name("fetch-review-package.py")))
metadata, file_hash, repo = shared["metadata"], shared["file_hash"], shared["REPO"]


def prepare(run_id, stage, output):
    if not re.fullmatch(r"[1-9][0-9]{0,12}", run_id):
        raise ValueError("Invalid GitHub run ID")
    run = metadata("actions/runs/" + run_id)
    source = run["head_sha"]
    if (run["head_repository"]["full_name"] != repo or run["head_branch"] != shared["BRANCH"]
            or run["path"].split("@")[0] != ".github/workflows/ci.yml"):
        raise ValueError("Unexpected source repository, workflow or branch")
    artifacts = metadata(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    record = {"source": source, "run": run_id, "artifacts": {}}
    for target in ("frontend", "ios-ipados"):
        matches = [a for a in artifacts if a["name"] == "candidate-" + target and not a["expired"]]
        if len(matches) != 1:
            raise ValueError(f"Expected one unexpired {target} archive")
        artifact = matches[0]
        if artifact["workflow_run"]["head_sha"] != source or str(artifact["workflow_run"]["id"]) != run_id:
            raise ValueError("Artifact source does not match the requested run")
        archive = stage / (target + ".zip")
        with archive.open("xb") as stream:
            subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{artifact['id']}/zip"],
                           stdout=stream, check=True)
        if artifact["size_in_bytes"] != archive.stat().st_size or "sha256:" + file_hash(archive) != artifact["digest"]:
            raise ValueError("Downloaded artifact digest or size does not match GitHub")
        record["artifacts"][target] = {"id": artifact["id"], "digest": artifact["digest"]}
        with zipfile.ZipFile(archive) as bundle:
            if target == "frontend":
                packed = bundle.read("frontend.tar.gz")
                digest = hashlib.sha256(packed).hexdigest()
                if bundle.read("SHA256SUMS").decode().split() != [digest, "frontend.tar.gz"]:
                    raise ValueError("Frontend payload digest mismatch")
                record["frontend_tar_sha256"] = digest
                with tarfile.open(fileobj=io.BytesIO(packed), mode="r:gz") as tar:
                    members = tar.getmembers()
                    if any(not (m.isfile() or m.isdir()) for m in members):
                        raise ValueError("Unexpected frontend archive member")
                    tar.extractall(stage / "frontend", members=members, filter="data")
                continue
            manifest = json.loads(bundle.read("manifest.json"))
            if (manifest["source_commit"] != source or str(manifest["github_run"]) != run_id
                    or manifest["target"] not in {"ios-arm64-simulator-and-device", "ios-simulator-and-arm64-device"}):
                raise ValueError("Simulator manifest identity mismatch")
            record["manifest_target"] = manifest["target"]
            name = "dars-simulator-app.zip"
            expected, = [item for item in manifest["files"] if item["name"] == name]
            app_archive = stage / "simulator" / name
            app_archive.parent.mkdir()
            app_archive.write_bytes(bundle.read(name))
            if file_hash(app_archive) != expected["sha256"] or app_archive.stat().st_size != expected["bytes"]:
                raise ValueError("Simulator payload differs from its build manifest")
            record["simulator_package"] = expected
            with zipfile.ZipFile(app_archive) as app:
                for member in app.infolist():
                    path = PurePosixPath(member.filename)
                    if path.is_absolute() or ".." in path.parts or "\\" in member.filename:
                        raise ValueError("Unexpected app archive path")
    record["binary_headers"] = json.loads(subprocess.check_output([sys.executable,
                                Path(__file__).with_name("inspect-packages.py"), "ios", stage / "simulator"]))["simulator"]
    if record["manifest_target"] == "ios-arm64-simulator-and-device" and record["binary_headers"]["architecture"] != "aarch64":
        raise ValueError("Simulator binary differs from ARM64 manifest")
    if not (stage / "frontend/index.html").is_file() or len(list((stage / "frontend/assets").glob("*.wasm"))) != 22:
        raise ValueError("Frontend lacks the production entry point or its 22 WASM engines")
    (output / "source.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    prepare(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
