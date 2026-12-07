"""Evaluate CI evidence across runs on the review branch. Exit 2 means evidence is pending."""

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from functools import cache, partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "evidence/objective-07"
REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-07-distribution-updates"
RUN_URL = f"https://github.com/{REPO}/actions/runs/"
SHA = r"[0-9a-f]{64}"
TARGETS = {
    "x86_64-pc-windows-msvc": ("windows", [".exe", ".msi", ".zip"]),
    "aarch64-pc-windows-msvc": ("windows", [".exe", ".msi", ".zip"]),
    "x86_64-unknown-linux-gnu": ("linux", [".appimage", ".deb", ".rpm"]),
    "aarch64-unknown-linux-gnu": ("linux", [".appimage", ".deb", ".rpm"]),
    "x86_64-apple-darwin": ("macos", [".zip", ".dmg"]),
    "aarch64-apple-darwin": ("macos", [".zip", ".dmg"]),
    "android": ("android", [".apk", ".aab"]),
    "ios-ipados": ("ios-ipados", [".zip", ".ipa"]),
}
EVIDENCE_INPUTS = {}


def read(path):
    path = (EVIDENCE / path).resolve()
    rel = path.relative_to(EVIDENCE).as_posix()
    data = path.read_bytes()
    EVIDENCE_INPUTS[rel] = hashlib.sha256(data).hexdigest()
    return json.loads(data)


@cache
def api(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{endpoint}"], cwd=ROOT))


@cache
def workflow(run):
    row = api(f"runs/{run}")
    if (row["head_repository"]["full_name"], row["head_branch"], row["path"].split("@")[0]) != (
        REPO,
        BRANCH,
        ".github/workflows/ci.yml",
    ):
        raise ValueError(f"Unexpected repository, branch or workflow for {run}")
    jobs = api(f"runs/{run}/jobs?filter=latest&per_page=100")
    if jobs["total_count"] != len(jobs["jobs"]):
        raise ValueError(f"Incomplete job list for {run}")
    return row, jobs["jobs"]


def run_number(url):
    match = re.fullmatch(re.escape(RUN_URL) + r"(\d+)(?:/job/\d+)?", url)
    if not match:
        raise ValueError(f"Unexpected Actions URL: {url}")
    return int(match[1])


@cache
def equivalent(source, other, isolated_ipad_replay=False):
    if not all(re.fullmatch("[a-f0-9]{40}", rev) for rev in (source, other)):
        raise ValueError("Expected full Git object IDs")
    delta = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", source, other, "--"], cwd=ROOT, text=True
    ).splitlines()
    allowed_files = {
        "README.md",
        "README.pt-BR.md",
        "PROJECT_STATE.md",
        "ROADMAP.md",
        "CHANGELOG.md",
        "scripts/distribution/android-insets.py",
        "scripts/distribution/safari.py",
        "scripts/distribution/ios-xcui.py",
        "scripts/distribution/smoke.py",
        "scripts/distribution/replay-ios.sh",
        "scripts/distribution/prepare-ios-replay.py",
    }
    # Product inputs, lockfiles and packaging workflows must agree. Only these documented
    # test harnesses and descriptive files may differ across candidate source revisions.
    workflow_file = ".github/workflows/ci.yml"
    if workflow_file in delta:

        def configuration(rev):
            data = subprocess.check_output(["git", "show", f"{rev}:{workflow_file}"], cwd=ROOT)
            if isolated_ipad_replay:
                # This input selects the foreground-only check inside the existing replay
                # job. The package build, permissions and remaining job definitions must match.
                data = data.replace(
                    b"      ios_native_ipad_only:\n"
                    b"        description: Test the existing iPad simulator application in the foreground with XCTest\n"
                    b"        type: boolean\n        default: false\n      package_review_run:",
                    b"      package_review_run:",
                ).replace(
                    b"          DARS_IOS_REVIEW_RUN: ${{ inputs.ios_review_run }}\n"
                    b"          DARS_IOS_NATIVE_IPAD_ONLY: ${{ inputs.ios_native_ipad_only }}\n"
                    b"        run: bash scripts/distribution/replay-ios.sh",
                    b"          DARS_IOS_REVIEW_RUN: ${{ inputs.ios_review_run }}\n"
                    b"        run: bash scripts/distribution/replay-ios.sh",
                )
            return re.sub(rb"(?m)^( +timeout-minutes:) [0-9]+$", rb"\1 <duration>", data)

        if configuration(source) == configuration(other):
            allowed_files.add(workflow_file)
    return not any(
        p not in allowed_files and not p.startswith(("evidence/", "docs/", "scripts/distribution/ios-xcui/"))
        for p in delta
    )


