"""Replay the historical frontend and backend, with an isolated test-only stdio adapter."""
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[4]
SOURCE = "7ee67b97700c20831b0e92ecb8d55f0ba258443f"
PAGES = "b2b158b5cd18fad39a9e5397f6a701ba45601ee3"
MODULE = Path("apps/desktop/src/updater/tests/browser_bridge.rs")


def unpack(revision, paths, destination):
    content = subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "archive", revision, "--", *paths], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(content)) as archive:
        archive.extractall(destination, filter="data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--review-asset", type=Path, help="Optional real 0.9.1 NSIS review installer")
    args = parser.parse_args()
    env = os.environ.copy()
    env.setdefault("CARGO_TARGET_DIR", str(ROOT / "target"))
    if args.review_asset:
        env["DARS_BROWSER_REVIEW_ASSET"] = str(args.review_asset.resolve(strict=True))
    work = ROOT / "artifacts/objective-07/revision-01"
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="baseline-", dir=work) as directory:
        tmp = Path(directory)
        unpack(SOURCE, ["apps/desktop", "Cargo.toml", "Cargo.lock", "crates", "tests",
                        "rust-toolchain.toml", "schemas", "LICENSE"], tmp)
        unpack(PAGES, ["candidate"], tmp)
        # Tauri invocation is replaced only in the ignored test module. The 0.9.0
        # manager predates permits. Its actual handle(), policy and transport stay intact.
        adapter = (ROOT / MODULE).read_text(encoding="utf-8")
        old = ".dispatch(&ctx, action, offline, permit)"
        assert adapter.count(old) == 1
        adapter = adapter.replace(old, ".handle(&ctx, action, offline)")
        adapter = adapter.replace('let permit = command["permit"].as_u64();', '')
        (tmp / MODULE).parent.mkdir(parents=True, exist_ok=True)
        (tmp / MODULE).write_text(adapter, encoding="utf-8")
        tests = tmp / "apps/desktop/src/updater/tests.rs"
        with tests.open("a", encoding="utf-8") as stream:
            stream.write("\nmod browser_bridge;\n")
        output = subprocess.check_output(
            ["cargo", "test", "--locked", "-p", "dars-desktop", "--lib", "--no-run",
             "--message-format=json"], cwd=tmp, env=env, text=True, encoding="utf-8")
        builds = [json.loads(line) for line in output.splitlines()]
        binary, = [row["executable"] for row in builds if row.get("executable") and
                   row["target"]["name"] == "dars_desktop" and row["profile"]["test"]]
        subprocess.run(["node", "apps/web/tests/updater-browser.mjs", "before",
                        str(tmp / "candidate"), binary, str(args.receipt.resolve())],
                       cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
