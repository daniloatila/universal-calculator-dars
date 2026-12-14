"""Bind runtime observations to the exact app and, for browser tests, frontend bytes."""
import json
import runpy
import shutil

from archives import PUBLIC, ROOT, digest, require, run_metadata, save, unpack

LINUX = {"x86_64-unknown-linux-gnu": "Linux x64", "aarch64-unknown-linux-gnu": "Linux ARM64"}


def compare_inputs(target, source, records):
    package = records[target]
    require(source["source"] == package["source"], "Replay uses another source")
    if target == "ios-ipados":
        require(set(source["artifacts"]) == {"frontend", "ios-ipados"}, "Unexpected iOS inputs")
        for label, art in source["artifacts"].items():
            actual = records[label]
            require(int(source["run"]) == actual["run"] and art["id"] == actual["artifact_id"]
                    and art["digest"] == actual["archive_sha256"], "iOS or Safari archive mismatch")
        require(source["binary_headers"]["version"] == "0.9.1"
                and source["frontend_tar_sha256"] == records["frontend"]["packages"][0]["sha256"],
                "iOS version or Safari frontend mismatch")
        inputs = [source["simulator_package"]]
    else:
        require(source["target"] == target and source["run"] == package["run_url"]
                and source["archive_id"] == package["artifact_id"] and source["archive_digest"] == package["archive_sha256"],
                "Replay archive mismatch")
        inputs = source["packages"]
        require({i["name"] for i in inputs} == {p["name"] for p in package["packages"]}, "Replay uses a different package set")
    for item in inputs:
        require(any(all(item[k] == p[k] for k in ("name", "bytes", "sha256")) for p in package["packages"]),
                "Replayed package and selected package differ")


def verify_rendered_replay(target, observations, captures):
    smoke = observations.get("smoke.json", {})
    if target in LINUX:
        rendered = smoke.get("rendered", {})
        require(set(rendered) == {"deb", "appimage"} and all(r.get("expression") == "6*7"
                and r.get("result") == "42" for r in rendered.values())
                and {"installed-linux.png", "appimage-linux.png"} <= set(captures), "Missing rendered Linux calculation")
    elif target == "android":
        require(smoke.get("device") == "emulator" and observations["android-webview.json"].get("result") == "42"
                and {"install", "launch", "home", "resume", "uninstall", "system-bar-clearance-and-contrast",
                     "show-keyboard-resize-dismiss-and-restore"} <= set(smoke.get("apk", [])), "Incomplete Android lifecycle")
        bars = observations["android-insets.json"]
        baseline, narrowed = bars["webview"], bars["webview_with_keyboard"]
        require(baseline == bars["restored_webview"] and baseline[1] >= bars["system_bars"]["statusBars"][3]
                and baseline[3] <= bars["system_bars"]["navigationBars"][1]
                and narrowed[3] <= bars["keyboard"][1] < baseline[3]
                and min(v["contrast_ratio"] for v in bars["bar_pixels"].values()) >= 4.5
                and {"android-system-bars.png", "android-keyboard.png"} <= set(captures), "Android geometry or capture mismatch")


def collect_replays(ids, source_commit, records):
    collected = []
    for run_id in dict.fromkeys(ids):
        run, archives, jobs = run_metadata(run_id)
        found = False
        for target in [*LINUX, "android", "ios-ipados"]:
            archive = archives.get("rendered-" + target)
            if not archive:
                continue
            found = True
            matches = [j for j in jobs if (j["name"].startswith("linux-render (") and target in j["name"]
                        if target in LINUX else j["name"] == {"android": "android-runtime", "ios-ipados": "ios-runtime"}[target])]
            require(len(matches) == 1 and matches[0]["status"] == "completed", "Missing complete replay job")
            job = matches[0]
            folder = unpack(run, archive)
            source = json.loads((folder / "source.json").read_bytes())
            compare_inputs(target, source, records)
            dest = PUBLIC / "distribution/replays" / str(run_id) / target
            captures, observations = {}, {}
            for path in folder.iterdir():
                require(path.stat().st_size <= 20 * 1024**2, "Unexpected replay member size")
                if path.name == "source.json":
                    continue
                if path.suffix == ".json":
                    observations[path.name] = json.loads(path.read_bytes())
                elif path.suffix == ".png":
                    with path.open("rb") as stream:
                        require(stream.read(8) == b"\x89PNG\r\n\x1a\n", "Unexpected capture format")
                    dest.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, dest / path.name)
                    captures[path.name] = digest(path)
                else:
                    raise ValueError("Unexpected replay file: " + path.name)
            if job["conclusion"] == "success":
                verify_rendered_replay(target, observations, captures)
            relative = (dest / "observation.json").relative_to(PUBLIC).as_posix()
            receipt = {"target": target, "source": source, "harness_commit": run["head_sha"],
                       "job": job["html_url"], "conclusion": job["conclusion"], "archive_id": archive["id"],
                       "archive_sha256": archive["digest"], "captures": captures, "observations": observations}
            save(PUBLIC / relative, receipt)
            collected.append({"target": target, "source": source_commit, "harness_commit": run["head_sha"],
                              "run": run["id"], "job": job["html_url"], "conclusion": job["conclusion"],
                              "receipt": relative})
        require(found, f"No retained platform replay archives in run {run_id}")
    return collected


