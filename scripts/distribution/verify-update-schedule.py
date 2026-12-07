"""Exercise the built frontend and real Rust update manager on an isolated HTTP feed."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dist", type=Path, default=ROOT / "apps/web/dist")
    args = parser.parse_args()
    output = args.output.resolve()
    build = subprocess.check_output(["cargo", "test", "--locked", "-p", "dars-desktop", "--lib",
                                     "--no-run", "--message-format=json"], cwd=ROOT)
    candidates = []
    for line in build.splitlines():
        row = json.loads(line)
        if row.get("executable") and row["profile"]["test"] and Path(row["target"]["src_path"]) == ROOT / "apps/desktop/src/lib.rs":
            candidates.append(row["executable"])
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one Rust library test executable, found {len(candidates)}")
    for mode in ("after", "periodic"):
        subprocess.run(["node", ROOT / "apps/web/tests/updater-browser.mjs", mode, args.dist.resolve(),
                        candidates[0], output / (mode + ".json")], cwd=ROOT, check=True, timeout=150)


if __name__ == "__main__":
    main()
