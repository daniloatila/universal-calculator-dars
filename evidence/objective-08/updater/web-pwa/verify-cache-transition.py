"""Exercise Chrome with two real Pages trees, including a rebuild at the same application version."""
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PREVIOUS = "a02d38db6c0a380b6595f005d813b6b0ca6eaf00"
PRIOR_SOURCE = "e6e3ad6a84daa45c2529fb2dd60fb787814b5a38"
ORIGINAL_BASELINE = "e7088da8af732d4da2050efe400095dc8ac9127c"
if "--web-fix" in sys.argv:
    original = json.loads((HERE / "public-publish.json").read_bytes())
    PREVIOUS, PRIOR_SOURCE = original["published_commit"], original["source"]
    HERE = HERE.parent / "web-fix"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def unpack(tree, folder):
    files = {}
    for row in git("ls-tree", "-rz", tree).decode().split("\0"):
        if not row:
            continue
        entry, name = row.split("\t", 1)
        mode, kind, oid = entry.split()
        path = PurePosixPath(name)
        assert mode == "100644" and kind == "blob" and not path.is_absolute()
        assert ".." not in path.parts and "\\" not in name and ":" not in name
        blob = git("cat-file", "blob", oid)
        destination = folder / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as file:
            file.write(blob)
        if name != "source.json":
            files[name] = sha256(blob).digest()
    fingerprint = sha256()
    for name in sorted(files, key=str.lower):
        fingerprint.update(name.encode() + b"\0" + files[name])
    return {"tree": tree, "source": json.loads((folder / "source.json").read_bytes())["commit"],
            "runtime_files": len(files), "runtime_sha256": fingerprint.hexdigest(),
            "worker_sha256": files["dars-worker.js"].hex()}


def main():
    gate = json.loads((HERE / "pages-preflight.json").read_bytes())
    previous = git("rev-parse", PREVIOUS + ":candidate").decode().strip()
    raw = ROOT / "artifacts/objective-08"
    raw.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pwa-transition-", dir=raw) as folder:
        old, new, report = (Path(folder) / name for name in ("old", "new", "results.json"))
        before = unpack(previous, old)
        after = unpack(gate["candidate_tree"], new)
        assert after["runtime_sha256"] == gate["runtime"]["sorted_path_nul_raw_sha256_set_sha256"]
        assert after["source"] == gate["source"] and before["source"] == PRIOR_SOURCE
        assert before["worker_sha256"] != after["worker_sha256"]
        # This supplementary run keeps all nine browser assertions. The normal
        # 0.9.1 upgrade test pins a different previous source in the same suite.
        suite = "apps/web/tests/distribution.mjs"
        original = git("show", gate["source"] + ":" + suite)
        assert original.count(ORIGINAL_BASELINE.encode()) == 1
        adjusted = original.replace(ORIGINAL_BASELINE.encode(), PRIOR_SOURCE.encode())
        subprocess.run(["node", "--input-type=module", "-", "chrome", str(report)],
                       cwd=(ROOT / suite).parent, input=adjusted,
                       env={**os.environ, "DARS_WEB_PREVIOUS_DIST": str(old), "DARS_WEB_DIST": str(new)}, check=True)
        data = json.loads(report.read_bytes())
        assert not data["synthetic_prior"] and not data["external_origins"]
        assert data["prior_worker_sha256"] == before["worker_sha256"]
        assert data["worker_sha256"] == after["worker_sha256"]
        assert data["results"] and all(row["passed"] for row in data["results"])
        data.update(previous_pages_commit=PREVIOUS, previous_runtime=before, rebuilt_runtime=after)
        data["suite"] = {"path": suite, "source_sha256": sha256(original).hexdigest(),
                         "only_change": "Expected previous source changed from the 0.9.1 pin to the preceding 1.0.0 Pages source.",
                         "executed_sha256": sha256(adjusted).hexdigest()}
        (HERE / "cache-transition.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
