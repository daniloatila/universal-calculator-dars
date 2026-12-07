"""Bind a corrected distribution run and immutable package replays to the product under review."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-07-distribution-updates"

def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"], cwd=ROOT))

def snapshot(run_id, source):
    info = gh(f"actions/runs/{run_id}")
    assert info["head_branch"] == BRANCH and info["head_repository"]["full_name"] == REPO
    assert info["path"].split("@")[0] == ".github/workflows/ci.yml"
    changes = subprocess.check_output(
        ["git", "diff", "--name-only", source, info["head_sha"]], cwd=ROOT, text=True
    ).splitlines()
    # These paths describe how the tests ran or how their results were presented.
    allowed = (".github/workflows/", "evidence/", "docs/", "scripts/distribution/")
    for change in changes:
        if change in {"PROJECT_STATE.md", "ROADMAP.md", "README.md"}:
            continue
        # Only the Android package consumes this activity. Its new APK gets an independent receipt.
        if change == "apps/desktop/mobile/android/MainActivity.kt":
            continue
        if not change.startswith(allowed) or change.endswith(("/package.py", "/package.json", "/package-lock.json")):
            raise ValueError(f"Review the change to the product or package inputs: {change}")
    shared_paths = ["Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "crates", "apps/web",
                    "apps/desktop/src", "apps/desktop/tauri.conf.json", "apps/desktop/Cargo.toml",
                    "apps/desktop/capabilities","schemas","sdk","tests","community",".github/actions/candidate-assets",
                    "scripts/build-wasm.mjs","scripts/build-sdk.mjs","scripts/distribution/package.py",
                    "scripts/distribution/package.json","scripts/distribution/package-lock.json"]
    shared = [subprocess.check_output(["git","ls-tree","-rz",revision,"--",*shared_paths],cwd=ROOT)
              for revision in (source,info["head_sha"])]
    assert shared[0] == shared[1]
    shared_input_digest = hashlib.sha256(shared[0]).hexdigest()
    jobs = gh(f"actions/runs/{run_id}/attempts/{info['run_attempt']}/jobs?per_page=100")["jobs"]
    return {
        "run":run_id, "url":info["html_url"], "head":info["head_sha"], "attempt":info["run_attempt"],
        "status":info["status"], "conclusion":info["conclusion"], "changed_paths_from_package_source":changes,
        "equivalent_common_inputs":{"paths":shared_paths,"tracked_entries":shared[0].count(b"\x00"),
                                    "method":"SHA-256 over raw git ls-tree -rz output for each revision",
                                    "sha256":shared_input_digest},
        "jobs":[{k:j[k] for k in ("name","id","status","conclusion","html_url")} for j in jobs],
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_source")
    parser.add_argument("distribution_run", type=int)
    parser.add_argument("replay_runs", nargs="*", type=int)
    args = parser.parse_args()
    distribution = snapshot(args.distribution_run, args.package_source)
    receipt = {
        "audited_package_source":args.package_source,
        "distribution":distribution,
        "supplemental_runs":[snapshot(r,args.package_source) for r in args.replay_runs],
    }
    jobs = {j["name"]:j["conclusion"] for j in distribution["jobs"]}
    names = {"verify (windows-latest)", "verify (ubuntu-latest)", "verify (macos-latest)", "security",
             "distribution / frontend", "distribution / android-build", "distribution / android",
             "distribution / ios","distribution / attest"}
    desktop = [n for n in jobs if n.startswith("distribution / desktop (")]
    names.update(desktop)
    receipt["full_distribution_passed"] = (len(desktop)==6 and distribution["conclusion"]=="success"
                                             and all(jobs.get(n)=="success" for n in names))
    destination = Path(__file__).resolve().parent/"verification-ci.json"
    destination.write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf8", newline="\n")
    print(distribution["status"], distribution["conclusion"], receipt["full_distribution_passed"])

if __name__=="__main__":
    main()