def apply_results(rows, target, result, reference, captures=None):
    if target.endswith("windows-msvc"):
        row = rows["Windows x64" if target.startswith("x86_64") else "Windows ARM64"]
        smoke = result.get("smoke.json", {})
        row["package_lifecycle"] = {"nsis": smoke.get("nsis", []), "msi": smoke.get("msi", []),
                                    "portable_zip": {"inspected": True, "launch_from_zip_verified": False}}
        row["limits"] = ["The portable ZIP was inspected. Runtime checks cover the installed application."]
        if "hosted-upgrade.json" in result:
            upgrade = result["hosted-upgrade.json"]
            require(upgrade.get("authenticated_installer") is True and upgrade.get("previous_pe_version") == "0.9.0"
                    and upgrade.get("updated_pe_version") == upgrade.get("target") == "0.9.1"
                    and upgrade.get("previous_binary_sha256") != upgrade.get("updated_binary_sha256"),
                    "Hosted updater evidence does not describe the observed 0.9.0 to 0.9.1 transition")
            row["hosted_upgrade"] = {"from": "0.9.0", "to": "0.9.1", "receipt": reference}
    elif target in LINUX:
        row = rows[LINUX[target]]
        smoke = result.get("smoke.json", {})
        lifecycle = row.setdefault("package_lifecycle", {})
        for name in ("deb", "appimage", "rpm"):
            if name in smoke:
                lifecycle[name] = list(dict.fromkeys(lifecycle.get(name, []) + smoke[name]))
        if "fedora-rpm.json" in result:
            lifecycle["rpm"] = list(dict.fromkeys(lifecycle.get("rpm", []) + result["fedora-rpm.json"].get("rpm", [])))
            if {"dnf install", "RPM verification", "dnf remove"} <= set(lifecycle["rpm"]):
                row["limits"] = ["The RPM lifecycle ran in a Fedora container. Rendered calculations cover DEB and AppImage."]
        rendered = {name: r for name, r in smoke.get("rendered", {}).items()
                    if r.get("expression") == "6*7" and r.get("result") == "42"}
        if rendered:
            row["rendered_packages"] = sorted(set(row.get("rendered_packages", [])) | set(rendered))
            row.update(tested=True)
        row["installation_verified"] |= "install" in smoke.get("deb", [])
        row["evidence"].append(reference)
    elif target == "android":
        row = rows["Android emulator"]
        smoke = result.get("smoke.json", {})
        if smoke.get("device") == "emulator":
            row["tested"] |= "launch" in smoke.get("apk", [])
            row["installation_verified"] |= "install" in smoke.get("apk", [])
            row["observed_lifecycle"] = smoke["apk"]
        if result.get("android-webview.json", {}).get("result") == "42":
            row["rendered_result"] = "42"
        row["package_lifecycle"] = {"apk": row.get("observed_lifecycle", []), "aab": {"store_install_verified": False}}
        row["evidence"].append(reference)
    elif target.endswith("apple-darwin"):
        row = rows["macOS Intel x64" if target.startswith("x86_64") else "macOS Apple Silicon ARM64"]
        row["package_lifecycle"] = {"dmg": result.get("smoke.json", {}).get("dmg", []),
                                    "app_zip": {"inspected": True, "launch_from_zip_verified": False}}
    elif target == "ios-ipados":
        for family, platform in [("iPhone", "iOS"), ("iPad", "iPadOS")]:
            native, safari = rows[platform + " simulator"], rows["Safari " + family]
            for device in result.get("smoke.json", {}).get("devices", []):
                if device.get("kind") == "simulator" and device["device"].startswith(family):
                    native["tested"] |= "launch" in device["checks"]
                    native["installation_verified"] |= "install" in device["checks"]
                    native["observed_lifecycle"] = device["checks"]
                    native["simulator_device"] = device["device"]
                    native["runtime_observed"] = device["runtime"]
                    native["evidence"].append(reference)
            browser = result.get("safari-" + family + ".json", {})
            if browser.get("status") == "passed" and browser.get("rendered_result") == browser.get("canonical_result") == "42":
                safari.update(tested=True, rendered_result="42")
                safari["evidence"].append(reference)
            touch = result.get("xcui-" + family + ".json", {})
            for label, row in (("native", native), ("safari", safari)):
                sample = touch.get("surfaces", {}).get(label, {})
                if sample.get("status") == "passed":
                    name = f"xcui-{family}-{label}.png"
                    require(touch["family"] == family and sample["surface"] == label
                            and sample["keys"] == ["6", "Multiply", "7", "Calculate"]
                            and sample["keypad_readback"] == ["6", "6*", "6*7"] and sample["accessibility_result"] == "42"
                            and sample["screenshot"] == name and captures and name in captures
                            and digest((PUBLIC / reference).with_name(name)) == captures[name], "Missing simulator touch evidence")
                    row.update(tested=True, simulator_touch={**sample, "method": touch["method"], "receipt": reference,
                                                              "screenshot_sha256": captures[name]})
                    row["evidence"].append(reference)


