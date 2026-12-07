"""Measure both review packages and their native debug sections from a retained Android artifact."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
RUN = int(sys.argv[1])
directory = ROOT / f"artifacts/objective-07/native-ci-runs/{RUN}/candidate-android"
manifest = json.loads((directory / "manifest.json").read_bytes())
if int(manifest["github_run"]) != RUN:
    raise ValueError("Unexpected mobile build receipt")


def native_sections(stream):
    header = stream.read(64)
    if header[:6] != b"\x7fELF\x02\x01":
        raise ValueError("Expected a 64-bit little-endian ELF")
    table_offset = struct.unpack_from("<Q", header, 40)[0]
    entry_size, entries, names_index = struct.unpack_from("<HHH", header, 58)
    if entry_size != 64 or not 0 <= names_index < entries <= 4096:
        raise ValueError("Invalid ELF section headers")
    stream.seek(table_offset)
    headers = [struct.unpack("<IIQQQQIIQQ", stream.read(entry_size)) for _ in range(entries)]
    names_table = headers[names_index]
    stream.seek(names_table[4])
    names = stream.read(names_table[5])
    return {names[s[0]:].split(b"\0", 1)[0].decode("ascii"): s[5] for s in headers}


report = {"run": RUN, "source": manifest["source_commit"], "profile": "debug", "packages": []}
for item in manifest["files"]:
    path = directory / item["name"]
    if path.suffix not in (".apk", ".aab"):
        continue
    if path.parent != directory or path.is_symlink() or not path.is_file():
        raise ValueError("Unexpected Android package path")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]:
            raise ValueError("Package checksum mismatch")
    package = {**item, "libraries": []}
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.endswith("/libdars_desktop.so"):
                continue
            with archive.open(member) as stream:
                sizes = native_sections(stream)
            package["libraries"].append({"abi": member.filename.split("/")[-2], "elf_bytes": member.file_size,
                "bytes_in_zip": member.compress_size, "debug_section_bytes": sum(size for name, size in sizes.items()
                                                                                 if name.startswith(".debug_"))})
    if {lib["abi"] for lib in package["libraries"]} != {"arm64-v8a", "x86_64"}:
        raise ValueError("Expected two native ABIs in the debug review package")
    report["packages"].append(package)
if len(report["packages"]) != 2:
    raise RuntimeError("Expected one debug APK and one debug AAB")
path = Path(__file__).with_name(f"debug-payload-{RUN}.json")
path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
