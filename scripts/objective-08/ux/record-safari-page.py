"""Reconcile the hosted iPhone SE touch results with the exact published review site."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "evidence/objective-08"
REPO = "daniloatila/universal-calculator-dars"


def github(path, raw=False):
    data = subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"], cwd=ROOT)
    return data if raw else json.loads(data)


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    args = parser.parse_args()
    public = json.loads((EV / "updater/web-fix/public-publish.json").read_bytes())
    run = github(f"actions/runs/{args.run}")
    assert run["event"] == "workflow_dispatch" and run["status"] == "completed"
    assert run["head_repository"]["full_name"] == REPO and run["head_branch"] == "codex/objective-08-global-audit"
    assert run["path"].split("@")[0] == ".github/workflows/ci.yml"
    jobs = github(f"actions/runs/{args.run}/jobs?per_page=100")["jobs"]
    job, = (j for j in jobs if j["name"] == "ios-runtime")
    assert any(step["name"] == "Check the published keypad in a short Safari viewport" for step in job["steps"])
    assert job["conclusion"] == run["conclusion"]
    artifacts = github(f"actions/runs/{args.run}/artifacts?per_page=100")["artifacts"]
    # A retry can retain the previous attempt's artifact under the same name.
    receipt, = (a for a in artifacts if a["name"] == "rendered-ios-ipados" and not a["expired"]
                and job["started_at"] <= a["created_at"] <= job["completed_at"])
    assert receipt["workflow_run"]["head_sha"] == run["head_sha"]
    payload = github(f"actions/artifacts/{receipt['id']}/zip", raw=True)
    assert len(payload) == receipt["size_in_bytes"]
    assert "sha256:" + sha256(payload).hexdigest() == receipt["digest"]
    frames = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        assert 2 <= len(archive.namelist()) <= 5
        assert max(item.file_size for item in archive.infolist()) < 5_000_000
        data = json.loads(archive.read("safari-se.json"))
        image = archive.read("dars-safari-se.png")
        for index, frame in enumerate(data.get("frames", [])):
            assert set(frame) == {"name", "start", "end", "swipeRequested", "resultExists", "resultFrame", "sha256"}
            assert frame["name"] == ("readback", "first", "settled")[index]
            assert 0 <= frame["start"] <= frame["end"]
            name = "dars-" + frame["name"] + ".png"
            frames[name] = archive.read(name)
            assert frames[name].startswith(b"\x89PNG\r\n\x1a\n")
            assert sha256(frames[name]).hexdigest() == frame["sha256"]
        assert sorted(archive.namelist()) == sorted(["dars-safari-se.png", "safari-se.json", *frames])
        if "frames" in data and data["success"]:
            assert len(frames) == 3 and data["frames"][2]["start"] - data["frames"][1]["end"] >= 4
    assert set(data.get("tipActions", [])) <= {"identified-tip-close", "named-close"}
    assert set(data) - {"tipActions", "frames"} == {"device","os","arch","pages","source","harness","exit","files","runtime_sha256",
                         "screenshot_sha256","xcode","observations","readback","success"}
    assert data["device"] == "iPhone SE (3rd generation)" and data["arch"] == "x86_64"
    assert data["source"] == public["source"] and data["pages"] == public["published_commit"]
    assert data["files"] == 114 and data["runtime_sha256"] == public["runtime"]["live_runtime_digest"]
    assert data["harness"] == run["head_sha"] and image.startswith(b"\x89PNG\r\n\x1a\n")
    assert sha256(image).hexdigest() == data["screenshot_sha256"]
    assert all(set(row) == {"key","step","exists","hittable","view","button"} for row in data["observations"])
    assert not re.search(r"/Users/|/private/|https?://",json.dumps(data))
    assert data["success"] == (job["conclusion"] == "success" and data["exit"] == 0)
    if data["success"]:
        assert data["readback"] == ["6","6*","6*7","42"]
        assert [r["key"] for r in data["observations"] if r["hittable"]] == ["6","Multiply","7","Calculate"]
    data.update(url=job["html_url"], attempt=run["run_attempt"], run=args.run,
                artifact=receipt["id"], archive_digest=receipt["digest"],
                scope="Separate Safari tab on a hosted Intel simulator. Only the pinned development web assets were served.")
    staging = ROOT / f"artifacts/objective-08/se-{args.run}"
    staging.mkdir(parents=True,exist_ok=True)
    for name, pixels in frames.items():
        (staging / name).write_bytes(pixels)
    (staging / "safari-se.png").write_bytes(image)
    (staging / "safari-se.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")
    print("Touch success", data["success"], "key observations", len(data["observations"]), "readback",data["readback"])


if __name__ == "__main__":
    main()
