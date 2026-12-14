"""Verify the separately archived Intel observations and captured frames offline."""
import json
import subprocess

from archives import PUBLIC, ROOT, digest, require
from replays import compare_inputs


def read(path):
    return json.loads(path.read_bytes())


def verify_frames(folder, frames):
    require(set(frames) == {p.name for p in folder.glob("*.png")}, "Unexpected Intel frame inventory")
    for name, checksum in frames.items():
        require(digest(folder / name) == checksum, name)


def main():
    original = PUBLIC / "ios-ipados/intel-supplement"
    replay = PUBLIC / "distribution/replays/49317655121/ios-ipados"
    first, second = read(original / "initial.json"), read(replay / "observation.json")
    require(first["conclusion"] == "failure" and second["conclusion"] == "success", "Missing attempt")
    compare_inputs("ios-ipados", second["source"], first["archives"])
    verify_frames(original, first["screenshots"])
    verify_frames(replay, second["captures"])
    require(second["source"]["binary_headers"]["architecture"] == "x86_64", "Wrong simulator architecture")
    require(second["source"]["source"] == read(PUBLIC / "source-identity.json")["verification_commit"],
            "Unexpected Intel source")
    require(second["harness_commit"] == read(PUBLIC / "first-evidence-ci.json")["source"],
            "Unexpected rehearsal commit")
    subprocess.run(["git", "diff", "--quiet", second["source"]["source"], second["harness_commit"],
                    "--", "apps", "crates", "scripts", ".github", "Cargo.toml", "Cargo.lock", "sdk"],
                   cwd=ROOT, check=True)
    before = {d["device"]: d for d in first["devices"]}
    results = second["observations"]
    after = {d["device"]: d for d in results["smoke.json"]["devices"]}
    require(set(before) == set(after) == {"iPhone SE (3rd generation)", "iPad (10th generation)"}, "Device pair")
    require(not before["iPhone SE (3rd generation)"]["rendered_labels"], "Initial observation")
    for device, row in after.items():
        require(row["runtime"] == before[device]["runtime"] and row["same_process_after_background"]
                and len(row["rendered_labels"]) >= 2, device)
    for name in ("iPhone", "iPad"):
        require(first["safari"][name]["status"] == "unavailable", "Initial Safari session")
        safari = results[f"safari-{name}.json"]
        require(safari["status"] == "passed" and safari["rendered_result"] == "42", name)
        for surface in ("native", "safari"):
            touch = results[f"xcui-{name}.json"]["surfaces"][surface]
            require(touch["status"] == "passed" and touch["keypad_readback"] == ["6", "6*", "6*7"]
                    and touch["accessibility_result"] == "42" and touch["screenshot"] in second["captures"],
                    name + " " + surface)
    print("Identical archives, verified captures and four passing Intel simulator touch checks.")


if __name__ == "__main__":
    main()
