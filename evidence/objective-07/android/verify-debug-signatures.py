"""Identify the real development signers and preserve APK/AAB verification limits."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

RUN = int(sys.argv[1])
ROOT = Path(__file__).resolve().parents[3]
folder = ROOT / f"artifacts/objective-07/native-ci-runs/{RUN}/candidate-android"
manifest = json.loads((folder / "manifest.json").read_bytes())
apk, = folder.glob("*.apk")
aab, = folder.glob("*.aab")
for package in (apk, aab):
    expected = next(row for row in manifest["files"] if row["name"] == package.name)
    with package.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == expected["sha256"]

classpath = os.environ.get("DARS_APKSIGNER_CLASSPATH")
tool = ["java", "-cp", classpath, "com.android.apksigner.ApkSignerTool"] if classpath else ["apksigner"]
apk_result = subprocess.check_output([*tool, "verify", "--verbose", "--print-certs", str(apk)], text=True)
fingerprint = re.search(r"Signer #1 certificate SHA-256 digest: ([a-f0-9]{64})", apk_result)[1]
assert "Verified using v2 scheme (APK Signature Scheme v2): true" in apk_result and "Number of signers: 1" in apk_result
assert "CN=Android Debug" in apk_result

english = ["-J-Duser.language=en", "-J-Duser.country=US"]
cert = subprocess.check_output(["keytool", *english, "-printcert", "-jarfile", str(aab)], text=True)
assert re.search(r"SHA256: ([A-F0-9:]+)", cert)[1].replace(":", "").lower() == fingerprint
strict = subprocess.run(["jarsigner", *english, "-verify", "-strict", str(aab)], text=True, capture_output=True)
assert strict.returncode == 4 and "jar verified, with signer errors." in strict.stdout
assert "signer certificate is self-signed" in strict.stdout
report = {"schema": 1, "run": RUN, "source": manifest["source_commit"], "environment": "review debug packages",
          "certificate_sha256_both_packages": fingerprint, "certificate_identity": "Android Debug",
          "apk": {"scheme_v2_verified": True, "signer_count": 1,
                  "key_algorithm": re.search(r"Signer #1 key algorithm: (.+)", apk_result)[1].strip(),
                  "key_size_bits": int(re.search(r"key size \(bits\): (\d+)", apk_result)[1])},
          "aab": {"jar_content_verified_with_signer_errors": True, "strict_exit": strict.returncode,
                  "untrusted_self_signed_certificate": True,
                  "timestamp_absent": "do not include a timestamp" in strict.stdout,
                  "jarfile_vs_stream_read_warnings": "JarFile and JarInputStream" in strict.stdout},
          "production_signing": False, "store_acceptance_tested": False}
Path(__file__).with_name(f"debug-signing-{RUN}.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
