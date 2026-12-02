#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
cli="$root/scripts/distribution/node_modules/@tauri-apps/cli/tauri.js"
out="$root/artifacts/native"
mkdir -p "$out"
rustup target add aarch64-apple-ios-sim aarch64-apple-ios
command -v xcodegen >/dev/null || brew install xcodegen
(
  cd apps/desktop
  node "$cli" ios init --ci --skip-targets-install
  node "$cli" icon ../web/public/dars.svg --output icons
  node "$cli" ios build --ci --debug --target aarch64-sim --no-sign
)
app="$(python3 - <<'PY'
from pathlib import Path
import plistlib
root=Path('apps/desktop/gen/apple/build')
apps=[]
for info in root.glob('**/*.app/Info.plist'):
    data=plistlib.loads(info.read_bytes())
    if data.get('CFBundleIdentifier')=='io.github.daniloatila.dars' and 'iPhoneSimulator' in data.get('CFBundleSupportedPlatforms', []):
        apps.append(info.parent)
if len(apps)!=1: raise RuntimeError(f"Expected one iOS simulator application: {apps}")
print(apps[0])
PY
)"
ditto -c -k --keepParent "$app" "$out/dars-simulator-app.zip"
python3 scripts/distribution/smoke.py ios "$out" "$app"
(
  cd apps/desktop
  node "$cli" ios build --ci --target aarch64 --no-sign
)
python3 - "$out" <<'PY'
from pathlib import Path
from shutil import copyfile
from sys import argv
files=list(Path('apps/desktop/gen/apple/build').glob('**/*.ipa'))
if len(files)!=1: raise RuntimeError(f"Expected one unsigned device IPA: {files}")
copyfile(files[0],Path(argv[1])/'dars-device-unsigned.ipa')
PY
python3 scripts/distribution/package.py manifest ios-arm64-simulator-and-device "$out"