def job(url, expected, source, green=True):
    run = run_number(url)
    info, jobs = workflow(run)
    return (
        any(
            j["html_url"] == url
            and re.fullmatch(expected, j["name"])
            and (not green or j["status"] == "completed" and j["conclusion"] == "success")
            for j in jobs
        )
        and info["head_sha"] == source
    )


def archive(run, aid, digest, name):
    rows = api(f"runs/{run}/artifacts?per_page=100")
    if rows["total_count"] != len(rows["artifacts"]):
        raise ValueError(f"Incomplete archive list for {run}")
    return any(
        r["name"] == name and r["digest"] == digest and (aid is None or r["id"] == aid)
        for r in rows["artifacts"]
    )


def files(records):
    return {(r["name"], r["bytes"], r["sha256"]) for r in records}


def selected(entry, source):
    target = entry["platform"]
    origin = read(entry["receipt"])
    expected = TARGETS[target][1]
    items = files(entry["packages"])
    listed = [f for f in origin["files"] if Path(f["name"]).suffix.lower() in expected]
    good = (
        origin["target"] == target
        and origin["commit"] == entry["source"]
        and origin["job"] == entry["job"]
        and run_number(origin["run"]) == run_number(entry["job"])
        and workflow(run_number(origin["run"]))[0]["head_sha"] == entry["source"]
        and origin["artifact_id"] == entry["archive_id"]
        and origin["archive_digest_github"] == entry["archive_digest"]
        and Counter(Path(name).suffix.lower() for name, _, _ in items) == Counter(expected)
        and len(items) == len(entry["packages"]) == len(listed)
        and items == files(listed)
        and all(size > 0 and re.fullmatch(SHA, sha) for _, size, sha in items)
        and equivalent(source, entry["source"])
        and archive(
            run_number(origin["run"]), entry["archive_id"], entry["archive_digest"], "candidate-" + target
        )
    )
    return origin, bool(good)


def desktop(target, family, data):
    smoke = data.get("smoke.json", {})
    if family == "windows":
        return (
            smoke.get("architecture") == ("AMD64" if target.startswith("x86_64") else "ARM64")
            and {"current-user-install", "launch-process", "uninstall"} <= set(smoke.get("nsis", []))
            and {"install", "repair", "uninstall"} <= set(smoke.get("msi", []))
        )
    if family == "macos":
        arch = "x86_64" if target.startswith("x86_64") else "arm64"
        return smoke.get("host_architecture") == smoke.get("architecture") == arch and {
            "read-only-mount",
            "copy",
            "bundle-identity",
            "launch-process",
            "exit",
        } <= set(smoke.get("dmg", []))
    rendered = smoke.get("rendered", {})
    return (
        {"install", "native-window", "uninstall"} <= set(smoke.get("deb", []))
        and {"extract", "native-window"} <= set(smoke.get("appimage", []))
        and all(
            rendered.get(fmt, {}).get("result") == "42" and rendered[fmt].get("expression") == "6*7"
            for fmt in ("deb", "appimage")
        )
    )


def android(data):
    g = data.get("android-insets.json", {})
    app = data.get("android-webview.json", {})
    required = {
        "system_bars",
        "webview",
        "keyboard",
        "webview_with_keyboard",
        "restored_webview",
        "bar_pixels",
    }
    if not required <= g.keys():
        return False
    base = g["webview"]
    bars = g["system_bars"]
    keyboard = g["keyboard"]
    narrow = g["webview_with_keyboard"]
    return (
        app.get("result") == "42"
        and app.get("expression") == "6*7"
        and app.get("execution") == "installed APK in Android emulator"
        and {"install", "launch", "home", "resume", "uninstall"}
        <= set(data.get("smoke.json", {}).get("apk", []))
        and g.get("geometry_source") == "Android activity native view hierarchy in physical pixels"
        and bars["statusBars"][3] <= base[1] < base[3] <= bars["navigationBars"][1]
        and bars["statusBars"][3] <= narrow[1] < narrow[3] <= keyboard[1] < base[3]
        and base == g["restored_webview"]
        and all(g["bar_pixels"][b]["contrast_ratio"] >= 4.5 for b in ("statusBars", "navigationBars"))
    )


