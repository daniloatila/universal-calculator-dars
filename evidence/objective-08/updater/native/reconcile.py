"""Reconcile the milestone's scenarios against recorded native, browser and physical receipts."""
import hashlib
import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]


def read(path):
    file = OUT / path
    return json.loads(file.read_text(encoding="utf-8-sig")) if file.is_file() else {}


def main():
    tests = read("native/tests.json")
    hashes = tests["source_sha256_lf"]
    repo = OUT.parents[2]
    native_source = tests["source_commit"]
    subprocess.run(["git", "merge-base", "--is-ancestor", native_source, "HEAD"], cwd=repo, check=True)
    for filename, measured in hashes.items():
        blob = subprocess.check_output(["git", "show", f"{native_source}:{filename}"], cwd=repo)
        assert hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest() == measured, filename
    old = read("../../objective-07/updater/tests.json")["scenarios"]
    assert len(old) == 34
    suite = {name.rsplit("::", 1)[-1] for name in tests["tests"]}
    after = read("web/after.json")
    periodic = read("web/periodic.json")
    physical = read("windows/physical-upgrade.json")
    chrome = read("web-pwa/chrome.json")
    ui = read("web/scheduler.json")
    phy = physical.get("previous_pe_version") == "0.9.1" and physical.get("updated_pe_version") == "1.0.0"
    starts = physical.get("launches", [])
    physical_rows = {
        1: physical.get("test_registry_absent") and physical.get("unicode_install_path"),
        2: physical.get("authenticated_installer") and physical.get("installer_spawn") == "restarting",
        3: physical.get("authenticated_manifest") and physical.get("authenticated_mandatory"),
        4: len(physical.get("preserved_document_hashes", {})) == 6,
        5: len(starts) == 3 and all(row.get("preference") == "oled" for row in starts)
            and physical.get("synthetic_credential_preserved") and physical.get("synthetic_credential_cleaned"),
        24: physical.get("persisted_offline_lock") and physical.get("recovered_interrupted_staging"),
        25: physical.get("recovered_interrupted_staging") and physical.get("offline_install"),
        27: physical.get("persisted_offline_lock"),
        33: len(starts) == 3 and all(row.get("externalRequestsDuringCalculation") == 0 for row in starts),
    }
    def native(test):
        return test in suite, "native/tests.json#" + test
    def installed(*rows):
        return phy and all(physical_rows[n] for n in rows), "windows/physical-upgrade.json"
    def page(data, name, *keys):
        return (data.get("automatic_discovery") is True and data.get("manual_update_clicks") == 0
                and all(bool(data.get(key)) for key in keys)), f"web/{name}.json"
    def scheduled(prefix):
        names = ui.get("scenarios", [])
        return (ui.get("failed") == 0 and ui.get("passed") == len(names)
                and any(name.startswith(prefix) for name in names)), "web/scheduler.json"
    def row(number, title, checks):
        return {"id": number, "scenario": title,
                "status": "passed" if all(passed for passed, _ in checks) else "awaiting_evidence",
                "checks": [{"evidence": path, "verified": bool(passed)} for passed, path in checks]}
    chrome_checks = (bool(chrome.get("results")) and all(item.get("passed") for item in chrome["results"])
                     and chrome.get("external_origins") == [])
    historical = []
    for item in old:
        n = item["id"]
        if n in physical_rows:
            checks = [installed(n)]
        elif n == 28:
            checks = [page(after, "after", "proof_export")]
        elif n in (31, 32):
            checks = [(chrome_checks and (chrome.get("installability", {}).get("installed") if n == 31
                        else chrome.get("worker_sha256") != chrome.get("prior_worker_sha256")), "web-pwa/chrome.json")]
        elif n == 34:
            policy = read("network-policy.json")
            checks = [native("redirects_are_confined"), native("revoke_closes_metadata_and_partial_download_sockets"),
                      (policy.get("version") == "1.0.0", "network-policy.json")]
        else:
            name = "distinct_signatures_and_target_identity" if n == 16 else item["evidence"]
            checks = [native(name)]
        historical.append(row(n, item["scenario"], checks))
    socket = native("revoke_closes_metadata_and_partial_download_sockets")
    floor = native("signed_check_restart_offline_and_version_confirmation")
    storage = native("storage_failure_preserves_only_a_previously_verified_floor")
    corrupt = native("altered_manifest_and_unavailable_asset_have_distinct_results")
    process = native("concurrent_processes_observe_new_floor")
    immediate = page(after, "after")
    later = page(periodic, "periodic")
    assert tests["failed"] == 0
    assert periodic["blocked_http_503_retry_ms"] == 60000 and periodic["retained_floor"]
    visits = [a for a in periodic["actions"] if a["action"] == "check"]
    assert visits[2]["blocked"] and visits[2]["reason"] == "network"
    assert visits[3]["blocked"] and visits[3]["reason"] is None
    checks = [
        ("Offline startup without a remote request", [socket, (after.get("initial_offline_requests") == 0, "web/after.json")]),
        ("Offline startup with an authenticated mandatory floor", [floor, page(after, "after", "reopened_offline_blocked")]),
        ("Automatic discovery on granting online consent", [immediate]),
        ("Publication discovered during an active session", [later]),
        ("Mandatory update without a manual check", [immediate, later]),
        ("Altered manifest cannot introduce a block", [corrupt]),
        ("Missing artifact cannot introduce a block", [corrupt]),
        ("Temporary network failure cannot introduce a block", [native("concurrent_cancel_and_refused_connection")]),
        ("Backoff suppresses extra checks", [native("unsuccessful_transfers_never_create_a_block"), corrupt,
                                             scheduled("failed checks back off")]),
        ("Online and offline transitions", [socket, immediate]),
        ("Entering offline closes a partial download and removes staging", [socket]),
        ("Automatic and manual requests share one active check", [socket, scheduled("manual and automatic checks join")]),
        ("Stale permits and signed responses cannot overwrite a newer floor", [socket, process, storage]),
        ("Mandatory floor survives restart", [floor, page(after, "after", "reopened_offline_blocked")]),
        ("Admitted work drains and data can be exported", [scheduled("admitted multi-step computation drains"),
            page(after, "after", "admitted_worker_result_delivered_after_block", "proof_export", "draft_preserved")]),
        ("Real previous-to-candidate installation", [installed(1, 2)]),
        ("Interrupted update recovery", [installed(24, 25), native("failed_installer_keeps_data_and_lock")]),
        ("Documents, preferences and synthetic credential survive", [installed(4, 5)]),
        ("Fixed GETs omit mathematical data and unnecessary identifiers", [floor, installed(33)]),
        ("A second live offline instance observes the authenticated minimum", [process, page(after, "after", "second_offline_instance_observed_block")]),
    ]
    required = [row(i, title, evidence) for i, (title, evidence) in enumerate(checks, 1)]
    def counts(rows):
        return {"total": len(rows), "passed": sum(item["status"] == "passed" for item in rows)}
    result = {"schema": 1, "version": "1.0.0", "native_source_commit": native_source,
              "historical_definition": "../../objective-07/updater/tests.json",
              "historical_results": counts(historical), "revision_results": counts(required),
              "historical": historical, "revision": required,
              "scope": "Coverage by method is explicit in each referenced receipt. Empty or missing receipts leave a case pending."}
    (OUT / "updater-regression.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result["historical_results"], result["revision_results"])


if __name__ == "__main__":
    main()
