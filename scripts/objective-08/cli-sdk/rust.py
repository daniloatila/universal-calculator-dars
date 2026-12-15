"""Exercise the packaged Rust SDK as an external, offline path dependency."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib

if not __debug__:
    raise RuntimeError("Python assertions are required")
source = Path(__file__).resolve().parent
root = source.parents[2]
work = root / "artifacts/objective-08/sdk"
vectors = (work / "vectors.json").read_bytes()
commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
out = Path(sys.argv[1])
packages = {}
sources = {}
with tempfile.TemporaryDirectory(dir=work, prefix="rust-") as temp:
    consumer = Path(temp)
    dependencies = []
    for package in ("dars-core", "dars-universal"):
        name = package + "-1.0.0"
        archive = root / "target/package" / (name + ".crate")
        with tarfile.open(archive) as files:
            entries = files.getmembers()
            assert len({member.name.casefold() for member in entries}) == len(entries)
            for member in entries:
                assert member.isfile() and member.name.startswith(name + "/")
                assert ".." not in Path(member.name).parts and "\\" not in member.name and ":" not in member.name
            vcs = json.load(files.extractfile(name + "/.cargo_vcs_info.json"))
            assert vcs["git"]["sha1"] == commit and not vcs["git"].get("dirty")
            assert files.extractfile(name + "/LICENSE").read() == (root / "LICENSE").read_bytes()
            files.extractall(consumer, filter="data")
        def rust_sources(folder):
            return {path.relative_to(folder).as_posix(): sha256(path.read_bytes()).hexdigest()
                    for path in (folder / "src").rglob("*.rs")}

        packaged = rust_sources(consumer / name)
        assert packaged and packaged == rust_sources(root / "crates" / package)
        sources[package] = len(packaged)
        packages[archive.name] = sha256(archive.read_bytes()).hexdigest()
        dependencies.append(f'{package} = {{ path = "{name}" }}')
    manifest = ['[workspace]', '[package]', 'name = "dars-offline-consumer"', 'version = "0.0.0"',
                'edition = "2024"', 'publish = false', '[dependencies]', 'serde_json = "1"', *dependencies]
    (consumer / "Cargo.toml").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    (consumer / "src").mkdir()
    shutil.copyfile(source / "consumer.rs", consumer / "src/main.rs")
    shutil.copyfile(root / "Cargo.lock", consumer / "Cargo.lock")
    subprocess.run(["cargo", "metadata", "--offline", "--format-version", "1"], cwd=consumer,
                   check=True, stdout=subprocess.DEVNULL)

    def registry_entries(folder):
        packages = tomllib.loads((folder / "Cargo.lock").read_text("utf-8"))["package"]
        return {(p["name"], p["version"], p["checksum"]) for p in packages if "source" in p}

    pinned = registry_entries(consumer)
    assert pinned <= registry_entries(root)
    # Cargo archives normalize mtimes. A shared target can reuse an earlier
    # build of the same version when the consumer lives in a new directory.
    command = ["cargo", "run", "--quiet", "--locked", "--offline", "--target-dir", str(consumer / "target")]
    result = json.loads(subprocess.check_output(command, cwd=consumer, input=vectors, timeout=300))
    assert result["matched_proofs"] == 191
    result.update(commit=commit, packages=packages, vectors_sha256=sha256(vectors).hexdigest(),
                  matching_source_files=sources, fresh_target=True,
                  os=platform.system(), architecture=platform.machine(), pinned_dependencies=len(pinned),
                  rustc=subprocess.check_output(["rustc", "--version"], text=True).strip())
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("Standalone Rust consumer matched all 191 CLI proofs.")