def replay_android_linux(record, entry, source):
    orig = record.get("verified_original_packages", {})
    target = entry["platform"]
    name = "android-runtime" if target == "android" else r"linux-render \([^,]+, " + re.escape(target) + r"\)"
    return (
        orig.get("target") == target
        and orig.get("source") == entry["source"]
        and run_number(orig["run"]) == run_number(entry["job"])
        and orig.get("archive_id") == entry["archive_id"]
        and orig.get("archive_digest") == entry["archive_digest"]
        and files(orig.get("packages", [])) == files(entry["packages"])
        and record["conclusion"] == "success"
        and run_number(record["review_run"]) == run_number(record["job"])
        and equivalent(source, record["harness_commit"])
        and job(record["job"], name, record["harness_commit"])
        and archive(
            run_number(record["job"]),
            record["archive_id"],
            record["archive_sha256"],
            "rendered-android" if target == "android" else "rendered-" + target,
        )
    )


def safari_result(r):
    return (
        r.get("status") == "passed"
        and r.get("browser") == "Safari"
        and r.get("kind") == "simulator"
        and r.get("rendered_result") == r.get("canonical_result") == "42"
        and r.get("keypad_readback") == ["6", "6*", "6*7"]
        and "observe-result-42" in r.get("checks", [])
    )


def apple_observations(smoke, details, family, verified_frames=frozenset()):
    device = next((d for d in smoke.get("devices", []) if d.get("device", "").startswith(family)), {})
    life = {
        "install",
        "launch",
        "background-via-system-settings",
        "return-to-foreground",
        "terminate",
        "uninstall",
    }
    safari = details.get(f"safari-{family}.json", {})
    xcui = details.get(f"xcui-{family}.json", {})

    def tapped(surface):
        p = xcui.get("surfaces", {}).get(surface, {})
        frame = f"xcui-{family}-{surface}.png"
        complete = xcui.get("status") == "passed" and xcui.get("xcodebuild_exit") == 0
        if xcui.get("scope") == "isolated native iPad":
            complete = (
                complete
                and family == "iPad"
                and surface == "native"
                and frame in verified_frames
                and set(xcui.get("surfaces", {})) == {"native"}
                and xcui.get("method") == "Apple XCUITest accessibility and XCUIElement.tap"
            )
        # XCTest stops the individual case on its first failed assertion. A test-failure
        # exit for the pair can therefore coexist with one fully checked sibling case.
        partial = (
            xcui.get("method") == "Apple XCUITest accessibility and XCUIElement.tap"
            and not xcui.get("scope")
            and xcui.get("status") == "failed"
            and xcui.get("xcodebuild_exit") == 65
            and "error" not in xcui
            and set(xcui.get("surfaces", {})) == {surface}
            and frame in verified_frames
        )
        return (
            xcui.get("family") == family
            and (complete or partial)
            and p.get("surface") == surface
            and p.get("status") == "passed"
            and p.get("accessibility_result") == "42"
            and p.get("keys") == ["6", "Multiply", "7", "Calculate"]
            and p.get("keypad_readback") == ["6", "6*", "6*7"]
            and p.get("screenshot") == frame
        )

    observed = safari.get("environment") == family and safari_result(safari)
    native_tap, safari_tap = tapped("native"), tapped("safari")
    return {
        "lifecycle": device.get("kind") == "simulator"
        and device.get("same_process_after_background") is True
        and life <= set(device.get("checks", [])),
        "native_control": native_tap,
        "safari_result": bool(observed or safari_tap),
        "safari_method": "XCUITest tap" if safari_tap else safari.get("input_method") if observed else None,
        "webdriver_dom_result": bool(
            observed and safari.get("input_method") == "visible-keypad-dom-activation"
        ),
        "webdriver_touch_status": safari.get("touch", {}).get("status"),
        "xcuitest": {
            "aggregate_status": xcui.get("status"),
            "xcodebuild_exit": xcui.get("xcodebuild_exit"),
            "native_tap_confirmed": native_tap,
            "safari_tap_confirmed": safari_tap,
        },
        "safari_touch": bool(
            safari_tap
            or observed
            and safari.get("touch", {}).get("status") == "passed"
            and safari["touch"].get("method") == "webdriver-single-finger-tap"
            and safari["touch"].get("keypad_readback") == ["6", "6*", "6*7"]
            and safari["touch"].get("rendered_result") == safari["touch"].get("canonical_result") == "42"
        ),
    }


