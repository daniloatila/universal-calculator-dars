"""Cross-check Intel and ARM Apple archives, including replay surfaces and frames."""
import hashlib
import json

from archives import PUBLIC, digest, require, save
from replays import compare_inputs


def read(path):
    return json.loads(path.read_bytes())


def safari(results, frames):
    browsers = {}
    for family in ("iPhone", "iPad"):
        case = results.get(f"safari-{family}.json", {})
        touch = case.get("touch", {})
        if case:
            require(case["browser"] == "Safari" and case["kind"] == "simulator"
                    and case["environment"] == family, "Unexpected Safari environment")
        if case.get("status") == "passed":
            require(case["input_method"] == "visible-keypad-dom-activation"
                    and case["rendered_result"] == case["canonical_result"] == "42"
                    and case["keypad_readback"] == ["6", "6*", "6*7"]
                    and f"safari-{family}.png" in frames, "Unconfirmed Safari DOM result")
        if touch.get("status") == "passed":
            require(touch["method"] == "webdriver-single-finger-tap"
                    and touch["keypad_readback"] == ["6", "6*", "6*7"]
                    and touch["rendered_result"] == touch["canonical_result"] == "42",
                    "Unconfirmed Safari WebDriver taps")
        browsers[family] = {key: case.get(key) for key in ("status", "input_method", "rendered_result", "reason")}
        browsers[family].update(web_driver_touch=touch.get("status"), touch_stage=touch.get("stage"),
                                touch_reason=touch.get("reason"))
    return browsers


