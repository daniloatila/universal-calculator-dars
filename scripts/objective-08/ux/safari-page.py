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
    return subprocess.check_output(cmd, text=True, timeout=300).strip()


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
    shutil.copytree(ROOT / "scripts/distribution/ios-xcui", project,
                    ignore=shutil.ignore_patterns("CalculatorTouchTests.swift"))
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
    frame_name = "dars-safari-se.png"
    fallback = OUT / frame_name
    handler = functools.partial(SimpleHTTPRequestHandler, directory=SITE / "candidate")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run([*sim, "openurl", device, f"http://127.0.0.1:{server.server_port}/"],
                           timeout=120, check=True)
            test = subprocess.run([*cmd, "test", "-resultBundlePath", stage / "Result.xcresult",
                                   "-test-timeouts-enabled", "YES", "-maximum-test-execution-time-allowance", "420"],
                                  stderr=subprocess.STDOUT, stdout=subprocess.PIPE,
                                  timeout=1680, encoding="utf8", errors="replace")
        finally:
            subprocess.run([*sim, "io", device, "screenshot", fallback], timeout=120, check=False)
            server.shutdown()
    lines = test.stdout.splitlines()
    for line in lines:
        if any(word in line.lower() for word in ("error:", "failed", "test case", "executed ", "timed out", "test suite")):
            print(line[:350])
    results = [json.loads(line.split("DARS_SAFARI_SE ", 1)[1]) for line in lines if "DARS_SAFARI_SE {" in line]
    device_home = (Path.home() / "Library/Developer/CoreSimulator/Devices" / device / "data").resolve()
    record = None
    try:
        container = Path(capture(*sim, "get_app_container", device, "io.github.daniloatila.dars.reviewtests.xctrunner", "data"))
        record = (container / "tmp/dars-safari-se.json").resolve()
        if record.is_relative_to(device_home) and record.is_file():
            results.append(json.loads(record.read_bytes()))
    except subprocess.CalledProcessError:
        pass
    if not results:
        raise RuntimeError(f"No XCTest checkpoint. Test exit code {test.returncode}.")
    data = results[-1]
    frame = Path(data.pop("screenshot")).resolve()
    if frame.name == frame_name and frame.is_relative_to(device_home) and frame.is_file():
        shutil.copyfile(frame, fallback)
    elif record and record.with_suffix(".png").resolve().is_relative_to(device_home) and record.with_suffix(".png").is_file():
        shutil.copyfile(record.with_suffix(".png"), fallback)
    for item in data.get("frames", []):
        if item["name"] not in ("readback", "first", "settled"):
            raise ValueError("Unknown screenshot stage")
        name = "dars-" + item["name"] + ".png"
        locations = [frame.with_name(name)]
        if record:
            locations.append(record.with_name(name))
        original = next(p for p in locations if p.resolve().is_relative_to(device_home) and p.is_file())
        shutil.copyfile(original, OUT / name)
        item["sha256"] = sha256((OUT / name).read_bytes()).hexdigest()
    data.update(device=dev["name"], os=runtime, arch=platform.machine(), pages=PAGES, source=SOURCE,
                harness=os.environ["GITHUB_SHA"], exit=test.returncode, files=114, runtime_sha256=EXPECTED,
                screenshot_sha256=sha256(fallback.read_bytes()).hexdigest(), xcode=capture("xcodebuild","-version"))
    (OUT / "safari-se.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    if test.returncode != 0 or not data["success"] or data["readback"] != ["6", "6*", "6*7", "42"]:
        raise RuntimeError("The Safari touch sequence was incomplete")
    if [item["name"] for item in data["frames"]] != ["readback", "first", "settled"]:
        raise RuntimeError("Incomplete frame sequence")


if __name__ == "__main__":
    run()