def apple(entry, source, origin, selected_ok):
    observations = []
    families = ("iPhone", "iPad")
    archive_run = run_number(origin["run"])
    sim = next((r for r in entry["packages"] if r["name"] == "dars-simulator-app.zip"), {})
    headers = origin.get("inspected_binary_headers", {})
    selected_ok = (
        selected_ok
        and "iPhoneSimulator" in headers.get("simulator", {}).get("platforms", [])
        and "iPhoneOS" in headers.get("device", {}).get("platforms", [])
        and job(entry["job"], "distribution / ios", entry["source"], green=False)
    )

    def add(ref, requirements, job_url, conclusion, package_source, smoke, details, frames=frozenset()):
        observations.append(
            {
                "receipt": ref,
                "job": job_url,
                "reported_job_conclusion": conclusion,
                "package_source": package_source,
                "eligible": all(requirements.values()),
                "insufficient": [key for key, passed in requirements.items() if not passed],
                "devices": {f: apple_observations(smoke, details, f, frames) for f in families},
            }
        )

    add(
        entry["receipt"],
        {
            "selected package identities, source and headers": selected_ok,
            "successful originating iOS job": job(entry["job"], "distribution / ios", entry["source"]),
        },
        entry["job"],
        origin["conclusion"],
        entry["source"],
        origin["smoke"].get("smoke.json", {}),
        origin["smoke"],
    )
    for p in sorted((EVIDENCE / "ios-ipados").glob("replay-*/replay.json")):
        item = read(p)
        bind = item["source"]
        details = {**item.get("safari", {}), **item.get("xcui", {})}
        isolated_ipad = details.get("xcui-iPad.json", {}).get("scope") == "isolated native iPad"
        # Keep the aggregate tied to the individual, sanitized runtime receipts and frames.
        same = read(p.parent / "source.json") == bind
        if isolated_ipad:
            same = (
                same
                and set(details) == {"xcui-iPad.json"}
                and item["smoke"] == {}
                and item["safari"] == {}
                and not (p.parent / "smoke.json").exists()
            )
        else:
            same = same and read(p.parent / "smoke.json") == item["smoke"]
        for name, proof in details.items():
            if not re.fullmatch(r"(?:safari|xcui)-(?:iPhone|iPad)\.json", name):
                raise ValueError(f"Unexpected simulator receipt {name}")
            same = same and (p.parent / name).is_file() and read(p.parent / name) == proof
        verified_frames = set()
        for family in families:
            xcui = details.get(f"xcui-{family}.json", {})
            for surface, proof in xcui.get("surfaces", {}).items():
                name = f"xcui-{family}-{surface}.png"
                frame = p.parent / name
                frame_verified = (
                    surface in {"native", "safari"}
                    and proof.get("screenshot") == name
                    and frame.is_file()
                    and hashlib.sha256(frame.read_bytes()).hexdigest()
                    == item.get("screenshots", {}).get(name, {}).get("sha256")
                )
                if frame_verified:
                    verified_frames.add(name)
                same = same and frame_verified
        app = bind["artifacts"]["ios-ipados"]
        front = bind["artifacts"]["frontend"]
        requirements = {
            "selected package identities, source and headers": selected_ok,
            "recorded simulator archive, frontend and product revision match the selected build": (
                int(bind["run"]) == archive_run
                and bind["source"] == entry["source"]
                and bind.get("simulator_package") == {k: sim.get(k) for k in ("name", "bytes", "sha256")}
                and (app["id"], app["digest"]) == (entry["archive_id"], entry["archive_digest"])
                and bool(re.fullmatch(SHA, bind["frontend_tar_sha256"]))
                and archive(archive_run, front["id"], front["digest"], "candidate-frontend")
                and any(
                    j["name"] == "distribution / frontend" and j["conclusion"] == "success"
                    for j in workflow(archive_run)[1]
                )
            ),
            "equivalent review harness and successful replay job": (
                equivalent(source, item["replay_commit"], isolated_ipad_replay=isolated_ipad)
                and run_number(item["replay_run"]) == run_number(item["replay_job"])
                and item["conclusion"] == "success"
                and job(item["replay_job"], "ios-runtime", item["replay_commit"])
            ),
            "matching replay archive, runtime receipts and supplied XCTest frames": same
            and archive(
                run_number(item["replay_job"]),
                item["archive_id"],
                item["archive_digest"],
                "rendered-ios-ipados",
            ),
        }
        add(
            p.relative_to(EVIDENCE).as_posix(),
            requirements,
            item["replay_job"],
            item["conclusion"],
            bind["source"],
            item["smoke"],
            details,
            verified_frames,
        )
    checks = {}
    for family in families:
        for criterion in ("lifecycle", "native_control", "safari_result"):
            hits = [r["receipt"] for r in observations if r["eligible"] and r["devices"][family][criterion]]
            checks[f"{family}_{criterion}"] = {"verified": bool(hits), "receipts": hits}
    return checks, observations


