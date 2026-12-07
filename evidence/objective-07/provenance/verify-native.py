"""Check each downloaded native candidate against its hosted GitHub Actions SLSA attestation."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
RUN = int(sys.argv[1])
REPO = "daniloatila/universal-calculator-dars"
BRANCH = "refs/heads/codex/objective-07-distribution-updates"
SIGNER = REPO + "/.github/workflows/distribution.yml"
PREDICATE = "https://slsa.dev/provenance/v1"
ISSUER = "https://token.actions.githubusercontent.com"
BASE = ROOT / "artifacts/objective-07/native-ci-runs" / str(RUN)
EXTENSIONS = {".exe", ".msi", ".zip", ".deb", ".rpm", ".appimage", ".dmg", ".apk", ".aab", ".ipa"}


def github(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/runs/{RUN}" + endpoint]))


run = github("")
archives = github("/artifacts?per_page=100")["artifacts"]
folders = [a["name"] for a in archives if a["name"].startswith("candidate-") and a["name"] != "candidate-frontend"]
selected = sorted(set(sys.argv[2:]))
if selected:
    allowed = runpy.run_path(str(ROOT / "scripts/distribution/collect-native.py"))["TARGETS"]
    if any(name not in allowed or "candidate-" + name not in folders for name in selected):
        raise ValueError("Selected native targets must have archives in this run")
    folders = ["candidate-" + name for name in selected]
files = []
for folder in sorted(folders):
    manifest = json.loads((BASE / folder / "manifest.json").read_bytes())
    if manifest["source_commit"] != run["head_sha"] or str(manifest["github_run"]) != str(RUN):
        raise RuntimeError("Unexpected source or run in package manifest")
    members = [f for f in manifest["files"] if Path(f["name"]).suffix.lower() in EXTENSIONS]
    if not members:
        raise RuntimeError(f"No native packages in {folder}")
    for item in members:
        path = BASE / folder / item["name"]
        if path.parent != BASE / folder or path.is_symlink() or not path.is_file():
            raise ValueError("Unexpected native package path")
        files.append((path, item["sha256"]))
if not files:
    raise RuntimeError("Run has no native artifacts to verify")


def verify(pair):
    path, expected = pair
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected or path.relative_to(BASE).parts[0] not in folders:
        raise RuntimeError("Unexpected local artifact or checksum")
    command = ["gh", "attestation", "verify", str(path), "--repo", REPO, "--source-ref", BRANCH,
               "--source-digest", run["head_sha"], "--signer-workflow", SIGNER, "--deny-self-hosted-runners",
               "--predicate-type", PREDICATE, "--cert-oidc-issuer", ISSUER, "--format", "json"]
    for item in json.loads(subprocess.check_output(command)):
        statement = item["verificationResult"]["statement"]
        invocation = statement["predicate"]["runDetails"]["metadata"]["invocationId"]
        if not invocation.startswith(run["html_url"] + "/attempts/"):
            continue
        for subject in statement["subject"]:
            if subject["digest"].get("sha256") == digest and Path(subject["name"]).name == path.name:
                return {"artifact": path.relative_to(BASE).as_posix(), "sha256": digest,
                        "subject": subject["name"], "invocation": invocation}
    raise RuntimeError(f"No verified subject matched this run and file: {path.name}")


# gh refreshes its local Sigstore trust metadata during verification.
rows = [verify(pair) for pair in files]
report = {"schema": 1, "run": RUN, "source": run["head_sha"], "repository": REPO, "source_ref": BRANCH,
          "signer_workflow": SIGNER, "oidc_issuer": ISSUER, "predicate_type": PREDICATE,
          "github_hosted_only": True, "cli_version": subprocess.check_output(["gh", "--version"], text=True).splitlines()[0],
          "native_archives": sorted(folders), "verified_packages": rows}
suffix = "-" + "-and-".join(selected) if selected else ""
destination = Path(__file__).with_name(f"native-{RUN}{suffix}.json")
if destination.exists():
    previous = json.loads(destination.read_bytes())
    if previous["source"] != report["source"]:
        raise RuntimeError("Existing readback belongs to a different source")
    originals = {r["artifact"]: r["sha256"] for r in previous["verified_packages"]}
    observed = {r["artifact"]: r["sha256"] for r in rows}
    if any(observed.get(name) != digest for name, digest in originals.items()):
        raise RuntimeError("A retained original subject was changed or omitted")
    additions = [r for r in rows if r["artifact"] not in originals]
    if not additions:
        print(f"Reverified {len(rows)} native attestations. The original readback is preserved.")
        sys.exit(0)
    report["previous_readback"] = destination.name
    report["verified_packages"] = additions
    report["native_archives"] = sorted({r["artifact"].split("/")[0] for r in additions})
    destination = destination.with_name(f"native-{RUN}{suffix}-attempt-{run['run_attempt']}-additional.json")
destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
print(f"Verified native package attestations: {len(rows)}. Native archives: {len(folders)}.")
