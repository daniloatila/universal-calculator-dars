"""Inspect the exact Apple mobile package's profile, load commands and signature directory flags."""
import hashlib
import json
from pathlib import Path
import plistlib
import struct
import sys
import zipfile

root = Path(__file__).resolve().parents[3]
run = int(sys.argv[1])
folder = root / f"artifacts/objective-07/native-ci-runs/{run}/candidate-ios-ipados"
manifest = json.loads((folder / "manifest.json").read_bytes())
report = {"run": run, "source": manifest["source_commit"], "packages": [],
          "scope": "Archive and Mach-O signature structure; physical device trust and installation require separate tests."}
for path in sorted([*folder.glob("*.ipa"), *folder.glob("*.zip")]):
    item, = [f for f in manifest["files"] if f["name"] == path.name]
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != item["sha256"]:
            raise ValueError("Apple package digest differs from the verified manifest")
    with zipfile.ZipFile(path) as archive:
        app, = [n for n in archive.namelist() if n.endswith(".app/Info.plist") and "/Frameworks/" not in n]
        info = plistlib.loads(archive.read(app))
        directory = app.rsplit("/", 1)[0]
        executable = archive.read(directory + "/" + info["CFBundleExecutable"])
        if executable[:4] != b"\xcf\xfa\xed\xfe" or info["CFBundleIdentifier"] != "io.github.daniloatila.dars":
            raise ValueError("Expected the single-architecture DARS Mach-O executable")
        offset = 32
        commands = struct.unpack_from("<I", executable, 16)[0]
        slots = []
        has_signature = False
        for _ in range(commands):
            tag, size = struct.unpack_from("<II", executable, offset)
            if size < 8 or offset + size > len(executable):
                raise ValueError("Invalid Mach-O load command")
            if tag == 0x1D:
                has_signature = True
                blob, length = struct.unpack_from("<II", executable, offset + 8)
                magic, total, count = struct.unpack_from(">III", executable, blob)
                if magic != 0xFADE0CC0 or total > length or blob + total > len(executable):
                    raise ValueError("Invalid Apple signature superblob")
                for i in range(count):
                    kind, entry = struct.unpack_from(">II", executable, blob + 12 + i * 8)
                    slot = {"slot": kind}
                    if kind == 0 or 0x1000 <= kind <= 0x1005:
                        flags = struct.unpack_from(">I", executable, blob + entry + 12)[0]
                        slot.update(code_directory_flags=hex(flags), ad_hoc=bool(flags & 0x2))
                    slots.append(slot)
            offset += size
        report["packages"].append({"name": path.name, "sha256": item["sha256"],
            "bundle_identifier": info["CFBundleIdentifier"], "version": info["CFBundleShortVersionString"],
            "minimum_os_version": info["MinimumOSVersion"], "device_families": info["UIDeviceFamily"],
            "system_usage_descriptions": sorted(k for k in info if k.endswith("UsageDescription")),
            "app_transport_security_override_present": "NSAppTransportSecurity" in info,
            "exported_document_types": info.get("CFBundleDocumentTypes", []),
            "file_sharing_enabled": info.get("UIFileSharingEnabled", False),
            "platforms": info["CFBundleSupportedPlatforms"], "embedded_mobileprovision":
                directory + "/embedded.mobileprovision" in archive.namelist(), "bundle_code_resources":
                directory + "/_CodeSignature/CodeResources" in archive.namelist(),
            "lc_code_signature": has_signature, "signature_slots": slots})
if len(report["packages"]) != 2:
    raise ValueError("Expected simulator archive and device IPA")
Path(__file__).with_name(f"signing-structure-{run}.json").write_text(
    json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
