"""Verify the candidate's evidence and screenshot hashes directly against Git blobs."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "evidence/objective-08/release-manifest.json"


def git(*args, data=None):
    return subprocess.check_output(["git", *args], cwd=ROOT, input=data)


def main():
    if len(sys.argv) > 2:
        raise SystemExit("Usage: verify-manifest.py [commit]")
    ref = sys.argv[1] if len(sys.argv) == 2 else "HEAD"
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip().decode("ascii")
    manifest = json.loads(git("show", f"{commit}:{MANIFEST}"))
    records = git("ls-tree", "-rz", commit, "--", "evidence/objective-08", "docs/images/objective-08")
    files = {}
    for line in records.split(b"\0"):
        if line:
            header, path = line.decode().split("\t", 1)
            mode, kind, oid = header.split()
            if kind != "blob" or mode not in {"100644", "100755"}:
                raise SystemExit(f"Unexpected Git object at {path}")
            if path != MANIFEST:
                files[path] = oid
    expected = manifest["sha256"]
    if set(files) != set(expected) or not files:
        raise SystemExit("Manifest and Git paths differ")
    data = git("cat-file", "--batch", data="".join(v + "\n" for v in files.values()).encode())
    pos = 0
    for path, oid in files.items():
        start = data.index(b"\n", pos)
        found, kind, size = data[pos:start].decode().split()
        pos = start + 1 + int(size)
        body = data[start + 1:pos]
        if oid != found or kind != "blob" or sha256(body).hexdigest() != expected[path]:
            raise SystemExit(f"Hash mismatch at {path}")
        if path.endswith(".json"):
            json.loads(body)
        pos += 1
    if pos != len(data):
        raise SystemExit("Unexpected trailing data")
    source = manifest["development_demo"]["source"]
    if len(source) != 40 or any(c not in "0123456789abcdef" for c in source):
        raise SystemExit("Invalid source identity")
    git("merge-base", "--is-ancestor", source, commit)
    git("diff", "--exit-code", source, commit, "--", "apps", "crates", "Cargo.toml", "Cargo.lock",
        "rust-toolchain.toml", "sdk", "schemas", "scripts/distribution", "tests")
    native = manifest["source"]
    if len(native) != 40 or any(c not in "0123456789abcdef" for c in native):
        raise SystemExit("Invalid package source identity")
    git("merge-base", "--is-ancestor", native, source)
    delta = git("diff", "--name-only", native, source, "--", "apps", "crates", "Cargo.toml", "Cargo.lock",
                "rust-toolchain.toml", "sdk", "schemas", "scripts/distribution", "tests")
    if delta.decode().splitlines() != ["apps/web/offline-worker.js", "apps/web/src/offline.ts",
                                      "apps/web/tests/distribution.mjs"]:
        raise SystemExit("Unexpected difference between packaged product and corrected web build")
    print(f"{commit} verified {len(files)} files. Packaged source {native} and web source {source}.")


if __name__ == "__main__":
    main()
