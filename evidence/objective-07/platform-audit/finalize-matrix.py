"""Reconcile independently measured distribution, class and runtime scopes with the matrix."""
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
source = runpy.run_path(str(ROOT.parents[1] / "scripts/distribution/platform-matrix.py"))
matrix = source["matrix"]()
rows = matrix["targets"]
read = source["read"]
row = source["row"]
for record in rows:
    if record["target"].startswith("macOS "):
        record["update_owner"] = "Manual replacement of the application bundle"
    for receipt_path in list(record["evidence"]):
        receipt = read(receipt_path)
        if not receipt.get("inspected_binary_headers"):
            continue
        record["source_commit"] = receipt["commit"]
        record["verified_binary_headers"] = receipt["inspected_binary_headers"]
        smokes = receipt["smoke"]
        if receipt_path.startswith("windows/"):
            run_id = receipt["run"].rsplit("/", 1)[-1]
            signing_path = f"windows/authenticode-{run_id}.json"
            inspected = read(signing_path)
            if inspected:
                packages = {p["name"]:p["sha256"] for p in receipt["files"]}
                signed = [p for p in inspected["products"] if p["target"] == receipt["target"]]
                assert len(signed) == 3 and all(p["source"] == receipt["commit"]
                    and p["archive_id"] == receipt["artifact_id"] and packages[p["package"]] == p["package_sha256"]
                    for p in signed)
                record["authenticode"] = {p["package"]:p["publisher"]["status"] for p in signed}
                record["evidence"].append(signing_path)
        if receipt["target"] == "ios-ipados" and "simulator" in record["environment"]:
            simulator = receipt["inspected_binary_headers"].get("simulator")
            if simulator:
                record["architecture"] = simulator["architecture"] + " simulator"
                host = smokes.get("smoke.json", {}).get("host_architecture")
                if host and {"arm64":"aarch64", "x86_64":"x86_64"}.get(host) != simulator["architecture"]:
                    raise ValueError("Simulator app architecture and observed Xcode host differ")
            family = {"iOS simulator": "iPhone", "iPadOS simulator": "iPad"}.get(record["target"])
            devices = [d for d in smokes.get("smoke.json", {}).get("devices", [])
                       if family and d["device"].startswith(family)]
            if devices:
                device, = devices
                record["native_lifecycle"] = device["checks"]
                record["simulated_device"] = device["device"]
                record["simulator_runtime"] = device["runtime"]
                record["visible_labels"] = device.get("rendered_labels", [])
        if "hosted-webview-availability.json" in smokes and record["target"] == "Windows x64":
            record["hosted_webview"] = smokes["hosted-webview-availability.json"]
        if "emulator-startup.json" in smokes and record["environment"] == "emulator":
            record["emulator_startup"] = smokes["emulator-startup.json"]["status"]
        if "android-webview.json" in smokes and record["environment"] == "emulator":
            record["rendered_calculation"] = smokes["android-webview.json"]
            assert record["rendered_calculation"]["result"] == "42"
            record.update(tested=True, installation_verified=True)
            record["emulated_lifecycle"] = smokes.get("smoke.json", {}).get("apk", ["install", "launch", "calculate-6-times-7"])
        if "android-insets.json" in smokes and record["environment"] == "emulator":
            record["native_system_bars_and_keyboard"] = smokes["android-insets.json"]
        if "fedora-rpm.json" in smokes:
            record["format_checks"] = {
                "DEB": smokes["smoke.json"]["deb"],
                "AppImage": smokes["smoke.json"]["appimage"],
                "RPM": smokes["fedora-rpm.json"]["rpm"],
            }
            record["observed_systems"] = [smokes["smoke.json"]["distribution"], smokes["fedora-rpm.json"]["userspace"]+" (container)"]
            record["limits"] = ["AppImage was launched from its extracted filesystem. Fedora had no graphical session."]
            if "rendered" in smokes["smoke.json"]:
                record["rendered_calculations"] = smokes["smoke.json"]["rendered"]
        if "safari-macOS.json" in smokes and record["target"] == "Safari macOS":
            record["limits"].append("Safari's own driver and the packaged native WKWebView are separate tests.")
            visual = read("macos/safari-visual.json")
            if visual and visual["source"] == receipt["commit"] and visual["job"] == receipt["job"]:
                capture, = [f for f in receipt["files"] if f["name"] == "safari-macOS.png"]
                assert visual["capture_sha256"] == capture["sha256"]
                record["limits"].append(visual["visual_inspection"])
                record["evidence"].append("macos/safari-visual.json")
        if record["target"].startswith("Safari ") and record["tested"]:
            record.update(compiled=True, packaged=True)
        group = receipt_path.split("/")[0]
        if group not in {"linux", "android"} or record["environment"] == "physical device":
            continue
        for sample in sorted((ROOT / group).glob("replay-*-" + receipt["target"] + ".json"), reverse=True):
            replay = read(sample.relative_to(ROOT))
            original = replay["verified_original_packages"]
            if (replay["conclusion"] != "success" or original["source"] != receipt["commit"]
                    or original["archive_id"] != receipt["artifact_id"]
                    or original["archive_digest"] != receipt["archive_digest_github"]):
                continue
            record["evidence"].append(sample.relative_to(ROOT).as_posix())
            checks = replay["results"]["smoke.json"]
            if group == "linux":
                record["format_checks"].update(DEB=checks["deb"], AppImage=checks["appimage"])
                record["rendered_calculations"] = checks["rendered"]
            else:
                record.update(tested=True, installation_verified=True, emulator_startup="ready")
                record["emulated_lifecycle"] = checks["apk"]
                record["rendered_calculation"] = replay["results"]["android-webview.json"]
                if "android-insets.json" in replay["results"]:
                    record["native_system_bars_and_keyboard"] = replay["results"]["android-insets.json"]
            break