def architecture(base, expected):
    manifest = read(base / "artifact-manifest.json")
    source = manifest["source_commit"]
    records = {r["target"]: r for r in manifest["artifacts"]}
    apple = records["ios-ipados"]
    native = read(base / apple["receipt"])
    require(apple["source"] == native["commit"] == source, "Apple source mismatch")
    headers = native["inspected_binary_headers"]
    require(headers["simulator"]["architecture"] == expected and headers["device"]["architecture"] == "aarch64",
            "Wrong Apple architectures")
    require(headers["simulator"]["version"] == headers["device"]["version"] == "1.0.0", "Wrong bundle version")
    for frame in native["captures"]:
        require(digest(base / frame["path"]) == frame["sha256"], "Changed initial simulator frame")
    names = {frame["path"].split("/")[-1] for frame in native["captures"]}
    observed = {"architecture": expected, "source": source, "initial_job": native["job"],
                "initial_conclusion": native["conclusion"], "initial_frames": len(native["captures"]),
                "initial_safari": safari(native["smoke"], names),
                "physical_device_verified": False, "replays": []}
    for replay in apple.get("runtime_replays", []):
        receipt = read(base / replay["receipt"])
        compare_inputs("ios-ipados", receipt["source"], records)
        require(receipt["harness_commit"] == receipt["source"]["source"] == source,
                "Unexpected rehearsal commit")
        require(receipt["job"] == replay["job"] and receipt["conclusion"] == replay["conclusion"],
                "Replay summary disagrees with its job receipt")
        require(all(item["job"] != replay["job"] and item["archive_id"] != receipt["archive_id"]
                    for item in observed["replays"]), "Repeated Apple replay job or ZIP")
        folder = (base / replay["receipt"]).parent
        frames = receipt["captures"]
        require(set(frames) == {p.name for p in folder.glob("*.png")}, "Unexpected frame inventory")
        for name, checksum in frames.items():
            require(digest(folder / name) == checksum, name)
        results = receipt["observations"]
        devices = results.get("smoke.json", {}).get("devices", [])
        surfaces, lifecycle, suites = [], [], {}
        for family in ("iPhone", "iPad"):
            for dev in devices:
                if dev["device"].startswith(family) and dev["kind"] == "simulator":
                    if (dev.get("same_process_after_background") and len(dev.get("rendered_labels", [])) >= 2
                            and {"install", "launch", "terminate", "uninstall"} <= set(dev["checks"])):
                        lifecycle.append(family)
            suite = results.get("xcui-" + family + ".json", {})
            suites[family] = {"status": suite.get("status"), "xcodebuild_exit": suite.get("xcodebuild_exit")}
            for surface, touch in suite.get("surfaces", {}).items():
                if touch.get("status") == "passed":
                    require(surface in {"safari", "native"} and touch["surface"] == surface
                            and touch["keys"] == ["6", "Multiply", "7", "Calculate"]
                            and touch["keypad_readback"] == ["6", "6*", "6*7"]
                            and touch["accessibility_result"] == "42"
                            and touch["screenshot"] == f"xcui-{family}-{surface}.png"
                            and touch["screenshot"] in frames, "Inconsistent XCUITest result")
                    surfaces.append(family + "/" + surface)
        missing = sorted({family + "/" + view for family in ("iPhone", "iPad")
                          for view in ("safari", "native")} - set(surfaces))
        item = {"receipt": (base / replay["receipt"]).relative_to(PUBLIC).as_posix(),
                "job": replay["job"], "conclusion": replay["conclusion"],
                "archive_id": receipt["archive_id"], "xcui_suites": suites, "safari": safari(results, frames),
                "verified_frames": len(frames), "verified_lifecycle": lifecycle,
                "touch_confirmed": sorted(surfaces), "touch_unconfirmed": missing}
        replay_dir = base / "distribution/replays" / str(replay["run"])
        attempt = folder.parent.name if folder.parent.name.startswith("attempt-") else "attempt-2"
        prior = replay_dir / (attempt + ".json")
        if prior.is_file():
            event = read(prior)
            raw = (base / replay["receipt"]).read_bytes().replace(b"\r\n", b"\n")
            require(event["source"] == source and event["run"] == replay["run"] and event["reference"] == replay
                    and event["attempt"] == int(attempt.split("-")[1])
                    and event["artifact"]["id"] == receipt["archive_id"]
                    and event["artifact"]["digest"] == receipt["archive_sha256"]
                    and event["receipt_sha256_lf"] == hashlib.sha256(raw).hexdigest(),
                    "Incident reference does not match its retained receipt")
            incident = event["xcui_incident"]
            require(incident["job"] == replay["job"] and incident["surface"] in missing
                    and suites["iPhone"]["xcodebuild_exit"] == incident["xcodebuild_exit"] == 65,
                    "Intel failure record disagrees with the XCUITest results")
            item["incident"] = incident
            item["attempt"] = event["attempt"]
            item["incident_record"] = prior.relative_to(PUBLIC).as_posix()
        observed["replays"].append(item)
    observed["touch_confirmed"] = sorted({item for r in observed["replays"] for item in r["touch_confirmed"]})
    observed["touch_unconfirmed_in_any_replay"] = sorted(
        {item for r in observed["replays"] for item in r["touch_unconfirmed"]})
    observed["xcui_observations"] = {
        "confirmed": sum(len(r["touch_confirmed"]) for r in observed["replays"]),
        "unconfirmed": sum(len(r["touch_unconfirmed"]) for r in observed["replays"])}
    return observed, records["frontend"]


if __name__ == "__main__":
    arm, first = architecture(PUBLIC, "aarch64")
    intel, second = architecture(PUBLIC / "intel", "x86_64")
    require(arm["source"] == intel["source"], "Apple source disagreement")
    same_files = all(first[key] == second[key] for key in
                     ("runtime_files", "wasm_modules", "service_worker_sha256", "sorted_path_nul_raw_sha256_set_sha256"))
    save(PUBLIC / "apple-simulators.json", {
        "source": arm["source"], "runs": [arm, intel],
        "matching_frontend_archives": first["archive_sha256"] == second["archive_sha256"],
        "matching_frontend_runtime_files": same_files,
        "runtime_digests": [record["sorted_path_nul_raw_sha256_set_sha256"] for record in (first, second)],
        "scope": "Simulator launches and automated touch readback do not establish physical-device or App Store acceptance."})
    print("Verified simulator touch surfaces", arm["touch_confirmed"], intel["touch_confirmed"])
