"""Derive the platform capabilities from retained receipts; never promote an absent check."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "evidence/objective-07/revision-01"


def read(path):
    file = ROOT / path
    return json.loads(file.read_bytes()) if file.is_file() else {}


def row(name, architecture, floor, dependencies, packages, updater, environment):
    return {"target":name,"architecture":architecture,"deployment_floor":floor,
            "runtime":dependencies,"package_types":packages,"update_owner":updater,
            "environment":environment,"planned":True,"compiled":False,"packaged":False,
            "tested":False,"installation_verified":False,"update_verified":False,
            "distributed":False,"officially_supported":False,"external_dependencies":[],
            "evidence":[],"limits":[]}


def native(group, triple, name, architecture, floor, runtime, packages, updater):
    receipt_path = f"{group}/{triple}.json"
    receipt = read(receipt_path)
    record = row(name, architecture, floor, runtime, packages, updater, "hosted native runner")
    if receipt:
        record.update(compiled=True, packaged=True, candidate_artifact_id=receipt["artifact_id"])
        record["evidence"].append(receipt_path)
        smokes = receipt["smoke"]
        smoke = smokes.get("smoke.json", {})
        if group == "windows":
            record["tested"] = "launch-process" in smoke.get("nsis", [])
            record["installation_verified"] = "current-user-install" in smoke.get("nsis", [])
            record["update_verified"] = bool(smokes.get("hosted-upgrade.json"))
            record["limits"].append("Portable ZIP runtime and MSI lifecycle have separate evidence.")
        elif group == "linux":
            record["tested"] = "native-window" in smoke.get("deb", [])
            record["installation_verified"] = "install" in smoke.get("deb", [])
            record["limits"].append("AppImage extraction and DEB native window were tested separately. RPM installation requires a Fedora receipt.")
        elif group == "macos":
            record["tested"] = "launch-process" in smoke.get("dmg", [])
            record["installation_verified"] = "copy" in smoke.get("dmg", [])
    return record


def mobile(target, platform, architecture, install_floor, environment, key):
    group = "android" if platform == "Android" else "ios-ipados"
    path = f"{group}/{group}.json"
    receipt = read(path)
    packages = ["debug APK", "debug AAB"] if group == "android" else (
        ["simulator .app"] if environment == "simulator" else ["unsigned device IPA"])
    record = row(target, architecture, install_floor,
                 "Android System WebView" if group=="android" else "system WKWebView",
                 packages, "store / managed installation", environment)
    if receipt:
        files = [f["name"] for f in receipt["files"]]
        has_package = (any(s.endswith(".apk") for s in files) if group=="android" else
                       any(s.endswith(".zip" if environment=="simulator" else ".ipa") for s in files))
        record.update(compiled=has_package, packaged=has_package, candidate_artifact_id=receipt["artifact_id"])
        record["evidence"].append(path)
        checks = receipt["smoke"].get("smoke.json", {})
        if group=="android" and environment=="emulator":
            record["tested"] = "launch" in checks.get("apk", [])
            record["installation_verified"] = "install" in checks.get("apk", [])
        if group=="ios-ipados" and environment=="simulator":
            seen = [dev for dev in checks.get("devices", []) if dev["device"].startswith(key)]
            record["tested"] = any("launch" in dev["checks"] for dev in seen)
            record["installation_verified"] = any("install" in dev["checks"] for dev in seen)
    if environment=="physical device":
        record["external_dependencies"] = ["authorized physical device", "production signing identity and distribution account"]
    return record


def browser(name, target, environment, receipt, *, source=None):
    record = row(name, target, None, "browser with modern JavaScript, WASM and workers",
                 ["static web assets"], "browser / site deployment", environment)
    if read(receipt):
        result = read(receipt)
        result = result["smoke"].get(source, {}) if source else result
        passed = (result.get("status")=="passed" if source else
                  bool(result.get("results")) and all(t["passed"] for t in result["results"]))
        record["tested"] = passed
        if result:
            record["evidence"].append(receipt)
            record["browser_version"] = result.get("version")
            if passed and not source:
                record["compiled"] = True
                record["packaged"] = True
                record["update_verified"] = any("new generation opens offline" in t["name"].lower() for t in result["results"])
            if result.get("reason"):
                record["limits"].append(result["reason"])
    return record


def matrix():
    rows=[]
    for triple,arch in (("x86_64-pc-windows-msvc","x64"),("aarch64-pc-windows-msvc","ARM64")):
        record=native("windows",triple,"Windows "+arch,arch,"Windows 10 (Rust target)", "Evergreen WebView2",
                      ["NSIS","MSI","portable ZIP"],"authenticated updater for current-user NSIS; deployment owner for MSI/portable")
        record["external_dependencies"]=["production Authenticode trust", "active Smart App Control test environment"]
        physical="updater/physical-upgrade.json"
        if arch=="x64" and read(physical):
            record.update(update_verified=True,environment="physical Windows and hosted native runner")
            record["evidence"].append(physical)
            record["limits"].append("Authenticated upgrade used an isolated test identity, two real DARS versions and a temporary review key.")
        rows.append(record)
    for triple,arch in (("x86_64-unknown-linux-gnu","x64"),("aarch64-unknown-linux-gnu","ARM64")):
        rows.append(native("linux",triple,"Linux "+arch,arch,"Ubuntu 24.04 build baseline", "GTK 3, WebKitGTK 4.1, compatible glibc",
                           ["DEB","RPM","AppImage"],"native package manager or manual AppImage replacement"))
    for triple,arch in (("x86_64-apple-darwin","Intel x64"),("aarch64-apple-darwin","Apple Silicon ARM64")):
        record=native("macos",triple,"macOS "+arch,arch,"macOS 13.0 (configured)", "system WKWebView",
                      ["DMG","application bundle"],"verified manual replacement; no native update channel active")
        record["external_dependencies"]=["production Developer ID and notarization", "physical device Gatekeeper verification"]
        rows.append(record)
    rows += [mobile("Android emulator","Android","x86_64","API 26 (configured)","emulator",""),
             mobile("Android phone/tablet","Android","ARM64","API 26 (configured)","physical device","")]
    for family,platform in (("iPhone","iOS"),("iPad","iPadOS")):
        rows.append(mobile(platform+" simulator",platform,"ARM64 simulator",platform+" 17.0 (configured)","simulator",family))
        rows.append(mobile(platform+" device",platform,"ARM64 device",platform+" 17.0 (configured)","physical device",family))
    for engine,label in (("chrome","Chrome"),("msedge","Edge"),("firefox","Playwright Firefox"),("webkit","Playwright WebKit")):
        rows.append(browser(label,"Windows x64", "desktop browser",f"web-pwa/{engine}.json"))
    rows.append(browser("Safari macOS","ARM64","hosted Apple Safari","macos/aarch64-apple-darwin.json", source="safari-macOS.json"))
    for family in ("iPhone","iPad"):
        rows.append(browser(f"Safari {family}","ARM64 simulator","Apple simulator browser","ios-ipados/ios-ipados.json",source=f"safari-{family}.json"))
    pwa = browser("PWA","web","desktop browser PWA lifecycle","web-pwa/chrome.json")
    chrome=read("web-pwa/chrome.json")
    installed=chrome.get("installability",{})
    pwa["installation_verified"]=all(installed.get(k) is True for k in
        ("installed","launched_installed_target","reported_standalone_media","uninstalled"))
    pwa["limits"].append("Physical Windows, isolated Chrome profile; other browsers have separate installation controls.")
    rows.append(pwa)
    touch=row("Mobile/tablet viewport","emulated on Windows",None,"desktop browser with touch emulation",
              ["web"],"browser / site deployment","viewport and touch emulation")
    touch["tested"]=any(t["passed"] and "simulated mobile/tablet viewport" in t["name"] for t in chrome.get("results",[]))
    if touch["tested"]:
        touch["evidence"].append("web-pwa/chrome.json")
    rows.append(touch)
    for target,environment in (("ChromeOS","physical Chromebook"),("Android mobile browser","physical mobile browser"),
                               ("Hybrid / tablet browser","physical hybrid or tablet")):
        record=row(target,"device-dependent",None,"compatible browser/WASM/service worker",
                   ["web","PWA where eligible"],"browser / site deployment",environment)
        record["external_dependencies"]=["matching authorized test device"]
        rows.append(record)
    for entry in rows:
        entry["blocked_by_external_dependency"]=bool(entry["external_dependencies"])
    return {"schema":1,"version":"0.9.1","meaning":{
        "false":"No verified claim at this scope from the cited receipts.",
        "deployment_floor":"Configured packaging/compiler floor, not an independently validated oldest supported version.",
        "distributed":"Public distribution to end users on this particular platform/channel. Temporary CI retention is listed separately.",
        "external_dependencies":"Individual activities requiring external prerequisites; other recorded capabilities remain independently measured.",
        "update_verified":"Observed version/cache transition in the identified source channel and environment.",
        "officially_supported":"Formal support declared for the target. All builds in this milestone are review candidates."},"targets":rows}


if __name__ == "__main__":
    (ROOT/"platform-matrix.json").write_text(json.dumps(matrix(),indent=2,ensure_ascii=False)+"\n",encoding="utf8")
