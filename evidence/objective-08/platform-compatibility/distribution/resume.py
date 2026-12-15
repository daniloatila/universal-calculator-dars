"""Compare the retained Intel simulator incident with launch and resume observations."""
import argparse
import json
import os
import re
import shutil
import subprocess

from archives import PREVIOUS, PUBLIC, ROOT, digest, require, save
from replays import compare_inputs

LABELS = {"standard", "result", "expression", "decimal", "calculate", "history"}
RETURNS = [3, 1, 8]
SAMPLE = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$bitmap=[System.Drawing.Bitmap]::new($env:DARS_CHECK_FRAME)
try {
  $colors=@{}
  for($y=0; $y -lt 48; $y++) {
    for($x=0; $x -lt 48; $x++) {
      $pixel=$bitmap.GetPixel([int]($bitmap.Width*(0.1+($x+0.5)/60)),[int]($bitmap.Height*(0.1+($y+0.5)/60)))
      $rgb=$pixel.ToArgb() -band 0xffffff
      $colors[$rgb]++
    }
  }
  [ordered]@{width=$bitmap.Width; height=$bitmap.Height; samples=2304; distinct_rgb=$colors.Count;
    most_frequent_count=[int]($colors.Values | Measure-Object -Maximum).Maximum} | ConvertTo-Json -Compress
} finally { $bitmap.Dispose() }
"""


def read(path):
    return json.loads(path.read_bytes())


def pixels(path, expected):
    require(digest(path) == expected, "Retained simulator frame hash changed")
    cmd = [shutil.which("pwsh") or "powershell.exe", "-NoProfile", "-NonInteractive", "-Command", SAMPLE]
    sample = json.loads(subprocess.check_output(cmd, env={**os.environ, "DARS_CHECK_FRAME": str(path)}))
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": expected, **sample}


def trial_summary(device, retained):
    trials = device.get("resume_trials", [])
    summary = []
    require([t["background_s"] for t in trials] == RETURNS[:len(trials)], "Unexpected background schedule")
    for trial in trials:
        frames = trial["frames"]
        elapsed = 0
        for frame in frames:
            require(frame["elapsed_s"] > elapsed and set(frame["labels"]) <= LABELS
                    and re.fullmatch("[0-9a-f]{64}", frame["sha256"]), "Invalid OCR frame log")
            elapsed = frame["elapsed_s"]
        summary.append({"background_s": trial["background_s"], "frames_observed": len(frames),
                        "frames_below_two_labels": sum(len(set(f["labels"])) < 2 for f in frames),
                        "last_labels": frames[-1]["labels"] if frames else [],
                        "last_elapsed_s": elapsed})
    if trials and trials[-1]["frames"] and retained:
        last = trials[-1]["frames"][-1]
        require(last["sha256"] == retained["sha256"] and last["labels"] == device["rendered_labels"],
                "Last retained frame differs from the OCR observation")
    return summary


def examine(devices, frames, job, processor, stage, source, outcome):
    rows = []
    if outcome == "success" and (devices or stage == "candidate-initial"):
        require(sorted(d["device"].split(" ", 1)[0] for d in devices) == ["iPad", "iPhone"],
                "Expected independent iPhone and iPad observations")
    for device in devices:
        family = device["device"].split(" ", 1)[0]
        require(family in {"iPhone", "iPad"} and device["kind"] == "simulator", "Unknown Apple device type")
        name = family + "-simulator.png"
        frame = pixels(*frames[name]) if name in frames else None
        trials = trial_summary(device, frame)
        passed = sum(len(set(t["last_labels"])) >= 2 for t in trials)
        if outcome == "success" and not stage.startswith("legacy"):
            require(device.get("same_process_after_background") and frame and frame["distinct_rgb"] > 1
                    and {"install", "launch", "return-to-foreground", "terminate", "uninstall"} <= set(device["checks"])
                    and passed == len(RETURNS), "Incomplete foreground verification on a successful job")
        rows.append({"stage": stage, "source": source, "job": job, "conclusion": outcome, "processor": processor,
                     "device": device["device"], "runtime": device["runtime"],
                     "same_process": device.get("same_process_after_background"),
                     "labels_at_end": device.get("rendered_labels", []),
                     "trials": trials, "confirmed_returns": passed if trials else None, "last_frame": frame})
    return rows


def history():
    start = PREVIOUS / "ios-ipados/intel-supplement"
    original = read(start / "initial.json")
    replay = PREVIOUS / "distribution/replays/49317655121/ios-ipados"
    retried = read(replay / "observation.json")
    source = retried["source"]
    for target, record in original["archives"].items():
        require(source["source"] == record["source"] and int(source["run"]) == record["run"]
                and source["artifacts"][target] == {"id": record["artifact_id"], "digest": record["archive_sha256"]},
                "Historical replay used different archives")
    sim, = [p for p in original["archives"]["ios-ipados"]["packages"] if p["name"].endswith(".zip")]
    require(all(sim[key] == source["simulator_package"][key] for key in ("name", "sha256", "bytes"))
            and source["frontend_tar_sha256"] == original["archives"]["frontend"]["packages"][0]["sha256"],
            "Historical replay used different simulator or web bytes")
    rows = examine(original["devices"], {name: (start / name, sha) for name, sha in original["screenshots"].items()},
                   original["job"], "x86_64", "legacy-initial", source["source"], original["conclusion"])
    rows += examine(retried["observations"]["smoke.json"]["devices"],
                    {name: (replay / name, sha) for name, sha in retried["captures"].items()},
                    retried["job"], "x86_64", "legacy-replay", source["source"], retried["conclusion"])
    return rows


def current(base, source):
    manifest = read(base / "artifact-manifest.json")
    records = {r["target"]: r for r in manifest["artifacts"]}
    apple = records["ios-ipados"]
    native = read(base / apple["receipt"])
    require(apple["source"] == native["commit"] == manifest["source_commit"] == source, "Wrong source")
    arch = native["inspected_binary_headers"]["simulator"]["architecture"]
    paths = {p["path"].split("/")[-1]: (base / p["path"], p["sha256"]) for p in native["captures"]}
    rows = examine(native["smoke"].get("smoke.json", {}).get("devices", []), paths,
                   native["job"], arch, "candidate-initial", source, native["conclusion"])
    for replay in apple.get("runtime_replays", []):
        path = base / replay["receipt"]
        record = read(path)
        require(record["harness_commit"] == source, "Wrong replay source")
        compare_inputs("ios-ipados", record["source"], records)
        paths = {name: (path.with_name(name), checksum) for name, checksum in record["captures"].items()}
        rows += examine(record["observations"].get("smoke.json", {}).get("devices", []), paths,
                        record["job"], arch, "candidate-replay", source, record["conclusion"])
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    previous = history()
    candidate = current(PUBLIC, args.source) + current(PUBLIC / "intel", args.source)
    save(PUBLIC / "apple-resume.json", {
        "source": args.source, "historical": previous, "candidate": candidate,
        "measurement": "48 by 48 RGB samples across the center 80 percent of each retained simulator frame.",
        "scope": "Only the last frame is retained for each device in a run. Earlier frames have Vision text labels, "
                 "timings and hashes. A process ID or a non-uniform image alone cannot establish responsiveness.",
        "physical_devices": False, "cause_of_historical_incident": "undetermined"})
    for row in previous + candidate:
        print(row["stage"], row["processor"], row["device"], row["confirmed_returns"],
              row["labels_at_end"], (row["last_frame"] or {}).get("distinct_rgb"))
