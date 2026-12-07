"""Verify hosted replay archives and bind rendered results to the original compiled packages."""
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

PUBLIC = Path(__file__).resolve().parents[1]
PROJECT = PUBLIC.parents[1]
REPO = "daniloatila/universal-calculator-dars"
RUN = int(sys.argv[1])


def get(resource):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/" + resource]))


run = get(f"actions/runs/{RUN}")
if run["head_branch"] != "codex/objective-07-distribution-updates":
    raise ValueError("Unexpected replay branch")
jobs = get(f"actions/runs/{RUN}/jobs?per_page=100")["jobs"]
archives = get(f"actions/runs/{RUN}/artifacts?per_page=100")["artifacts"]
for target in sys.argv[2:]:
    name = "rendered-" + target
    archive, = [a for a in archives if a["name"] == name and not a["expired"]]
    raw = subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/artifacts/{archive['id']}/zip"])
    if len(raw) != archive["size_in_bytes"] or "sha256:" + hashlib.sha256(raw).hexdigest() != archive["digest"]:
        raise ValueError("Replay archive digest or size mismatch")
    group = "android" if target == "android" else "linux"
    job, = [j for j in jobs if (j["name"] == "android-runtime" if group == "android" else
                                 j["name"].startswith("linux-render (") and target in j["name"])]
    if job["status"] != "completed":
        raise ValueError("Replay still running")
    with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
        source = json.loads(bundle.read("source.json"))
        if source["target"] != target:
            raise ValueError("Unexpected replay target")
        product_run = int(source["run"].split("/")[-1])
        product = get(f"actions/runs/{product_run}")
        originals = get(f"actions/runs/{product_run}/artifacts?per_page=100")["artifacts"]
        original, = [a for a in originals if a["id"] == source["archive_id"] and a["name"] == "candidate-" + target]
        if source["source"] != product["head_sha"] or source["archive_digest"] != original["digest"]:
            raise ValueError("Replay does not identify the original candidate")
        cache = PROJECT / f"artifacts/objective-07/native-ci-runs/{product_run}" / original["name"]
        for package in source["packages"]:
            path = cache / package["name"]
            if path.parent != cache or path.is_symlink() or not path.is_file():
                raise ValueError("Unexpected original package path")
            with path.open("rb") as stream:
                if path.stat().st_size != package["bytes"] or hashlib.file_digest(stream, "sha256").hexdigest() != package["sha256"]:
                    raise ValueError("Replay used different package bytes")
        results, captures = {}, []
        prefix = f"replay-{RUN}-{target}"
        for member in bundle.infolist():
            filename = member.filename
            if Path(filename).name != filename or member.file_size > 20 * 1024 * 1024:
                raise ValueError("Unexpected replay artifact member")
            if filename.endswith(".json") and filename != "source.json":
                results[filename] = json.loads(bundle.read(member))
            if filename.endswith(".png"):
                data = bundle.read(member)
                if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
                    raise ValueError("Invalid screenshot PNG")
                width, height = struct.unpack(">II", data[16:24])
                relative = f"{group}/{prefix}-{filename}"
                (PUBLIC / relative).write_bytes(data)
                captures.append({"file": relative, "size_pixels": [width, height],
                                 "sha256": hashlib.sha256(data).hexdigest()})
        if job["conclusion"] == "success":
            smoke = results["smoke.json"]
            if group == "linux":
                if set(smoke["rendered"]) != {"deb", "appimage"} or not all(
                        r["expression"] == "6*7" and r["result"] == "42" for r in smoke["rendered"].values()):
                    raise ValueError("Missing rendered Linux calculator result")
            elif results["android-webview.json"]["result"] != "42" or smoke["device"] != "emulator":
                raise ValueError("Missing Android calculator result")
            elif "system-bar-clearance-and-contrast" in smoke["apk"]:
                bars = results["android-insets.json"]
                if (bars["webview"] != bars["restored_webview"]
                        or bars["webview"][1] < bars["system_bars"]["statusBars"][3]
                        or bars["webview"][3] > bars["system_bars"]["navigationBars"][1]
                        or bars["webview_with_keyboard"][3] > bars["keyboard"][1]
                        or bars["webview_with_keyboard"][3] >= bars["webview"][3]
                        or min(v["contrast_ratio"] for v in bars["bar_pixels"].values()) < 4.5):
                    raise ValueError("Android visual or keyboard receipt contradicts the lifecycle checks")
    report = {"schema": 1, "review_run": run["html_url"], "harness_commit": run["head_sha"],
              "job": job["html_url"], "conclusion": job["conclusion"], "archive_id": archive["id"],
              "archive_sha256": archive["digest"], "verified_original_packages": source,
              "results": results, "captures": captures}
    dst = PUBLIC / group / (prefix + ".json")
    dst.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(target, job["conclusion"], len(captures), "captures")
