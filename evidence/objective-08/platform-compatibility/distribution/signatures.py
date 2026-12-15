"""Inspect package publisher signatures independently from hosted SLSA provenance."""
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile

from archives import ROOT, digest, require


def authenticode(path):
    command = """$ErrorActionPreference='Stop'
$s=Get-AuthenticodeSignature -LiteralPath $env:DARS_SIGNATURE_SUBJECT
[ordered]@{status=$s.Status.ToString();type=$s.SignatureType.ToString();
signer_thumbprint=$s.SignerCertificate.Thumbprint} | ConvertTo-Json -Compress"""
    result = subprocess.check_output([shutil.which("pwsh") or "powershell.exe", "-NoProfile", "-NonInteractive",
                                      "-Command", command], env={**os.environ, "DARS_SIGNATURE_SUBJECT": str(path)})
    return {"method": "Windows Get-AuthenticodeSignature", **json.loads(result)}


def android(path):
    if path.suffix == ".apk":
        cp = os.getenv("DARS_APKSIGNER_CLASSPATH")
        bundled = ROOT / ".tooling/review-apksigner/root/usr/share/java"
        if not cp and not shutil.which("apksigner"):
            jars = [bundled / "apksigner-35.0.2.jar", bundled / "apksig-0.9.jar"]
            require(all(j.is_file() and j.stat().st_size for j in jars), "Supply Android SDK apksigner or its classpath")
            cp = os.pathsep.join(map(str, jars))
        tool = ["java", "-cp", cp, "com.android.apksigner.ApkSignerTool"] if cp else ["apksigner"]
        output = subprocess.check_output([*tool, "verify", "--verbose", "--print-certs", str(path)], text=True)
        require("CN=Android Debug" in output and "Number of signers: 1" in output
                and "Verified using v2 scheme (APK Signature Scheme v2): true" in output, "Unexpected APK signer")
        fingerprint = re.search(r"Signer #1 certificate SHA-256 digest: ([a-f0-9]{64})", output)[1]
        return {"method": "apksigner verify", "v2_verified": True, "signers": 1,
                "publisher": "Android Debug", "certificate_sha256": fingerprint, "production_identity": False}
    english = ["-J-Duser.language=en", "-J-Duser.country=US"]
    cert = subprocess.check_output(["keytool", *english, "-printcert", "-jarfile", str(path)], text=True)
    verify = subprocess.run(["jarsigner", *english, "-verify", "-strict", str(path)], text=True, capture_output=True)
    require("CN=Android Debug" in cert and verify.returncode == 4 and "jar verified, with signer errors." in verify.stdout
            and "signer certificate is self-signed" in verify.stdout, "Unexpected AAB signer or verification result")
    fingerprint = re.search(r"SHA256: ([A-F0-9:]+)", cert)[1].replace(":", "").lower()
    return {"method": "jarsigner -verify -strict and keytool -printcert", "verified_content": True,
            "strict_exit": verify.returncode, "trust": "self-signed", "publisher": "Android Debug",
            "certificate_sha256": fingerprint, "production_identity": False}


def apple_bundle(path):
    with zipfile.ZipFile(path) as archive:
        (plist,) = [n for n in archive.namelist() if n.endswith((".app/Info.plist", ".app/Contents/Info.plist"))
                    and "/Frameworks/" not in n]
        info = plistlib.loads(archive.read(plist))
        require(info["CFBundleShortVersionString"] == "1.0.0", "Unexpected Apple bundle version")
        root = plist.rsplit("/", 1)[0]
        exe = root + ("/MacOS/" if root.endswith("/Contents") else "/") + info["CFBundleExecutable"]
        data = archive.read(exe)
        require(data[:4] == b"\xcf\xfa\xed\xfe", "Unexpected Mach-O format")
        offset = 32
        slots = []
        has_signature = False
        for _ in range(struct.unpack_from("<I", data, 16)[0]):
            cmd, size = struct.unpack_from("<II", data, offset)
            require(size >= 8 and offset + size <= len(data), "Malformed Mach-O load command")
            if cmd == 0x1d:
                has_signature = True
                blob, length = struct.unpack_from("<II", data, offset + 8)
                magic, total, count = struct.unpack_from(">III", data, blob)
                require(magic == 0xfade0cc0 and blob + length <= len(data) and total <= length and 12 + 8*count <= total,
                        "Malformed code signature directory")
                for n in range(count):
                    kind, start = struct.unpack_from(">II", data, blob + 12 + 8*n)
                    require(start + 8 <= total, "Malformed code signature slot")
                    slot = {"slot": kind}
                    if kind == 0 or 0x1000 <= kind <= 0x1005:
                        flags = struct.unpack_from(">I", data, blob + start + 12)[0]
                        slot["ad_hoc"] = bool(flags & 2)
                    slots.append(slot)
            offset += size
        return {"method": "Archive, bundle Info.plist and Mach-O LC_CODE_SIGNATURE inspection",
                "native_signature_command": has_signature, "signature_slots": slots,
                "cms_slot_present": any(s["slot"] == 0x10000 for s in slots),
                "embedded_mobileprovision": root + "/embedded.mobileprovision" in archive.namelist(),
                "developer_identity_verified": False, "notarization_verified": False,
                "scope": "Bundle structure; production certificate trust, store acceptance and physical-device trust require separate checks."}


