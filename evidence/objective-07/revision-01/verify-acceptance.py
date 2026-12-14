"""Check the corrective review, or verify a delivered Git commit without modifying any receipt."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-07-distribution-updates"
PRIOR_MAIN = "e467101260980beeb3f5f5840e4ba5529a8ca7d1"
CHECKS = {"verify (windows-latest)", "verify (ubuntu-latest)", "verify (macos-latest)", "security"}


def read(name):
    return json.loads((OUT/name).read_bytes())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", "repos/"+REPO+"/"+path], cwd=ROOT))


def greens(source, run_id):
    run = api("actions/runs/"+run_id)
    assert run["head_sha"] == source and run["event"] == "push" and run["head_branch"] == BRANCH
    assert run["status"] == "completed" and run["conclusion"] == "success"
    jobs = api("actions/runs/"+run_id+"/jobs?per_page=100")["jobs"]
    four = {job["name"]:{"conclusion":job["conclusion"], "url":job["html_url"]} for job in jobs if job["name"] in CHECKS}
    assert set(four) == CHECKS and all(j["conclusion"] == "success" for j in four.values())
    return {"source":source, "run":int(run_id), "url":run["html_url"], "jobs":four}


def check_inventory(manifest):
    records = [(manifest["dependency_inventory"]["file"], manifest["dependency_inventory"]["sha256"])]
    for key, field in (("developer_packages", "evidence"), ("physical_upgrade_pair", "provenance"),
                       ("physical_upgrade_pair", "execution")):
        records.append((manifest[key][field], manifest[key][field + "_sha256"]))
    for name, expected in records:
        payload = (OUT / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(payload).hexdigest() == expected, name
    assert not manifest["historical_digest_comparison"]["intersection"]
    assert len({row["target"] for row in manifest["artifacts"]}) == 9
    packages = [p for row in manifest["artifacts"] for p in row["packages"]]
    assert len(packages) == 21
    for row in manifest["artifacts"]:
        assert row["source"] == manifest["source_commit"] and row["job_conclusion"] == "success"
        for package in row["packages"]:
            assert package["attestation"]["subject"] == package["name"]
            assert len(bytes.fromhex(package["sha256"])) == 32


def verify_delivery(run_id):
    head = git("rev-parse", "HEAD")
    gate = read("acceptance.json")
    assert gate["status"] == "READY_FOR_REVIEW"
    git("diff", "--quiet", "HEAD", "--", "evidence/objective-07/revision-01")
    git("merge-base", "--is-ancestor", gate["security_main"], head)
    git("merge-base", "--is-ancestor", gate["verification_commit"], head)
    git("diff", "--quiet", gate["verification_commit"], head, "--", *read("source-identity.json")["scoped_paths"])
    check_inventory(read("artifact-manifest.json"))
    print(json.dumps(greens(head, run_id), indent=2))


def main(source, run_id):
    identity = read("source-identity.json")
    assert identity["package_source"] == source
    checks = greens(identity["verification_commit"], run_id)
    pull = api("pulls/1")
    followup = api("pulls/2")
    main_tip = git("ls-remote", "origin", "refs/heads/main").split()[0]
    assert pull["merged"] and pull["base"]["ref"] == "main"
    assert followup["merged"] and followup["base"]["ref"] == "main"
    assert followup["merge_commit_sha"] == main_tip
    git("merge-base", "--is-ancestor", pull["merge_commit_sha"], main_tip)
    git("merge-base", "--is-ancestor", main_tip, "HEAD")
    git("merge-base", "--is-ancestor", source, "HEAD")
    sync = git("rev-list", "--first-parent", "--merges", identity["verification_commit"] + "..HEAD").splitlines()
    assert len(sync) == 1
    assert git("show", "-s", "--format=%P", sync[0]).split() == [identity["verification_commit"], main_tip]
    tree = git("rev-parse", sync[0] + "^{tree}")
    assert tree == git("rev-parse", identity["verification_commit"] + "^{tree}")
    assert set(git("diff", "--name-only", PRIOR_MAIN, main_tip).splitlines()) == {"Cargo.lock", "apps/desktop/Cargo.toml"}
    assert 'version = "0.6.2"' in git("show",main_tip+":apps/desktop/Cargo.toml")
    assert 'serde_json = "=1.0.157"' in git("show",main_tip+":apps/desktop/Cargo.toml")
    assert 'serde = { version = "=1.0.230"' in git("show",main_tip+":apps/desktop/Cargo.toml")
    git("diff","--quiet",identity["verification_commit"],"HEAD","--","apps/desktop","apps/web/src","crates","Cargo.lock","sdk")
    approvals = {}
    for number in range(1,7):
        obj = f"{number:02}"
        previous = read(f"../../objective-{obj}/approval.json")
        assert previous["status"] == "APPROVED" and previous["approved"] and previous["assessment"]["score"] == 95
        approvals[obj] = {"status":"APPROVED", "score":95}
    updater = read("updater-regression.json")
    assert updater["historical_results"] == {"passed":34,"total":34} and updater["revision_results"] == {"passed":20,"total":20}
    assert read("tests.json")["source"] == source and read("tests.json")["positions"] == 602
    binding = read("web/ci-frontend/binding.json")
    assert binding["source"] == source and binding["rust_source"] in {source, identity["verification_commit"]}
    deployed = read("web-pwa/public-publish.json")
    assert deployed["runtime"]["live_runtime_digest"] == binding["runtime_sha256"]
    assert deployed["archive_digest"] == binding["archive_digest"]
    transition = read("web-pwa/cache-transition.json")
    assert transition["rebuilt_runtime"]["runtime_sha256"] == binding["runtime_sha256"]
    assert transition["worker_sha256"] == deployed["service_worker_sha256"] != transition["prior_worker_sha256"]
    assert len(transition["results"]) == 9 and all(row["passed"] for row in transition["results"])
    assert not transition["synthetic_prior"] and not transition["external_origins"]
    for check in binding["checks"]:
        proof = read("web/ci-frontend/" + check)
        assert proof["automatic_discovery"] and proof["runtime_sha256"] == binding["runtime_sha256"]
    assert read("web/before-nsis.json")["fixture"]["sha256"] == read("windows/physical-upgrade.json")["updated_setup_sha256"]
    assert read("windows/physical-regression.json")["historical_passed"] == 17
    assert read("windows/physical-benchmark.json")["candidate"]["sha256"] == read("windows/hosted-executable.json")["exe_sha256"]
    manifest = read("artifact-manifest.json")
    assert manifest["source_commit"] == source
    check_inventory(manifest)
    performance = read("benchmarks.json")
    assert performance["paired_windows"]["status"] == performance["distribution"]["status"] == "measured"
    assert performance["incremental_physical_ram_under_100_MB"]["status"] == "open"
    matrix = {row["target"]:row for row in read("platform-matrix.json")["targets"]}
    exercised = ["Windows x64","Windows ARM64","Linux x64","Linux ARM64","macOS Intel x64","macOS Apple Silicon ARM64",
                 "Android emulator","iOS simulator","iPadOS simulator","Safari macOS","Safari iPhone","Safari iPad",
                 "Chrome","Edge","Playwright Firefox","Playwright WebKit","PWA","Public web development demo"]
    assert all(matrix[name]["tested"] for name in exercised), [name for name in exercised if not matrix[name]["tested"]]
    assert matrix["Public web development demo"]["distributed"] and matrix["PWA"]["installation_verified"]
    previous_rows = {row["target"]:row for row in read("../platform-matrix.json")["targets"]}
    assert set(matrix) == set(previous_rows)
    for name, row in previous_rows.items():
        for capability in ("tested", "installation_verified", "update_verified", "distributed"):
            if row.get(capability):
                assert matrix[name].get(capability), (name, capability)
        if row.get("simulator_touch"):
            assert matrix[name].get("simulator_touch", {}).get("accessibility_result") == "42", name
    for device in ["iOS device","iPadOS device","Android phone/tablet"]:
        assert not matrix[device]["tested"]
    assert read("web-pwa/public-demo.json")["source"] == source
    hotfix = read("main-security-hotfix.json")
    assert hotfix["state"] == "VERIFIED_ON_MAIN"
    assert hotfix["base"]["commit"] == PRIOR_MAIN and hotfix["merged_commit"] == pull["merge_commit_sha"]
    assert set(hotfix["audits"]["before"]["vulnerabilities"]) == {"RUSTSEC-2026-0649","RUSTSEC-2026-0650"}
    assert hotfix["audits"]["after"]["vulnerability_count"] == hotfix["audits"]["after"]["yanked_count"] == 0
    refresh = hotfix["yanked_followup"]
    assert refresh["base"]["commit"] == hotfix["merged_commit"]
    assert refresh["merged_commit"] == hotfix["final_main"] == main_tip
    assert refresh["audits"]["before"]["yanked_count"] == 3
    assert refresh["audits"]["after"]["yanked_count"] == refresh["audits"]["after"]["vulnerability_count"] == 0
    for validation in (hotfix["required_run"], refresh["required_run"], refresh["post_merge_main_ci"]):
        jobs = {j["name"]:j for j in validation["jobs"] if j["name"] in CHECKS}
        assert set(jobs) == CHECKS and all(j["conclusion"] == "success" for j in jobs.values())
    assert json.loads((ROOT/"apps/desktop/src/updater/trust.json").read_bytes()) == {"stable":None,"experimental":None}
    record = {"schema":1, "objective":"07", "version":"0.9.1", "status":"READY_FOR_REVIEW", "review_branch":BRANCH,
              "audited_source_commit":source, "verification_commit":identity["verification_commit"],
              "source_equivalence":"source-identity.json", "source_checks":checks, "previous_main":PRIOR_MAIN, "security_main":main_tip,
              "sync_from_main":{"merge_commit":sync[0], "unchanged_verified_tree":tree},
              "main_pull_request":pull["html_url"], "withdrawn_dependencies_pull_request":followup["html_url"],
              "previous_objectives":approvals, "objective_08":"NOT_STARTED",
              "acceptance_evidence":["findings.json","main-security-hotfix.json","updater-regression.json","network-policy.json",
                  "tests.json","benchmarks.json","artifact-manifest.json","platform-matrix.json","security.md","compatibility.md"],
              "delivery_checks":"On the delivered commit run python -B evidence/objective-07/revision-01/verify-acceptance.py --delivery RUN_ID. See reproduction.md for the Actions lookup.",
              "external_or_open_criteria":["official updater roots and private custody","production OS signatures, notarization and store enrollment",
                  "physical mobile and ChromeOS hardware","under 100 MB incremental physical RAM","trained-model AI inference"],
              "stable_release_published":False}
    (OUT/"acceptance.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--delivery"]:
        verify_delivery(sys.argv[2])
    else:
        main(*sys.argv[1:])
