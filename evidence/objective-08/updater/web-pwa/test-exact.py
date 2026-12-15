"""Test the exact runtime bytes of a candidate-frontend Actions artifact before publication."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
WEB_FIX = "--web-fix" in sys.argv
if WEB_FIX:
    EVIDENCE = EVIDENCE.parent / "web-fix"


def data(*args):
    return subprocess.check_output(args, cwd=ROOT)


def save(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8", newline="\n")


def main():
    source, run, previous = [arg for arg in sys.argv[1:] if arg != "--web-fix"]
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    prior = Path(previous).resolve(strict=True)
    # The dry run authenticates the enclosing artifact digest, inner checksum, CI source,
    # allowed paths, content types and WASM count, then writes a local Git tree of raw bytes.
    receipt = json.loads(data(sys.executable, "scripts/distribution/publish-demo.py", source, run))
    tree = receipt["candidate_tree"]
    rows = data("git", "ls-tree", "-rz", tree).decode().split("\0")
    raw = ROOT / "artifacts/objective-08"
    raw.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pages-", dir=raw) as folder:
        dist = Path(folder)
        files = {}
        for row in filter(None, rows):
            meta, name = row.split("\t", 1)
            mode, kind, oid = meta.split()
            path = PurePosixPath(name)
            assert mode == "100644" and kind == "blob" and not path.is_absolute()
            assert ".." not in path.parts and "\\" not in name
            target = dist / path
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = data("git", "cat-file", "blob", oid)
            target.write_bytes(payload)
            files[name] = sha256(payload).digest()
        assert len(files) == receipt["files"] and files["dars-worker.js"].hex() == receipt["service_worker_sha256"]
        assert json.loads((dist / "source.json").read_bytes())["commit"] == source
        del files["source.json"]
        digest = sha256()
        for name in sorted(files, key=str.lower):
            digest.update(name.encode() + b"\0" + files[name])
        binding = {"source":source, "candidate_tree":tree, "runtime_files":len(files),
                   "sorted_path_nul_raw_sha256_set_sha256":digest.hexdigest(),
                   "service_worker_sha256":files["dars-worker.js"].hex(),
                   "extraction":"Unmodified Git blobs from the candidate tree created by the verified Actions artifact dry run."}
        for browser in ("chrome", "msedge", "firefox", "webkit"):
            path = EVIDENCE / (browser + ".json")
            subprocess.run(["node", "apps/web/tests/distribution.mjs", browser, str(path)], cwd=ROOT,
                           env={**os.environ, "DARS_WEB_PREVIOUS_DIST":str(prior), "DARS_WEB_DIST":str(dist)},
                           check=True, stdout=subprocess.DEVNULL)
            actual = json.loads(path.read_bytes())
            assert actual["worker_sha256"] == receipt["service_worker_sha256"]
            assert actual["prior_worker_sha256"] == sha256((prior / "dars-worker.js").read_bytes()).hexdigest()
            assert not actual["synthetic_prior"] and not actual["external_origins"]
            assert actual["results"] and all(item["passed"] for item in actual["results"])
            if WEB_FIX:
                assert actual["current_cold"]["spurious_update_panel"] is False
            save(path.name, {**actual, "artifact_binding":binding})
            if browser == "chrome":
                chrome = actual
                save("published-artifact-chrome.json", {**actual, "artifact_binding":binding})
        if not WEB_FIX:
            for name in ("after.json", "periodic.json"):
                body = json.loads((raw/"browser-final"/name).read_bytes())
                save(EVIDENCE.parent/"web"/name, {**body,"source":source,"build":"local"})
        save("pages-preflight.json", {**receipt, "runtime":binding})
        signed = EVIDENCE / "ci-frontend" if WEB_FIX else EVIDENCE.parent / "web/ci-frontend"
        signed.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-B", "scripts/distribution/verify-update-schedule.py",
                        str(signed), "--dist", str(dist)], cwd=ROOT, check=True)
        evidence = ["after.json", "periodic.json"]
        for name in evidence:
            result = json.loads((signed / name).read_bytes())
            assert result["automatic_discovery"] and result["manual_update_clicks"] == 0
            assert result["runtime_sha256"] == digest.hexdigest()
        rust_source = data("git", "rev-parse", "HEAD").decode().strip()
        data("git", "diff", "--exit-code", source, "--", "apps/desktop", "Cargo.lock", "crates")
        save(signed / "binding.json", {
            "source": source, "run": receipt["run"], "archive_digest": receipt["archive_digest"],
            "candidate_tree": tree, "runtime_sha256": digest.hexdigest(), "rust_source": rust_source,
            "launcher": "scripts/distribution/verify-update-schedule.py --dist <exact Actions frontend>",
            "checks": evidence,
        })
        print(json.dumps({"source":source,"worker":chrome["worker_sha256"],"passed":len(chrome["results"])}))


if __name__ == "__main__":
    main()