def linux_package(path):
    with path.open("rb") as stream:
        if path.suffix == ".deb":
            require(stream.read(8) == b"!<arch>\n", "Unexpected DEB envelope")
            members = []
            while header := stream.read(60):
                require(len(header) == 60 and header[58:] == b"`\n", "Malformed ar member")
                members.append(header[:16].decode("ascii").strip().rstrip("/"))
                size = int(header[48:58])
                stream.seek(size + size % 2, 1)
            return {"method": "Debian ar envelope", "embedded_gpg_members": [n for n in members if n.startswith("_gpg")],
                    "repository_release_signature_verified": False}
        if path.suffix == ".rpm":
            require(stream.read(4) == b"\xed\xab\xee\xdb", "Unexpected RPM lead")
            stream.seek(96)
            require(stream.read(8) == b"\x8e\xad\xe8\x01\x00\x00\x00\x00", "Unexpected RPM signature header")
            count, _ = struct.unpack(">II", stream.read(8))
            require(count <= 65536, "Invalid RPM signature index")
            tags = [struct.unpack(">IIII", stream.read(16))[0] for _ in range(count)]
            known = {267: "DSA", 268: "RSA", 1002: "PGP", 1005: "GPG", 278: "OPENPGP"}
            return {"method": "RPM signature header tags", "observed_tags": sorted(tags),
                    "openpgp_tags": [known[t] for t in tags if t in known], "publisher_trust_verified": False,
                    "format_reference": "https://rpm.org/docs/6.0.x/manual/format_v4.html"}
        require(stream.read(6) == b"\x7fELF\x02\x01", "Unexpected AppImage ELF format")
        stream.seek(40)
        offset, = struct.unpack("<Q", stream.read(8))
        stream.seek(58)
        width, count, names = struct.unpack("<HHH", stream.read(6))
        require(width >= 64 and names < count, "Invalid AppImage ELF sections")
        stream.seek(offset + names * width + 24)
        base, length = struct.unpack("<QQ", stream.read(16))
        require(length < 8*1024**2, "Unexpected strings table")
        stream.seek(base)
        strings = stream.read(length)
        slots = {}
        for index in range(count):
            stream.seek(offset + index * width)
            at, = struct.unpack("<I", stream.read(4))
            require(at < len(strings), "Invalid section name")
            name = strings[at:].split(b"\0", 1)[0]
            if name in (b".sha256_sig", b".sig_key"):
                stream.seek(offset + index * width + 24)
                start, size = struct.unpack("<QQ", stream.read(16))
                require(size < 8*1024**2, "Unexpected embedded AppImage signing block")
                stream.seek(start)
                slots[name.decode()] = {"size": size, "nonzero_bytes": any(stream.read(size))}
        return {"method": "ELF AppImage OpenPGP sections", "slots": slots, "publisher_trust_verified": False}


def inspect(path, target):
    if target.endswith("windows-msvc"):
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                name = "dars-desktop.exe"
                exe = Path(tmp) / name
                with archive.open(name) as src, exe.open("xb") as out:
                    shutil.copyfileobj(src, out)
                return {**authenticode(exe), "member": name, "member_sha256": digest(exe)}
        return authenticode(path)
    if target == "android":
        return android(path)
    if target == "ios-ipados" or target.endswith("apple-darwin") and path.suffix == ".zip":
        return apple_bundle(path)
    if target.endswith("apple-darwin"):
        return {"format": "DMG", "developer_id_verified": False, "notarization_verified": False,
                "scope": "Hosted mount and app launch have separate evidence. Developer ID and notarization require a production identity and a Gatekeeper assessment."}
    if target.endswith("linux-gnu"):
        return linux_package(path)
    require(target == "frontend", "Unexpected signing target")
    return {"format": "static frontend tarball", "native_publisher_signature": "not applicable"}