apple = read("ios-ipados/ios-ipados.json")
if apple:
    apple_rows = {r["target"]: r for r in rows}
    source_files = {item["name"]: item for item in apple["files"]}
    for path in sorted((ROOT/"ios-ipados").glob("*/ios-ipados.json")):
        archived = read(path.relative_to(ROOT))
        if archived["artifact_id"] == apple["artifact_id"]:
            continue
        header = archived["inspected_binary_headers"].get("simulator", {})
        if header.get("platforms") != ["iPhoneSimulator"]:
            continue
        for device in archived["smoke"].get("smoke.json", {}).get("devices", []):
            family = device["device"].split()[0]
            target = {"iPhone": "iOS simulator", "iPad": "iPadOS simulator"}.get(family)
            if target and "launch" in device["checks"]:
                record = apple_rows[target]
                record.setdefault("other_simulator_packages", []).append({
                    "receipt": path.relative_to(ROOT).as_posix(), "package_source": archived["commit"],
                    "archive_id": archived["artifact_id"], "architecture": header["architecture"],
                    "device": device["device"], "runtime": device["runtime"],
                    "observed_checks": device["checks"], "visible_labels": device.get("rendered_labels", [])})
    for path in sorted((ROOT/"ios-ipados").glob("replay-*/replay.json")):
        replay = read(path.relative_to(ROOT))
        origin = replay["source"]
        arch = origin["binary_headers"]["architecture"] + " simulator"
        same_package = (apple["commit"] == origin["source"]
                        and apple["artifact_id"] == origin["artifacts"]["ios-ipados"]["id"]
                        and apple["archive_digest_github"] == origin["artifacts"]["ios-ipados"]["digest"]
                        and source_files.get("dars-simulator-app.zip") == origin["simulator_package"])
        for family, platform in (("iPhone", "iOS"), ("iPad", "iPadOS")):
            rows_for_device = [d for d in replay["smoke"].get("devices", []) if d["device"].startswith(family)]
            if rows_for_device:
                device, = rows_for_device
                record = apple_rows[platform+" simulator"]
                details = {"receipt":path.relative_to(ROOT).as_posix(),"package_source":origin["source"],
                           "package_archive_id":origin["artifacts"]["ios-ipados"]["id"],
                           "architecture":arch,"device":device["device"],"runtime":device["runtime"],
                           "observed_checks":device["checks"],"visible_labels":device.get("rendered_labels",[])}
                record.setdefault("simulator_replays",[]).append(details)
                if same_package and "read-calculator-labels-in-simulator-frame" in device["checks"]:
                    record.update(tested=True,installation_verified="install" in device["checks"],architecture=arch)
                    record.update(native_lifecycle=device["checks"], simulated_device=device["device"],
                                  simulator_runtime=device["runtime"], visible_labels=device["rendered_labels"])
                    record["evidence"].append(details["receipt"])
            browser = replay.get("safari", {}).get("safari-"+family+".json", {})
            if browser:
                record = apple_rows["Safari "+family]
                details = {"receipt":path.relative_to(ROOT).as_posix(),"frontend_source":origin["source"],
                           "frontend_archive_id":origin["artifacts"]["frontend"]["id"],
                           "architecture":arch,"readback":browser}
                record.setdefault("simulator_replays",[]).append(details)
                if same_package:
                    record["latest_replay_status"] = browser["status"]
                    record.update(architecture=arch,browser_version=browser.get("version"),source_commit=origin["source"])
                    record["evidence"].append(details["receipt"])
                    if browser["status"] == "passed":
                        record.update(tested=True,compiled=True,packaged=True)
                elif browser["status"] == "passed":
                    record["verified_on_other_build"] = {"source": origin["source"], "evidence": details["receipt"],
                         "architecture": arch, "input_method": browser.get("input_method"),
                         "browser_version": browser.get("version"), "rendered_result": browser.get("rendered_result")}
            touch = replay.get("xcui", {}).get("xcui-"+family+".json")
            if same_package and touch:
                for surface, target in (("native", platform+" simulator"), ("safari", "Safari "+family)):
                    if touch.get("scope") == "isolated native iPad" and surface != "native":
                        continue
                    record = apple_rows[target]
                    receipt_path = path.relative_to(ROOT).as_posix()
                    if receipt_path not in record["evidence"]:
                        record["evidence"].append(receipt_path)
                    evidence = touch["surfaces"].get(surface)
                    if evidence and evidence.get("status") == "passed":
                        assert evidence["keypad_readback"] == ["6", "6*", "6*7"] and evidence["accessibility_result"] == "42"
                        assert evidence["surface"] == surface and evidence["screenshot"] == f"xcui-{family}-{surface}.png"
                        assert evidence["screenshot"] in replay["screenshots"] and (path.parent / evidence["screenshot"]).is_file()
                        record["simulator_touch"] = {
                            "status": "passed", "method": touch["method"],
                            "receipt": receipt_path, **evidence}
                    elif record.get("simulator_touch", {}).get("status") != "passed":
                        record["simulator_touch"] = {
                            "status": "unconfirmed", "method": touch["method"],
                            "receipt": receipt_path, "family_xcodebuild_exit": touch.get("xcodebuild_exit")}

