"""Assemble the acceptance ledger from checked receipts for a single product source."""
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent


def read(name):
    return json.loads((OUT/name).read_bytes())


def main(source):
    history = read("../../objective-07/tests.json")["original_baseline"]
    native = read("historical-native.json")
    web = read("browser.json")
    win = read("windows/physical-regression.json")
    linux = read("regression.json")
    formats = read("current-formats.json")
    updater = read("../updater/updater-regression.json")
    identity = read("../release-readiness/source-identity.json")
    assert source == identity["package_source"]
    assert {source} == {row["source"] for row in (native, web, formats)}
    assert win["source"] == identity["verification_commit"]
    assert linux["source"] in (source, identity["verification_commit"])
    assert updater["native_source_commit"] in (source, identity["verification_commit"])
    assert native["cli_sha256"] == formats["cli_sha256"]
    assert win["historical_failed"] == 0 and win["external_requests_observed"] == 0
    assert len(win["offline_science"]) == 7 and len(win["offline_financial"]) == 5
    assert len(set(win["modules"])) == 25
    assert web["node_passed"] >= 123 and web["previous_identities_verified"] == 272
    assert web["module_language_checks"] == 1050 and web["intelligence_language_checks"] == 42
    assert len(web["locales"]) == 7 and len(web["flows"]) == 4
    # The two historical browser subsets are part of the full suite. They do not
    # add independent coverage beyond the corresponding original case identities.
    measured = {
        "rust_core": (len(native["rust_core"]), "historical-native.json"),
        "cli_independent_oracle": (native["cli"]["passed"], "historical-native.json"),
        "wasm_structured_independent_oracle": (native["structured"]["passed"], "historical-native.json"),
        "cli_wasm_parity": (native["parity"]["passed"], "historical-native.json"),
        "typescript_node": (web["node_passed"], "browser.json"),
        "physical_windows_chrome": (web["previous_identities_verified"], "browser.json"),
        "browser_explicit_offline": (web["offline"][0]["passed"], "browser.json"),
        "native_windows_webview2_ui": (win["historical_passed"], "windows/physical-regression.json"),
        "native_windows_provider_credentials": (len(native["credentials"]), "historical-native.json"),
        "native_windows_sensor_rust": (len(native["sensors"]), "historical-native.json"),
    }
    mapping = []
    for row in history["suites"]:
        observed, receipt = measured[row["suite"]]
        assert observed >= row["mapped"]
        mapping.append({"suite":row["suite"], "historical_positions":row["mapped"], "current_suite_passed":observed,
                        "evidence":receipt})
    assert len(measured) == len(mapping) == 10 and sum(row["historical_positions"] for row in mapping) == 602
    assert sum(linux["advanced_math_independent"].values()) == 2355
    assert sum(linux["math_cli_wasm"].values()) == 305 and sum(linux["finance_independent"].values()) == 577
    assert formats["financial_projections"] == 306 and linux["simulation_replays"] == 36
    assert linux["data_lab"]["groups"] == 23
    assert linux["hosted_chromium"] >= 272 and linux["node"] >= 123
    assert updater["historical_results"] == {"total":34,"passed":34} and updater["revision_results"] == {"total":20,"passed":20}
    result = {"schema":1, "version":"1.0.0", "source":source, "verification_commit":identity["verification_commit"],
              "linux_source":linux["source"], "windows_source":win["source"], "historical_baseline":history["source"],
              "positions":602, "mapping":mapping, "modules":win["modules"], "advanced_math":2355, "cli_wasm_math":305,
              "independent_finance":577, "finance_projections":306, "simulation_replays":36, "data_lab_groups":23,
              "physical_windows_ui_checks":win["historical_passed"], "offline_examples":{"science":7,"finance":5},
              "dimensional":{"valid":formats["valid_plans"],"rejected":formats["invalid_plans"]},
              "browser":{"historical":272, "local_passed":web["tests_passed"], "hosted_passed":linux["hosted_chromium"],
                        "node":web["node_passed"], "locales":web["locales"], "module_comparisons":1050,
                        "intelligence_comparisons":42, "automation":web["flows"]},
              "line_coverage":linux["coverage"], "update_scenarios":{"historical":34,"revision":20},
              "method":"Original positions are mapped into the maintained suites. Overlapping results are not summed."}
    (OUT/"tests.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main(sys.argv[1])
