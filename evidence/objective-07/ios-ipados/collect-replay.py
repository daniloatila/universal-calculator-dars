"""Collect independently verified iPhone and iPad replay data from GitHub Actions."""
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-07-distribution-updates"


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def collect(run_id):
    run = api(f"actions/runs/{run_id}")
    if run["head_branch"] != BRANCH or run["head_repository"]["full_name"] != REPO:
        raise ValueError("Unexpected replay source")
    job, = [j for j in api(f"actions/runs/{run_id}/jobs?per_page=100")["jobs"] if j["name"] == "ios-runtime"]
    artifact, = [a for a in api(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
                 if a["name"] == "rendered-ios-ipados" and not a["expired"]]
    if job["status"] != "completed" or artifact["workflow_run"]["head_sha"] != run["head_sha"]:
        raise ValueError("Replay job not complete or archive source mismatch")
    data = subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/artifacts/{artifact['id']}/zip"])
    if len(data) != artifact["size_in_bytes"] or "sha256:" + sha256(data) != artifact["digest"]:
        raise ValueError("Invalid replay archive")
    families = ("iPhone", "iPad")
    allowed = {"source.json", "smoke.json"} | {
        name for family in families for name in (f"{family}-simulator.png", f"safari-{family}.png",
            f"safari-{family}.json", f"xcui-{family}.json", f"xcui-{family}-native.png", f"xcui-{family}-safari.png")
    }
    images, receipts, payloads = {}, {}, {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for item in archive.infolist():
            name = item.filename
            if name not in allowed or name in payloads or item.file_size > 20 * 1024 * 1024:
                raise ValueError("Unexpected replay archive member")
            content = archive.read(item)
            payloads[name] = content
            if name.endswith(".json"):
                receipts[name] = json.loads(content)
            else:
                if content[:8] != b"\x89PNG\r\n\x1a\n" or content[12:16] != b"IHDR":
                    raise ValueError("Invalid simulator frame")
                width, height = struct.unpack(">II", content[16:24])
                images[name] = {"sha256": sha256(content), "width": width, "height": height}
    source = receipts["source.json"]
    original = api("actions/runs/" + str(source["run"]))
    if original["head_sha"] != source["source"] or original["head_repository"]["full_name"] != REPO or original["head_branch"] != BRANCH:
        raise ValueError("Original package source mismatch")
    for name, record in source["artifacts"].items():
        published = api(f"actions/artifacts/{record['id']}")
        if (published["workflow_run"]["id"] != original["id"] or published["name"] != "candidate-" + name
                or published["digest"] != record["digest"]):
            raise ValueError("Original package archive identity mismatch")
    smoke = receipts.get("smoke.json", {})
    browsers = {k: v for k, v in receipts.items() if k.startswith("safari-")}
    isolated = receipts.get("xcui-iPad.json", {}).get("scope") == "isolated native iPad"
    if isolated and (set(receipts) != {"source.json", "xcui-iPad.json"}
                     or set(images) - {"xcui-iPad-native.png"}):
        raise ValueError("Unexpected files for isolated iPad native replay")
    if isolated and job["conclusion"] == "success" and (receipts["xcui-iPad.json"]["status"] != "passed"
            or set(receipts["xcui-iPad.json"]["surfaces"]) != {"native"}):
        raise ValueError("Successful isolated iPad job lacks its native result")
    for family in families:
        xcui = receipts.get(f"xcui-{family}.json")
        if xcui:
            if xcui["family"] != family or set(xcui["surfaces"]) - {"native", "safari"}:
                raise ValueError(f"Unexpected XCTest family or surface for {family}")
            for surface, proof in xcui["surfaces"].items():
                if (proof["keypad_readback"] != ["6", "6*", "6*7"] or proof["accessibility_result"] != "42"
                        or proof["keys"] != ["6", "Multiply", "7", "Calculate"] or proof["surface"] != surface
                        or proof["screenshot"] != f"xcui-{family}-{surface}.png" or proof["screenshot"] not in images):
                    raise ValueError(f"Incomplete XCTest touch evidence for {family} {surface}")
        browser = browsers.get(f"safari-{family}.json", {})
        if browser.get("status") == "passed":
            if (browser.get("environment") != family or browser.get("kind") != "simulator"
                    or browser.get("canonical_result") != "42" or browser.get("rendered_result") != "42"
                    or browser.get("keypad_readback") != ["6", "6*", "6*7"] or f"safari-{family}.png" not in images):
                raise ValueError(f"Safari result for {family} lacks its supporting checks")
            touch = browser.get("touch", {})
            if touch.get("status") == "passed" and (
                    touch.get("keypad_readback") != ["6", "6*", "6*7"]
                    or touch.get("rendered_result") != "42" or touch.get("canonical_result") != "42"):
                raise ValueError(f"Safari touch result for {family} lacks its supporting checks")
        native = [d for d in smoke.get("devices", []) if d["device"].startswith(family)]
        if job["conclusion"] == "success" and not isolated:
            if (len(native) != 1 or not {"install", "launch", "terminate", "uninstall", "read-calculator-labels-in-simulator-frame"}
                    .issubset(native[0]["checks"]) or len(native[0]["rendered_labels"]) < 2
                    or f"{family}-simulator.png" not in images):
                raise ValueError(f"Native result for {family} lacks its supporting checks")
    report = {"replay_run": run["html_url"], "replay_commit": run["head_sha"], "replay_job": job["html_url"],
              "conclusion": job["conclusion"], "archive_id": artifact["id"], "archive_digest": artifact["digest"],
              "source": source, "smoke": smoke, "safari": browsers, "screenshots": images}
    gestures = {k: v for k, v in receipts.items() if k.startswith("xcui-")}
    if gestures:
        report["xcui"] = gestures
    destination = Path(__file__).resolve().parent / f"replay-{run_id}"
    destination.mkdir(exist_ok=True)
    for name, content in payloads.items():
        (destination / name).write_bytes(content)
    (destination / "replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
    print(f"{job['conclusion']} · {source['source']} · {len(images)} simulator captures")


if __name__ == "__main__":
    collect(int(sys.argv[1]))
