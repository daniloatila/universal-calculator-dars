"""Read package headers without installing or executing the payloads."""
import json
from pathlib import Path
import plistlib
import struct
import sys
import zipfile

TARGET, FOLDER = sys.argv[1], Path(sys.argv[2])
X86 = "x86_64"
ARM = "aarch64"


def cpu(blob, form):
    if form == "elf" and blob[:4] == b"\x7fELF" and blob[4:6] == b"\x02\x01":
        return {62:X86,183:ARM}[struct.unpack_from("<H",blob,18)[0]]
    if form == "pe" and blob[:2] == b"MZ":
        header = struct.unpack_from("<I",blob,60)[0]
        if blob[header:header+4] == b"PE\0\0":
            return {0x8664:X86,0xaa64:ARM}[struct.unpack_from("<H",blob,header+4)[0]]
    if form == "macho" and blob[:4] == b"\xcf\xfa\xed\xfe":
        return {0x01000007:X86,0x0100000c:ARM}[struct.unpack_from("<I",blob,4)[0]]
    raise ValueError(f"Unexpected {form} header")


def one(values):
    items = list(values)
    if len(items) != 1:
        raise ValueError(f"Expected one matching member, got {len(items)}")
    return items[0]


def apple(path, platform):
    with zipfile.ZipFile(path) as archive:
        info_path=one(s for s in archive.namelist() if s.endswith(".app/Contents/Info.plist")
                      or (s.endswith(".app/Info.plist") and "/Frameworks/" not in s))
        info=plistlib.loads(archive.read(info_path))
        if info.get("CFBundleIdentifier") != "io.github.daniloatila.dars":
            raise ValueError("Unexpected Apple identifier")
        prefix=info_path.rsplit("/",1)[0]
        binary=prefix+("/MacOS/" if platform=="macOS" else "/")+info["CFBundleExecutable"]
        with archive.open(binary) as f: architecture=cpu(f.read(1024),"macho")
        return {"architecture":architecture,"identifier":info["CFBundleIdentifier"],
                "version":info["CFBundleShortVersionString"],"platforms":info.get("CFBundleSupportedPlatforms"),
                "deployment_floor":info.get("LSMinimumSystemVersion") or info.get("MinimumOSVersion")}


facts = {}
if "windows" in TARGET:
    with zipfile.ZipFile(one(FOLDER.glob("dars-portable-*.zip"))) as archive:
        with archive.open("dars-desktop.exe") as f: architecture=cpu(f.read(8192),"pe")
        facts["portable_pe"]={"architecture":architecture,"contains_license":"LICENSE" in archive.namelist()}
    assert architecture==TARGET.split("-")[0]
elif "linux" in TARGET:
    with one(FOLDER.glob("*.AppImage")).open("rb") as f: architecture=cpu(f.read(256),"elf")
    facts["appimage_launcher"]={"architecture":architecture}
    assert architecture==TARGET.split("-")[0]
elif "darwin" in TARGET:
    facts["app_bundle"]=apple(one(FOLDER.glob("dars-app-*.zip")),"macOS")
    assert facts["app_bundle"]["architecture"]==TARGET.split("-")[0]
elif TARGET.startswith("android"):
    for extension in ("apk","aab"):
        with zipfile.ZipFile(one(FOLDER.glob("*."+extension))) as archive:
            libs=[s for s in archive.namelist() if s.endswith("/libdars_desktop.so")]
            records={}
            for name in libs:
                with archive.open(name) as f: records[name.split("/")[-2]]=cpu(f.read(256),"elf")
            if records!={"arm64-v8a":ARM,"x86_64":X86}:
                raise ValueError(f"Unexpected Android ABIs: {records}")
            facts[extension]={"abis":records}
elif TARGET.startswith("ios"):
    for pattern,platform,label in (("*.zip","iPhoneSimulator","simulator"),("*.ipa","iPhoneOS","device")):
        candidates=list(FOLDER.glob(pattern))
        if not candidates: continue
        info=apple(one(candidates),label)
        allowed = {X86, ARM} if label == "simulator" else {ARM}
        if info["platforms"] != [platform] or info["architecture"] not in allowed:
            raise ValueError("Unexpected iOS platform or ABI")
        facts[label]=info
else:
    raise ValueError("Unknown distribution target")
if not facts:
    raise ValueError("No inspectable binary was found")
print(json.dumps(facts,indent=2))
