"""Install and launch review packages on disposable Linux, macOS and mobile runners."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time

TITLE = "Universal Calculator (DARS)"
IDENTIFIER = "io.github.daniloatila.dars"


def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def text(*args):
    return run(*args, capture_output=True, text=True).stdout.strip()


def one(folder, pattern):
    paths = list(folder.glob(pattern))
    if len(paths) != 1:
        raise RuntimeError(f"Expected one {pattern}, found {len(paths)}")
    return paths[0]


def window(executable, screenshot):
    run(sys.executable, Path(__file__).with_name("linux-window.py"), executable, screenshot)
    return json.loads(screenshot.with_suffix(".json").read_bytes())


def linux(output):
    deb = one(output, "*.deb")
    rpm = one(output, "*.rpm")
    image = one(output, "*.AppImage")
    name = text("dpkg-deb", "-f", deb, "Package")
    version = text("dpkg-deb", "-f", deb, "Version")
    if version != "1.0.0" or not name or "/" in name:
        raise RuntimeError("Unexpected Debian package identity")
    run("rpm", "-qp", "--queryformat", "%{NAME} %{VERSION} %{ARCH}\n", rpm)
    run("sudo", "apt-get", "install", "-y", str(deb))
    try:
        binaries = [Path(s) for s in text("dpkg", "-L", name).splitlines()
                    if s.startswith("/usr/bin/") and Path(s).is_file()]
        if len(binaries) != 1:
            raise RuntimeError("Unexpected installed binaries")
        deb_ui = window(binaries[0], output / "installed-linux.png")
        desktop = [s for s in text("dpkg", "-L", name).splitlines() if s.endswith(".desktop")]
        if len(desktop) != 1:
            raise RuntimeError("No single desktop entry")
        run("desktop-file-validate", desktop[0])
    finally:
        run("sudo", "apt-get", "remove", "-y", name)
    if binaries[0].exists():
        raise RuntimeError("Uninstall left the executable in /usr/bin")
    # FUSE may be unavailable on a hosted runner. Document this separate execution mode.
    image.chmod(0o755)
    with tempfile.TemporaryDirectory() as tmp:
        run(image, "--appimage-extract", cwd=tmp, stdout=subprocess.DEVNULL)
        appimage_ui = window(Path(tmp) / "squashfs-root/AppRun", output / "appimage-linux.png")
    return {"deb": ["install", "native-window", "calculate-6-times-7", "desktop-entry", "uninstall"],
            "rpm": ["metadata"], "appimage": ["extract", "native-window", "calculate-6-times-7"],
            "rendered": {"deb": deb_ui, "appimage": appimage_ui},
            "distribution": Path("/etc/os-release").read_text().split("PRETTY_NAME=")[1].splitlines()[0].strip('"')}


def macos(output):
    dmg = one(output, "*.dmg")
    with tempfile.TemporaryDirectory() as tmp:
        mount = Path(tmp) / "mount"
        mount.mkdir()
        run("hdiutil", "attach", dmg, "-readonly", "-nobrowse", "-mountpoint", mount)
        app = Path(tmp) / "Review Applications" / "DARS.app"
        app.parent.mkdir()
        try:
            run("ditto", one(mount, "*.app"), app)
        finally:
            run("hdiutil", "detach", mount)
        with (app / "Contents/Info.plist").open("rb") as stream:
            info = plistlib.load(stream)
        if info["CFBundleIdentifier"] != IDENTIFIER or info["CFBundleShortVersionString"] != "1.0.0":
            raise RuntimeError("Unexpected bundle identity")
        binary = app / "Contents/MacOS" / info["CFBundleExecutable"]
        arch = text("lipo", "-archs", binary)
        child = subprocess.Popen([str(binary)])
        try:
            time.sleep(7)
            if child.poll() is not None:
                raise RuntimeError("Application did not remain resident")
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=15)
        run("ditto", "-c", "-k", "--keepParent", app, Path(tmp) / "copied.zip")
    return {"dmg": ["read-only-mount", "copy", "bundle-identity", "launch-process", "exit"],
            "architecture": arch, "host_architecture": text("uname", "-m"),
            "os": text("sw_vers", "-productVersion"), "xcode": text("xcodebuild", "-version"),
            "gatekeeper_notarization": "not verified"}


def android(output):
    apk = one(output, "*.apk")
    run("adb", "wait-for-device")
    run("adb", "install", "-r", apk)
    try:
        component = text("adb", "shell", "cmd", "package", "resolve-activity", "--brief",
                         "-a", "android.intent.action.MAIN", "-c",
                         "android.intent.category.LAUNCHER", IDENTIFIER).splitlines()[-1]
        run("adb", "shell", "am", "start", "-W", "-n", component)
        time.sleep(8)
        pid = text("adb", "shell", "pidof", IDENTIFIER)
        if not pid.isdigit():
            raise RuntimeError("No live Android process")
        run("node", Path(__file__).with_name("android-webview.mjs"), output / "android-webview.json", timeout=90)
        run("/usr/bin/python3", Path(__file__).with_name("android-insets.py"), output, timeout=130)
        with (output / "android-emulator.png").open("wb") as screenshot:
            run("adb", "exec-out", "screencap", "-p", stdout=screenshot)
        run("adb", "shell", "input", "keyevent", "KEYCODE_HOME")
        run("adb", "shell", "am", "start", "-W", "-n", component)
        if not text("adb", "shell", "pidof", IDENTIFIER):
            raise RuntimeError("Resume failed")
        abi = text("adb", "shell", "getprop", "ro.product.cpu.abi")
        api = text("adb", "shell", "getprop", "ro.build.version.sdk")
    finally:
        run("adb", "uninstall", IDENTIFIER)
    return {"apk": ["install", "launch", "calculate-6-times-7", "system-bar-clearance-and-contrast",
                    "show-keyboard-resize-dismiss-and-restore", "home", "resume", "uninstall"], "device": "emulator",
            "api": api, "abi": abi, "aab": ["packaged"]}


def ios(output, app):
    with (app / "Info.plist").open("rb") as stream:
        identifier = plistlib.load(stream)["CFBundleIdentifier"]
    if identifier != IDENTIFIER:
        raise RuntimeError("Unexpected simulator identifier")
    available = json.loads(text("xcrun", "simctl", "list", "devices", "available", "-j"))
    evidence = []
    result = {"devices": evidence, "host_architecture": text("uname", "-m"),
              "os": text("sw_vers", "-productVersion"), "xcode": text("xcodebuild", "-version")}
    failures = []
    ocr = Path(os.environ["RUNNER_TEMP"]) / "dars-ios-frame"
    run("xcrun", "--sdk", "macosx", "swiftc", Path(__file__).with_name("ios-frame.swift"), "-o", ocr)
    project = os.environ.get("DARS_IOS_XCUI")
    for family in (("iPad", "iPhone") if project else ("iPhone", "iPad")):
        found = [(runtime, dev) for runtime, devices in available["devices"].items()
                 if ".iOS-" in runtime for dev in devices if dev["name"].startswith(family)]
        if not found:
            failures.append(f"No {family} simulator runtimes")
            continue
        runtime, dev = found[-1]
        udid = dev["udid"]
        record = {"device": dev["name"], "runtime": runtime, "kind": "simulator", "checks": []}
        evidence.append(record)
        try:
            if dev["state"] != "Booted":
                run("xcrun", "simctl", "boot", udid)
            run("xcrun", "simctl", "bootstatus", udid, "-b")
            run("xcrun", "simctl", "install", udid, app)
            record["checks"].append("install")
            launch = text("xcrun", "simctl", "launch", udid, identifier)
            app_pid = int(launch.splitlines()[-1].rsplit(":", 1)[-1].strip())
            record["checks"].append("launch")
            # Keep the original early switch, then repeat twice from a warm view.
            # A live PID cannot establish whether WebKit actually drew any controls.
            record["resume_trials"] = []
            screenshot = output / f"{family}-simulator.png"
            time.sleep(3)
            for pause in (3, 1, 8):
                run("xcrun", "simctl", "launch", udid, "com.apple.Preferences")
                if pause == 3:
                    record["checks"].append("background-via-system-settings")
                time.sleep(pause)
                resumed = text("xcrun", "simctl", "launch", udid, identifier)
                resumed_pid = int(resumed.splitlines()[-1].rsplit(":", 1)[-1].strip())
                record["same_process_after_background"] = resumed_pid == app_pid
                if resumed_pid != app_pid:
                    raise ValueError("The simulator relaunched the app in a new process")
                if pause == 3:
                    record["checks"].append("return-to-foreground")
                started = time.monotonic()
                frames = []
                record["resume_trials"].append({"background_s": pause, "frames": frames})
                while True:
                    time.sleep(3)
                    run("xcrun", "simctl", "io", udid, "screenshot", screenshot)
                    frame = {"elapsed_s": round(time.monotonic()-started, 2),
                             "sha256": hashlib.sha256(screenshot.read_bytes()).hexdigest()}
                    labels = json.loads(text(ocr, screenshot))
                    frames.append({**frame, "labels": labels})
                    if len(labels) >= 2 or time.monotonic() - started >= 100:
                        break
                if len(labels) < 2:
                    break
            record["checks"].append("screenshot")
            record["rendered_labels"] = labels
            if len(labels) >= 2:
                record["checks"].append("read-calculator-labels-in-simulator-frame")
            else:
                failures.append(f"{family}: calculator controls unconfirmed in simulator screenshot")
            run("xcrun", "simctl", "terminate", udid, identifier)
            record["checks"].append("terminate")
            run("xcrun", "simctl", "uninstall", udid, identifier)
            record["checks"].append("uninstall")
        except (OSError, ValueError, subprocess.SubprocessError) as err:
            record["failure"] = type(err).__name__
            failures.append(f"{family}: native {record['failure']}")
        finally:
            # Keep the two families independent, including Safari assertion failures.
            probe = subprocess.run([sys.executable, str(Path(__file__).with_name("safari.py")),
                                    str(output), family, udid], check=False)
            if probe.returncode:
                failures.append(f"{family}: Safari probe exit {probe.returncode}")
            if project:
                subprocess.run([sys.executable, str(Path(__file__).with_name("ios-xcui.py")), str(output),
                                family, udid, app, project, os.environ["DARS_SAFARI_DIST"]], check=True)
            subprocess.run(["xcrun", "simctl", "shutdown", udid], check=False)
            result["failures"] = failures
            (output / "smoke.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    if failures:
        raise RuntimeError(" | ".join(failures))
    return result


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        sys.exit("Installation lifecycle checks run only inside a disposable hosted runner.")
    platform, destination = sys.argv[1:3]
    folder = Path(destination).resolve()
    handlers = {"linux": linux, "macos": macos, "android": android, "ios": ios}
    facts = handlers[platform](folder, *map(Path, sys.argv[3:]))
    (folder / "smoke.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf8")
