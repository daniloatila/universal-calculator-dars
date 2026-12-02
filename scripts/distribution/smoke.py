"""Install and launch review packages on disposable Linux, macOS and mobile runners."""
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
    child = subprocess.Popen([str(executable)])
    try:
        for _ in range(60):
            if child.poll() is not None:
                raise RuntimeError(f"App exited early: {child.returncode}")
            # A native top-level X11 window is stronger evidence than a live process alone.
            observed = subprocess.run(["xdotool", "search", "--onlyvisible", "--name",
                                       "^Universal Calculator \\(DARS\\)$"],
                                      capture_output=True, text=True)
            if observed.returncode == 0:
                time.sleep(2)
                run("import", "-window", observed.stdout.splitlines()[0], screenshot)
                return
            time.sleep(0.5)
        raise TimeoutError("No DARS window appeared")
    finally:
        child.terminate()
        child.wait(timeout=20)


def linux(output):
    deb = one(output, "*.deb")
    rpm = one(output, "*.rpm")
    image = one(output, "*.AppImage")
    name = text("dpkg-deb", "-f", deb, "Package")
    version = text("dpkg-deb", "-f", deb, "Version")
    if version != "0.9.0" or not name or "/" in name:
        raise RuntimeError("Unexpected Debian package identity")
    run("rpm", "-qp", "--queryformat", "%{NAME} %{VERSION} %{ARCH}\n", rpm)
    run("sudo", "apt-get", "install", "-y", str(deb))
    try:
        binaries = [Path(s) for s in text("dpkg", "-L", name).splitlines()
                    if s.startswith("/usr/bin/") and Path(s).is_file()]
        if len(binaries) != 1:
            raise RuntimeError("Unexpected installed binaries")
        window(binaries[0], output / "installed-linux.png")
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
        window(Path(tmp) / "squashfs-root/AppRun", output / "appimage-linux.png")
    return {"deb": ["install", "native-window", "desktop-entry", "uninstall"],
            "rpm": ["metadata"], "appimage": ["extract", "native-window"],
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
        if info["CFBundleIdentifier"] != IDENTIFIER or info["CFBundleShortVersionString"] != "0.9.0":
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
        port = text("adb", "forward", "tcp:0", "localabstract:webview_devtools_remote_" + pid)
        if not port.isdigit():
            raise RuntimeError("Android debug WebView forwarding unavailable")
        try:
            run("node", Path(__file__).with_name("android-webview.mjs"), port, output / "android-webview.json")
        finally:
            run("adb", "forward", "--remove", "tcp:" + port)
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
    return {"apk": ["install", "launch", "calculate-6-times-7", "home", "resume", "uninstall"], "device": "emulator",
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
    for family in ("iPhone", "iPad"):
        found = [(runtime, dev) for runtime, devices in available["devices"].items()
                 if ".iOS-" in runtime for dev in devices if dev["name"].startswith(family)]
        if not found:
            raise RuntimeError(f"No {family} simulator runtimes")
        runtime, dev = found[-1]
        udid = dev["udid"]
        if dev["state"] != "Booted":
            run("xcrun", "simctl", "boot", udid)
        try:
            run("xcrun", "simctl", "bootstatus", udid, "-b")
            run("xcrun", "simctl", "install", udid, app)
            run("xcrun", "simctl", "launch", udid, identifier)
            time.sleep(7)
            run("xcrun", "simctl", "io", udid, "screenshot", output / f"{family}-simulator.png")
            run("xcrun", "simctl", "terminate", udid, identifier)
            run("xcrun", "simctl", "uninstall", udid, identifier)
            evidence.append({"device": dev["name"], "runtime": runtime, "kind": "simulator",
                             "checks": ["install", "launch", "screenshot", "terminate", "uninstall"]})
            (output / "smoke.json").write_text(json.dumps(result, indent=2) + "\n",
                                                encoding="utf8")
            run(sys.executable, Path(__file__).with_name("safari.py"), output, family, udid)
        finally:
            run("xcrun", "simctl", "shutdown", udid)
    return result


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        sys.exit("Installation lifecycle checks run only inside a disposable hosted runner.")
    platform, destination = sys.argv[1:3]
    folder = Path(destination).resolve()
    handlers = {"linux": linux, "macos": macos, "android": android, "ios": ios}
    facts = handlers[platform](folder, *map(Path, sys.argv[3:]))
    (folder / "smoke.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf8")