publication = read("web-pwa/public-publish.json")
probe = read("web-pwa/public-demo.json")
if publication and probe:
    assert publication["source"] == probe["source"]
    assert publication["archive_digest"] == probe["artifact_sha256"]
    assert publication["service_worker_sha256"] == probe["service_worker_sha256"]
    assert publication["pages"]["status"] == publication["build"]["status"] == "built"
    assert publication["published_commit"] == publication["build"]["commit"]
    assert probe["synthetic_workflow"] == "completed" and probe["result"] == "21*2 = 42"
    assert probe["url"].startswith(publication["pages"]["html_url"]+"candidate/")
    demo=row("Public web development demo", "static web / WASM", None,
             "browser with WebAssembly and Web Workers", ["static candidate website"],
             "GitHub Pages development deployment", "public HTTPS site observed with Chrome on Windows")
    demo.update(compiled=True,packaged=True,tested=True,distributed=True,source_commit=probe["source"],
                publication_commit=publication["published_commit"],url=probe["url"],browser_version=probe["browser"],
                channel="development",stable_release=False,blocked_by_external_dependency=False)
    demo["evidence"]=["web-pwa/public-publish.json","web-pwa/public-demo.json"]
    artifact_probe = read("web-pwa/published-artifact-chrome.json")
    if artifact_probe:
        assert artifact_probe["worker_sha256"] == publication["service_worker_sha256"]
        assert artifact_probe["results"] and all(result["passed"] for result in artifact_probe["results"])
        demo["evidence"].append("web-pwa/published-artifact-chrome.json")
        demo["verified_published_bytes_offline"] = {"environment": "loopback Chrome, exact published bytes",
                                                   "passed_checks": len(artifact_probe["results"])}
    demo["limits"]=["This deployment serves the development web demo. Native installation and production release have independent acceptance records."]
    rows.append(demo)
(ROOT/"platform-matrix.json").write_text(json.dumps(matrix,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
