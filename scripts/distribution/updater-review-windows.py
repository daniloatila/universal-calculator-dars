"""Use the isolated review-only Windows installer pair and an in-memory ephemeral signing key."""
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import winreg

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts/objective-07"
PAIR = ARTIFACTS / "nsis-upgrade-pair"
HOME = ARTIFACTS / "updater-rehearsal"
REGISTRY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\DARS Upgrade Review"

def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()

def registered():
    for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY, 0, winreg.KEY_READ | view):
                return True
        except FileNotFoundError:
            continue
    return False

def power(script, **extra):
    return subprocess.check_output(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                   env={**os.environ, **extra}, text=True, encoding="utf-8").strip()

def product(path):
    return json.loads(power("(Get-Item -LiteralPath $env:DARS_REVIEW_BINARY).VersionInfo | Select-Object ProductName,ProductVersion | ConvertTo-Json",
                            DARS_REVIEW_BINARY=str(path)))

def wait_for(predicate, seconds=70):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.25)
    raise RuntimeError("Timed out waiting for review lifecycle state")

def nsis(program, flag, target):
    # NSIS requires an unquoted last /D or _? argument extending to the end of the command line.
    assert target.parent.parent.resolve() == HOME.resolve() and target.parent.name.startswith("run-")
    process = subprocess.run('"' + str(program) + '" /S ' + flag + str(target), executable=str(program),
                             creationflags=subprocess.CREATE_NO_WINDOW, check=False, timeout=120)
    if process.returncode:
        raise RuntimeError(f"Review installer exited with {process.returncode}")

def review(stage):
    install = stage / "DARS revisão 演算"
    docs = stage / "Documentos de revisão"
    docs.mkdir()
    document = docs / "cálculos 演算.darsnb"
    shutil.copyfile(ROOT / "evidence/objective-06/math-notebook/financial-plan.darsnb", document)
    document_hash = digest(document)
    profile = stage / "isolated-webview"
    profile.mkdir()
    previous = PAIR / "dars-upgrade-review-0.8.99-setup.exe"
    next_setup = PAIR / "dars-upgrade-review-0.9.0-setup.exe"
    manifest = json.loads((PAIR / "manifest.json").read_text())
    for setup, version in ((previous, "0.8.99"), (next_setup, "0.9.0")):
        row = next(item for item in manifest["files"] if item["name"] == setup.name)
        assert digest(setup) == row["sha256"] and setup.stat().st_size == row["bytes"]
        assert product(setup) == {"ProductName": "DARS Upgrade Review", "ProductVersion": version}
    assert not registered(), "An existing isolated review product is registered; preserve it"
    assert not install.exists()
    env = {**os.environ, "WEBVIEW2_USER_DATA_FOLDER": str(profile), "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": "--remote-debugging-port=0 --lang=en-US"}
    binary = install / "dars-desktop.exe"
    uninstall = install / "uninstall.exe"
    processes = []
    def launch(mode):
        app = subprocess.Popen([str(binary)], env=env)
        try:
            subprocess.run(["node", str(ROOT / "scripts/distribution/probe-review-webview.mjs"), str(stage), mode], check=True, timeout=65)
        finally:
            if app.poll() is None:
                power("$p=Get-Process -Id $env:DARS_REVIEW_PID -ErrorAction SilentlyContinue; if($p){$null=$p.CloseMainWindow()}", DARS_REVIEW_PID=str(app.pid))
                app.wait(timeout=20)
            assert app.poll() is not None
            processes.append({"phase":mode,"exited":True})
    try:
        nsis(previous, "/D=", install)
        assert product(binary) == {"ProductName":"DARS Upgrade Review", "ProductVersion":"0.8.99"}
        old_hash = digest(binary)
        launch("before")
        rust = {**os.environ, "DARS_NSIS_REVIEW_STAGE":str(stage)}
        cargo = shutil.which("cargo") or str(ROOT / ".tooling/cargo/bin/cargo.exe")
        if not shutil.which("cargo"):
            rust.update(CARGO_HOME=str(ROOT / ".tooling/cargo"), RUSTUP_HOME=str(ROOT / ".tooling/rustup"))
            rust["PATH"] = str(ROOT / ".tooling/cargo/bin") + os.pathsep + rust["PATH"]
        subprocess.run([cargo, "test","--locked","-p","dars-desktop","--lib","--features","nsis-review",
                        "updater::tests::physical_nsis_signed_upgrade","--","--exact","--nocapture"],check=True,cwd=ROOT,env=rust)
        def upgraded():
            return binary.is_file() and product(binary)["ProductVersion"] == "0.9.0"
        wait_for(upgraded)
        assert product(binary)["ProductName"] == "DARS Upgrade Review"
        next_hash = digest(binary)
        assert next_hash != old_hash
        launch("after")
        assert digest(document) == document_hash
        nsis(uninstall, "_?=", install)
        wait_for(lambda: not binary.exists())
        assert not registered()
        nsis(next_setup, "/D=", install)
        assert digest(binary) == next_hash
        launch("reinstalled")
        nsis(uninstall, "_?=", install)
        wait_for(lambda: not binary.exists())
        assert not registered() and digest(document) == document_hash
        audit = json.loads((stage / "verified-install.json").read_text())
        audit.update(schema=1, environment="physical Windows, current user, isolated test product",
                     previous_pe_version="0.8.99", updated_pe_version="0.9.0", previous_binary_sha256=old_hash,
                     updated_binary_sha256=next_hash, previous_setup_sha256=digest(previous),
                     updated_setup_sha256=digest(next_setup), preserved_math_notebook_sha256=document_hash,
                     unicode_install_path=True, uninstall=True,reinstallation=True, test_registry_absent=True,
                     launches=[json.loads((stage / ("webview-"+mode+".json")).read_text()) for mode in ("before","after","reinstalled")],
                     processes=processes)
        (stage / "physical-upgrade.json").write_text(json.dumps(audit,indent=2)+"\n")
        print("Verified signed update, offline status, preservation, uninstall and reinstall:", stage.name)
    finally:
        if uninstall.is_file() and binary.is_file():
            nsis(uninstall, "_?=", install)

if __name__ == "__main__":
    HOME.mkdir(parents=True, exist_ok=True)
    with (HOME / "fixture.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        stage = Path(tempfile.mkdtemp(prefix="run-",dir=HOME))
        print(stage.name, flush=True)
        review(stage)