def attestations(manifest, entries, bound, source):
    receipts = {r["receipt"]: r for r in manifest["verified_native_attestations"]}
    verified = []
    missing = [
        f"{target}/*{suffix}" for target in TARGETS.keys() - entries.keys() for suffix in TARGETS[target][1]
    ]
    for target, entry in entries.items():
        run = run_number(entry["job"])
        for package in entry["packages"]:
            name = package["name"]
            path = package.get("attestation_receipt")
            match = False
            if (
                bound[target]
                and path in receipts
                and (EVIDENCE / path).is_file()
                and equivalent(source, entry["source"])
            ):
                receipt = read(path)
                subject = f"candidate-{target}/{name}"
                match = (
                    EVIDENCE_INPUTS[path] == receipts[path]["receipt_sha256"]
                    and (receipt["source"], receipt["run"]) == (entry["source"], run)
                    and receipt["repository"] == REPO
                    and receipt["source_ref"] == "refs/heads/" + BRANCH
                    and receipt["signer_workflow"] == REPO + "/.github/workflows/distribution.yml"
                    and receipt["oidc_issuer"] == "https://token.actions.githubusercontent.com"
                    and receipt["predicate_type"] == "https://slsa.dev/provenance/v1"
                    and receipt["github_hosted_only"] is True
                    and any(
                        s["artifact"] == subject
                        and s["subject"] == name
                        and s["sha256"] == package["sha256"]
                        and re.fullmatch(
                            re.escape(RUN_URL) + str(run) + r"/attempts/[1-9][0-9]*", s["invocation"]
                        )
                        for s in receipt["verified_packages"]
                    )
                )
            (verified if match else missing).append(f"{target}/{name}")
    return {
        "verified": len(verified) == 20 and not missing,
        "verified_subjects": verified,
        "missing_subjects": missing,
    }


