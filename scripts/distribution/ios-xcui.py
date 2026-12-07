"""Tap the installed app and Apple's Safari using XCTest in a disposable simulator."""
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading


def run(output, family, udid, app, project, dist, native_only=False):
    if (os.environ.get("GITHUB_ACTIONS") != "true" or sys.platform != "darwin"
            or family not in {"iPhone", "iPad"}):
        raise ValueError("Expected a disposable Apple simulator")
    result = {"family": family, "method": "Apple XCUITest accessibility and XCUIElement.tap",
              "surfaces": {}, "status": "failed"}
    if native_only:
        result["scope"] = "isolated native iPad"
    command = ["xcrun", "simctl"]
    stage = Path(os.environ["RUNNER_TEMP"]) / f"dars-xcui-{family}"
    stage.mkdir()
    # simctl openurl opens a separate Safari tab outside the WebDriver automation window.
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=dist)
    try:
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            options = ["-project", project, "-scheme", "ReviewHost", "-destination", "id=" + udid,
                       "-parallel-testing-enabled", "NO", "-derivedDataPath", stage / "build",
                       "CODE_SIGN_IDENTITY=-", "CODE_SIGNING_ALLOWED=YES"]
            if native_only:
                subprocess.run(["xcodebuild", "build-for-testing", *options], check=True, timeout=480)
            subprocess.run([*command, "install", udid, app], check=True, timeout=120)
            subprocess.run([*command, "launch", udid, "io.github.daniloatila.dars"], check=True, timeout=120)
            if native_only:
                options.append("-only-testing:ReviewUITests/CalculatorTouchTests/testNativeKeypad")
            else:
                subprocess.run([*command, "openurl", udid, f"http://127.0.0.1:{server.server_port}/"], check=True, timeout=90)
            log = stage / "xcui.log"
            with log.open("w") as stream:
                proc = subprocess.run([
                    "xcodebuild", "test-without-building" if native_only else "test", *options,
                    "-resultBundlePath", stage / "Result.xcresult",
                    "-test-timeouts-enabled", "YES", "-maximum-test-execution-time-allowance", "180",
                ], stdout=stream, stderr=subprocess.STDOUT, check=False, timeout=600)
            lines = log.read_text(errors="replace").splitlines()
            result["xcodebuild_exit"] = proc.returncode
            for line in lines:
                if "DARS_XCUI_RESULT {" not in line:
                    continue
                proof = json.loads(line.split("DARS_XCUI_RESULT ", 1)[1])
                surface = proof["surface"]
                if surface not in {"safari", "native"} or surface in result["surfaces"]:
                    raise ValueError("Unexpected XCTest surface")
                frame = Path(proof.pop("screenshot_path")).resolve()
                simulator = (Path.home() / "Library/Developer/CoreSimulator/Devices" / udid / "data").resolve()
                if not frame.is_relative_to(simulator):
                    container = subprocess.check_output([*command, "get_app_container", udid,
                        "io.github.daniloatila.dars.reviewtests.xctrunner", "data"], text=True).strip()
                    frame = (Path(container) / "tmp" / frame.name).resolve()
                if not frame.is_relative_to(simulator) or frame.name != f"dars-{surface}-touch.png":
                    raise ValueError("Unexpected simulator screenshot path")
                if (proof["accessibility_result"] != "42" or proof["keypad_readback"] != ["6", "6*", "6*7"]
                        or proof["keys"] != ["6", "Multiply", "7", "Calculate"]):
                    raise ValueError("Unexpected XCTest result")
                dest = output / f"xcui-{family}-{surface}.png"
                if not frame.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError("Invalid XCTest screenshot")
                shutil.copyfile(frame, dest)
                result["surfaces"][surface] = dict(proof, status="passed", screenshot=dest.name)
            for line in lines:
                if "error:" in line or "did not expose" in line or "is not tappable" in line:
                    # Keep diagnostics in the transient runner log; no private runner paths in the public receipt.
                    print(line)
            expected_surfaces = {"native"} if native_only else {"safari", "native"}
            if proc.returncode == 0 and set(result["surfaces"]) == expected_surfaces:
                result["status"] = "passed"
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        result["error"] = type(err).__name__
        print(f"{family} XCTest error: {err}")
    finally:
        subprocess.run([*command, "uninstall", udid, "io.github.daniloatila.dars"], check=False, timeout=60)
        (output / f"xcui-{family}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    return result


if __name__ == "__main__":
    if sys.argv[2] == "native-ipad":
        available = json.loads(subprocess.check_output(["xcrun", "simctl", "list", "devices", "available", "-j"]))
        tablet = [device for runtime, devices in available["devices"].items() if ".iOS-" in runtime
                  for device in devices if device["name"].startswith("iPad")][-1]
        udid = tablet["udid"]
        try:
            if tablet["state"] != "Booted":
                subprocess.run(["xcrun", "simctl", "boot", udid], check=True)
            subprocess.run(["xcrun", "simctl", "bootstatus", udid, "-b"], timeout=480, check=True)
            result = run(Path(sys.argv[1]), "iPad", udid, Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]), True)
        finally:
            subprocess.run(["xcrun", "simctl", "shutdown", udid], check=False)
        sys.exit(0 if result["status"] == "passed" else 1)
    else:
        run(Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]), Path(sys.argv[6]))
