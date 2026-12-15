"""Inspect signed-subject AppImage and DEB members in memory without executing either package."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tarfile

from archives import CACHE, PUBLIC, digest, require, save


def elf(data, machine):
    require(data.startswith(b"\x7fELF\x02\x01") and struct.unpack_from("<H", data, 18)[0] == machine,
            "Expected the declared 64-bit ELF architecture")
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def deb_member(deb, machine):
    with deb.open("rb") as stream:
        require(stream.read(8) == b"!<arch>\n", "Not an ar container")
        while header := stream.read(60):
            require(len(header) == 60 and header[58:] == b"`\n", "Invalid ar member")
            size = int(header[48:58])
            require(0 < size <= deb.stat().st_size, "Invalid member length")
            body = stream.read(size)
            stream.read(size % 2)
            if header[:16].strip().rstrip(b"/") == b"data.tar.gz":
                with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as tar:
                    item, = [f for f in tar if f.isfile() and f.name.removeprefix("./") == "usr/bin/dars-desktop"]
                    require(item.size < 128 * 1024**2, "Unexpected DEB payload")
                    return elf(tar.extractfile(item).read(), machine)
    raise ValueError("Missing DEB runtime")


def inspect(row, command):
    target = row["target"]
    machine = {"aarch64-unknown-linux-gnu": 183, "x86_64-unknown-linux-gnu": 62}[target]
    folder = CACHE / str(row["run"]) / str(row["artifact_id"])
    packages = {}
    for item in row["packages"]:
        path = folder / item["name"]
        require(path.name == item["name"] and path.stat().st_size == item["bytes"]
                and digest(path) == item["sha256"], "Runtime package changed after collection")
        packages[path.suffix] = {"name": path.name, "bytes": item["bytes"], "sha256": item["sha256"],
                                 "below_30_decimal_MB": item["bytes"] < 30_000_000}
    image = folder / packages[".AppImage"]["name"]
    lines = subprocess.check_output([command, "l", "-slt", "-sccUTF-8", "-tSquashFS", str(image)])
    header, files = lines.decode("utf-8").replace("\r", "").split("----------\n", 1)
    fields = dict(line.split(" = ", 1) for line in header.splitlines() if " = " in line)
    version = re.search(r"7-Zip (\d+\.\d+)", header)[1]
    require(fields["Type"] == "SquashFS" and int(fields["Offset"]) + int(fields["Physical Size"]) == image.stat().st_size,
            "AppImage envelope and SquashFS size do not reconcile")
    entries = {}
    for section in files.strip().split("\n\n"):
        file = dict(line.split(" = ", 1) for line in section.splitlines() if " = " in line)
        if file.get("Mode", "").startswith("-"):
            name = file["Path"].replace("\\", "/")
            require(name not in entries, "Duplicate SquashFS regular file")
            entries[name] = {"bytes": int(file["Size"]), "packed_bytes_reported": int(file["Packed Size"])}
    binary = "usr/bin/dars-desktop"
    require(entries[binary]["bytes"] < 128 * 1024**2, "Unexpected AppImage payload")
    body = subprocess.check_output([command, "e", "-so", "-tSquashFS", str(image), binary])
    require(len(body) == entries[binary]["bytes"], "Wrong AppImage binary size")
    runtime = {}
    for prefix in ("libwebkit2gtk-", "libjavascriptcoregtk-", "libicudata.so.", "libgtk-3.so."):
        name, = [path for path in entries if path.startswith("usr/lib/" + prefix)]
        runtime[name] = entries[name]
    app = {**elf(body, machine), **entries[binary]}
    deb = deb_member(folder / packages[".deb"]["name"], machine)
    return {"target": target, "job": row["job"], "artifact_id": row["artifact_id"], "packages": packages,
            "tool": "7-Zip " + version, "filesystem": fields["File System"], "compression": fields["Method"],
            "block_size": int(fields["Cluster Size"]), "storage": fields["Characteristics"],
            "prefix_bytes": int(fields["Offset"]), "filesystem_bytes": int(fields["Physical Size"]),
            "regular_file_paths": len(entries), "appimage_dars": app, "deb_dars": deb,
            "matching_dars_bytes": app["sha256"] == deb["sha256"], "selected_runtime_members": runtime}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--seven-zip", default=shutil.which("7z") or
                        str(Path(os.getenv("ProgramFiles", ".")) / "7-Zip/7z.exe"))
    args = parser.parse_args()
    manifest = json.loads((PUBLIC / "artifact-manifest.json").read_bytes())
    require(manifest["source_commit"] == args.source, "Source mismatch")
    results = [inspect(row, args.seven_zip) for row in manifest["artifacts"] if row["target"].endswith("linux-gnu")]
    require(len(results) == 2, "Missing Linux package family")
    save(PUBLIC / "appimage-size.json", {"source": args.source, "threshold_decimal_bytes": 30_000_000,
         "scope": "Package bytes are the delivered sizes. SquashFS member sizes are 7-Zip observations. "
                  "Shared storage and duplicate removal prevent treating packed member sizes as an additive budget. "
                  "No files were removed or repackaged. The executable payload includes its embedded assets.",
         "targets": results})
    for result in results:
        print(result["target"], result["packages"][".AppImage"]["bytes"], result["appimage_dars"]["bytes"])