def evaluate(source, base_run):
    manifest = read("artifact-manifest.json")
    if manifest["audited_source"] != source:
        raise ValueError("Regenerate the manifest for the audited source")
    ci, jobs = workflow(base_run)
    entries = {e["platform"]: e for e in manifest["native_candidate_artifacts"]}
    if len(entries) != len(manifest["native_candidate_artifacts"]) or entries.keys() - TARGETS.keys():
        raise ValueError("Duplicate or unknown platform package record")
    checks = {}
    bound = {}
    observations = []

    def gate(name, ok, **details):
        checks[name] = {"verified": bool(ok), **details}

    for name in ("verify (ubuntu-latest)", "verify (windows-latest)", "verify (macos-latest)", "security"):
        matches = [
            j for j in jobs if j["name"] == name and j["head_sha"] == source and j["conclusion"] == "success"
        ]
        gate(name, ci["head_sha"] == source and len(matches) == 1, jobs=[j["html_url"] for j in matches])
    pub = read("web-pwa/public-publish.json")
    demo = read("web-pwa/public-demo.json")
    frontend_run = run_number(pub["run"])
    ok = (
        equivalent(source, pub["source"])
        and workflow(frontend_run)[0]["head_sha"] == pub["source"]
        and any(
            j["name"] == "distribution / frontend" and j["conclusion"] == "success"
            for j in workflow(frontend_run)[1]
        )
        and archive(frontend_run, None, pub["archive_digest"], "candidate-frontend")
        and demo["source"] == pub["source"]
        and demo["artifact_sha256"] == pub["archive_digest"]
        and demo["service_worker_sha256"] == pub["service_worker_sha256"]
        and demo["result"] == "21*2 = 42"
    )
    gate("frontend", ok, run=pub["run"], archive=pub["archive_digest"], receipt="web-pwa/public-demo.json")
    for target, (family, _) in TARGETS.items():
        if target not in entries:
            gate(target, False, reason="No selected native package receipt for this platform")
            continue
        entry = entries[target]
        origin, valid = selected(entry, source)
        bound[target] = valid
        if target == "ios-ipados":
            mobile, observations = apple(entry, source, origin, valid)
            checks.update(mobile)
            gate(
                "Apple device and simulator packages",
                valid
                and job(entry["job"], "distribution / ios", entry["source"], green=False)
                and "iPhoneSimulator"
                in origin.get("inspected_binary_headers", {}).get("simulator", {}).get("platforms", [])
                and "iPhoneOS"
                in origin.get("inspected_binary_headers", {}).get("device", {}).get("platforms", []),
                receipt=entry["receipt"],
                source=entry["source"],
            )
            continue
        test = android if target == "android" else partial(desktop, target, family)
        role = (
            "distribution / android"
            if target == "android"
            else r"distribution / desktop \([^,]+, " + family + ", " + re.escape(target) + r"\)"
        )
        if target == "android":
            gate(
                "Android package build",
                valid
                and run_number(origin["build_job"]) == run_number(entry["job"])
                and job(origin["build_job"], "distribution / android-build", entry["source"]),
                job=origin["build_job"],
                archive=entry["archive_digest"],
            )
        eligible = []
        if (
            valid
            and origin["conclusion"] == "success"
            and job(entry["job"], role, entry["source"])
            and test(origin["smoke"])
        ):
            eligible.append({"mode": "origin", "job": entry["job"], "receipt": entry["receipt"]})
        if family in {"android", "linux"}:
            for p in sorted((EVIDENCE / family).glob(f"replay-*-{target}.json")):
                replay = read(p)
                if valid and replay_android_linux(replay, entry, source) and test(replay["results"]):
                    eligible.append(
                        {
                            "mode": "same-package replay",
                            "job": replay["job"],
                            "receipt": p.relative_to(EVIDENCE).as_posix(),
                        }
                    )
        gate(
            target,
            eligible,
            source=entry["source"],
            origin_job=entry["job"],
            origin_conclusion=origin["conclusion"],
            proofs=eligible,
        )
    checks["20 SLSA package subjects"] = attestations(manifest, entries, bound, source)
    missing = [key for key, value in checks.items() if not value["verified"]]
    return {
        "schema": 1,
        "audited_product_source": source,
        "verifier_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "base_run": ci["html_url"],
        "base_conclusion": ci["conclusion"],
        "base_jobs": [{k: j[k] for k in ("name", "html_url", "status", "conclusion")} for j in jobs],
        "scope": "Supplemental review evidence when runner capacity prevents a single complete matrix. Owner review remains required.",
        "status": "pending" if missing else "evidence_for_review",
        "pending": missing,
        "criteria": checks,
        "apple_observations": observations,
        "receipt_sha256": dict(sorted(EVIDENCE_INPUTS.items())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("base_run", type=int)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("cross-run.json"))
    args = parser.parse_args()
    result = evaluate(args.source, args.base_run)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(result["status"], *result["pending"], sep="\n")
    raise SystemExit(2 if result["pending"] else 0)