def revision_matrix(commit, records, replays):
    matrix = runpy.run_path(str(ROOT / "scripts/distribution/platform-matrix.py"))["matrix"]()
    matrix["source_commit"] = commit
    rows = {row["target"]: row for row in matrix["targets"]}
    for target, record in records.items():
        if record["receipt"]:
            native = json.loads((PUBLIC / record["receipt"]).read_bytes())
            require(native["commit"] == commit, "Matrix native receipt belongs to another source")
            apply_results(rows, target, native["smoke"], record["receipt"])
            if target == "ios-ipados":
                for label in ("iOS simulator", "iPadOS simulator", "Safari iPhone", "Safari iPad"):
                    rows[label]["architecture"] = native["inspected_binary_headers"]["simulator"]["architecture"]
                for label in ("iOS device", "iPadOS device"):
                    rows[label]["architecture"] = native["inspected_binary_headers"]["device"]["architecture"]
    for record in replays:
        replay = json.loads((PUBLIC / record["receipt"]).read_bytes())
        apply_results(rows, record["target"], replay["observations"], record["receipt"], replay["captures"])
    physical = PUBLIC / "windows/physical-provenance.json"
    physical_result = PUBLIC / "windows/physical-upgrade.json"
    if physical.is_file() and physical_result.is_file():
        proof, result = [json.loads(p.read_bytes()) for p in (physical, physical_result)]
        require(proof["source"] == commit and proof["identical_before_after"]
                and result["previous_pe_version"] == "0.9.0" and result["updated_pe_version"] == "0.9.1",
                "Physical Windows upgrade receipt source mismatch")
        row = rows["Windows x64"]
        row.update(update_verified=True, environment="Physical Windows and hosted native runner",
                   physical_execution=result["environment"], physical_update_from="0.9.0", physical_update_to="0.9.1")
        row["evidence"].extend(["windows/physical-provenance.json", "windows/physical-upgrade.json"])
    for target, row in rows.items():
        row["evidence"] = list(dict.fromkeys(row["evidence"]))
        if target in {"Android phone/tablet", "iOS device", "iPadOS device"}:
            require(not row["tested"] and not row["installation_verified"], "Physical execution requires its own receipt")
    previous = json.loads((PUBLIC.parent / "platform-matrix.json").read_bytes())
    missing = [r for r in previous["targets"] if r["target"] not in rows]
    for old in missing:
        row = {k: old[k] for k in ("target", "architecture", "runtime", "deployment_floor", "package_types", "update_owner")}
        row.update(planned=True, compiled=False, packaged=False, tested=False, installation_verified=False,
                   update_verified=False, distributed=False, officially_supported=False, evidence=[], limits=[],
                   environment="Development distribution", external_dependencies=[], blocked_by_external_dependency=False)
        matrix["targets"].append(row)
        rows[row["target"]] = row
    publication, probe = [PUBLIC / "web-pwa" / name for name in ("public-publish.json", "public-demo.json")]
    if publication.is_file() and probe.is_file():
        published, live = [json.loads(p.read_bytes()) for p in (publication, probe)]
        frontend = records["frontend"]
        require(published["source"] == live["source"] == commit and published["archive_digest"] == frontend["archive_sha256"]
                and live["service_worker_sha256"] == published["service_worker_sha256"] == frontend["service_worker_sha256"]
                and live["artifact_sha256"] == frontend["archive_sha256"]
                and published["runtime"]["live_runtime_files"] == frontend["runtime_files"]
                and published["runtime"]["live_runtime_digest"] == frontend["sorted_path_nul_raw_sha256_set_sha256"]
                and live["synthetic_workflow"] == "completed" and live["result"] == "21*2 = 42", "Public demo source or probe mismatch")
        rows["Public web development demo"].update(compiled=True, packaged=True, tested=True, distributed=True,
            url=live["url"], publication_commit=published["published_commit"], evidence=["web-pwa/public-publish.json","web-pwa/public-demo.json"])
    if "frontend" in records:
        hosted = records["frontend"]
        for family in ("macOS", "iPhone", "iPad"):
            row = rows["Safari " + family]
            native = records["aarch64-apple-darwin" if family == "macOS" else "ios-ipados"]
            if row["tested"] and native["run"] == hosted["run"] and hosted["job_conclusion"] == "success":
                # The Safari jobs restore this run's checked frontend.tar.gz through candidate-assets.
                row.update(compiled=True, packaged=True, candidate_artifact_id=hosted["artifact_id"])
        for label, browser in (("Chrome", "chrome"), ("Edge", "msedge"), ("Playwright Firefox", "firefox"),
                               ("Playwright WebKit", "webkit"), ("PWA", "chrome"), ("Mobile/tablet viewport", "chrome")):
            path = PUBLIC / "web-pwa" / (browser + ".json")
            if path.is_file():
                result = json.loads(path.read_bytes())
                rows[label]["local_browser_build"] = {"receipt": path.relative_to(PUBLIC).as_posix(),
                    "service_worker_sha256": result.get("worker_sha256"),
                    "worker_matches_hosted": result.get("worker_sha256") == hosted["service_worker_sha256"]}
        exact_path = PUBLIC / "web-pwa/published-artifact-chrome.json"
        preflight_path = PUBLIC / "web-pwa/pages-preflight.json"
        if exact_path.is_file() and preflight_path.is_file():
            exact, preflight = [json.loads(p.read_bytes()) for p in (exact_path, preflight_path)]
            require(preflight["source"] == commit and preflight["archive_digest"] == hosted["archive_sha256"]
                    and exact["worker_sha256"] == preflight["service_worker_sha256"] == hosted["service_worker_sha256"]
                    and exact["results"] and all(t["passed"] for t in exact["results"]),
                    "Hosted frontend archive differs from the exact-browser test")
            for label in ("Chrome", "PWA"):
                rows[label]["exact_hosted_frontend"] = {"archive_id": hosted["artifact_id"], "archive_sha256": hosted["archive_sha256"],
                    "service_worker_sha256": exact["worker_sha256"], "checks_passed": len(exact["results"]),
                    "environment": "Chrome on local loopback using the downloaded review archive"}
                rows[label]["evidence"].append("web-pwa/published-artifact-chrome.json")
    native_targets = {
        "Windows x64": "x86_64-pc-windows-msvc", "Windows ARM64": "aarch64-pc-windows-msvc",
        "Linux x64": "x86_64-unknown-linux-gnu", "Linux ARM64": "aarch64-unknown-linux-gnu",
        "macOS Intel x64": "x86_64-apple-darwin", "macOS Apple Silicon ARM64": "aarch64-apple-darwin",
        "Android emulator": "android", "Android phone/tablet": "android",
        "iOS simulator": "ios-ipados", "iOS device": "ios-ipados",
        "iPadOS simulator": "ios-ipados", "iPadOS device": "ios-ipados"}
    for label, row in rows.items():
        group = native_targets.get(label, "frontend")
        if group not in records:
            continue
        record = records[group]
        packages = record["packages"]
        row["package_producer"] = {"job": record["job"], "conclusion": record["job_conclusion"],
                                   "source": record["source"]}
        if label == "Android emulator":
            row["initial_emulator_job"] = record["packaging_smoke_job"]
            row["runtime_replays"] = record.get("runtime_replays", [])
        if group == "ios-ipados":
            extension = ".ipa" if label.endswith(" device") else ".zip"
            packages = [p for p in packages if p["name"].endswith(extension)]
        row["candidate_package_signing"] = [{"package": p["name"], "sha256": p["sha256"],
                "publisher_signature": p["publisher_signature"]} for p in packages]
    return matrix
