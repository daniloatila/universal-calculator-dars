"""Compare the actual Git blobs of the package source and the verification checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def compare(source, revision):
    changed = git("diff", "--name-only", source, revision).decode().splitlines()
    assert changed == ["evidence/objective-07/revision-01/sbom/components.cdx.json"], changed
    scope = ["apps","crates","Cargo.toml","Cargo.lock","rust-toolchain.toml","schemas","sdk","scripts",".github"]
    def tree(sha):
        return [entry for entry in git("ls-tree","-r","-z",sha,"--",*scope).split(b"\0")
                if entry]
    old, new = tree(source), tree(revision)
    assert old == new and len(old) > 300
    return {"package_source":source,"verification_commit":revision,"difference":changed,"scoped_paths":scope,
            "identical_git_entries":len(old),"identical_tree_entries_sha256":hashlib.sha256(b"\0".join(old)).hexdigest(),
            "method":"Only the generated dependency inventory differs between the package and verification commits. Both use the same Serde 1.0.230 lockfile. The digest covers the scoped Git paths, object types, modes and blob IDs.",
            "limits":"Package and runtime measurements retain their original archive, byte hash and source. Separate builds can produce different bytes."}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_source")
    parser.add_argument("verification_commit")
    args=parser.parse_args()
    result=compare(args.package_source,args.verification_commit)
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
