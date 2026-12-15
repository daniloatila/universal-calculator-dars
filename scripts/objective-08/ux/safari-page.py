"""Run the pinned web files alone in Safari on a disposable iPhone SE simulator."""
import functools
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "artifacts/short-pages"
OUT = ROOT / "artifacts/ios-replay"
PAGES = "f1b60d0d4ef8f32e9cfd5715f45b4ba00851a1c3"
SOURCE = "a2722b8a5c0390441436f0a4c7748c14be114ad3"
EXPECTED = "b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1"


def capture(*cmd):
    return subprocess.check_output(cmd, text=True, timeout=90).strip()


def validate(site):
    if capture("git", "-C", site, "rev-parse", "HEAD") != PAGES:
        raise ValueError("Wrong Pages tree")
    base = site / "candidate"
    if json.loads((base / "source.json").read_bytes())["commit"] != SOURCE:
        raise ValueError("Wrong web revision")
    paths = sorted([p for p in base.rglob("*") if p.is_file() and p.name != "source.json"],
                   key=lambda p: p.relative_to(base).as_posix().lower())
    digest = sha256()
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(base.resolve()):
            raise ValueError("Unexpected site entry")
        digest.update(path.relative_to(base).as_posix().encode() + b"\0" + sha256(path.read_bytes()).digest())
    if len(paths) != 114 or digest.hexdigest() != EXPECTED:
        raise ValueError("Runtime inventory mismatch")


def run():
    if os.environ.get("GITHUB_ACTIONS") != "true" or platform.system() != "Darwin":
        raise RuntimeError("Use only a disposable macOS Actions runner")
    validate(SITE)
    OUT.mkdir(exist_ok=True, parents=True)
    stage = Path(tempfile.mkdtemp(prefix="dars-se-", dir=os.environ["RUNNER_TEMP"]))
    project = stage / "xcui"
    shutil.copytree(ROOT / "scripts/distribution/ios-xcui", project)
    shutil.copyfile(Path(__file__).with_name("ShortScreenTests.swift"), project / "Tests/ShortScreenTests.swift")
    subprocess.run(["xcodegen", "generate"], cwd=project, check=True, timeout=120)
    sim = ["xcrun", "simctl"]
    devices = json.loads(capture(*sim, "list", "devices", "available", "-j"))["devices"]
    models = [(runtime, dev) for runtime, pool in devices.items() if ".iOS-" in runtime
              for dev in pool if dev["name"] == "iPhone SE (3rd generation)"]
    if not models:
        raise RuntimeError("No iPhone SE (3rd generation) available")
    runtime, dev = models[-1]
    device = dev["udid"]
    cmd = ["xcodebuild", "-project", project / "DARSReview.xcodeproj", "-scheme", "ReviewHost",
           "-destination", "id=" + device, "-derivedDataPath", stage / "build",
           "-parallel-testing-enabled", "NO", "CODE_SIGN_IDENTITY=-", "CODE_SIGNING_ALLOWED=YES"]
    if dev["state"] != "Booted":
        subprocess.run([*sim, "boot", device], check=True, timeout=120)
    subprocess.run([*sim, "bootstatus", device, "-b"], check=True, timeout=540)
    subprocess.run([*cmd, "build-for-testing", "-quiet"], check=True, timeout=840)
    handler = functools.partial(SimpleHTTPRequestHandler, directory=SITE / "candidate")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run([*sim, "openurl", device, f"http://127.0.0.1:{server.server_port}/"],
                           timeout=120, check=True)
            test = subprocess.run([*cmd, "test-without-building",
                                   "-only-testing:ReviewUITests/ShortScreenTests/testPage"],
                                  capture_output=True, timeout=900, encoding="utf8", errors="replace")
        finally:
            server.shutdown()
    lines = (test.stdout + "\n" + test.stderr).splitlines()
    for line in lines:
        if "error:" in line:
            print(line[:350])
    results = [json.loads(line.split("DARS_SAFARI_SE ", 1)[1]) for line in lines if "DARS_SAFARI_SE {" in line]
    if len(results) != 1:
        raise RuntimeError(f"Expected exactly one touch record, got {len(results)}")
    data = results[0]
    frame = Path(data.pop("screenshot")).resolve()
    device_home = (Path.home() / "Library/Developer/CoreSimulator/Devices" / device / "data").resolve()
    if not frame.is_relative_to(device_home):
        container = capture(*sim, "get_app_container", device, "io.github.daniloatila.dars.reviewtests.xctrunner", "data")
        frame = (Path(container) / "tmp" / frame.name).resolve(strict=True)
    if frame.name != "dars-safari-se.png" or not frame.is_relative_to(device_home):
        raise ValueError("Unexpected screenshot location")
    shutil.copyfile(frame, OUT / frame.name)
    data.update(device=dev["name"], os=runtime, arch=platform.machine(), pages=PAGES, source=SOURCE,
                harness=os.environ["GITHUB_SHA"], exit=test.returncode, files=114, runtime_sha256=EXPECTED,
                screenshot_sha256=sha256(frame.read_bytes()).hexdigest(), xcode=capture("xcodebuild","-version"))
    (OUT / "safari-se.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    if test.returncode != 0 or not data["success"] or data["readback"] != ["6", "6*", "6*7", "42"]:
        raise RuntimeError("The Safari touch sequence was incomplete")


if __name__ == "__main__":
    run()
