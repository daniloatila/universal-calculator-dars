#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
cli="$root/scripts/distribution/node_modules/@tauri-apps/cli/tauri.js"
out="$root/artifacts/native"
mkdir -p "$out"
case "$(uname -m)" in
  arm64) simulator_target=aarch64-sim; simulator_triple=aarch64-apple-ios-sim; simulator_arch=arm64 ;;
  x86_64) simulator_target=x86_64; simulator_triple=x86_64-apple-ios; simulator_arch=x86_64 ;;
  *) echo 'No supported iOS simulator target for this host' >&2; exit 1 ;;
esac
rustup target add "$simulator_triple" aarch64-apple-ios
command -v xcodegen >/dev/null || brew install xcodegen
(
  cd apps/desktop
  node "$cli" ios init --ci --skip-targets-install
  node "$cli" icon ../web/public/dars.svg --output icons
)
# Build the independent unsigned device artifact even when a host lacks a usable simulator.
(
  cd apps/desktop
  node "$cli" ios build --ci --target aarch64 --no-sign
) || device_build=$?
if [[ ${device_build:-0} -eq 0 ]]; then
python3 - "$out" <<'PY'
from pathlib import Path
from shutil import copyfile
from sys import argv
files=list(Path('apps/desktop/gen/apple/build').glob('**/*.ipa'))
if len(files)!=1: raise RuntimeError(f"Expected one unsigned device IPA: {files}")
copyfile(files[0],Path(argv[1])/'dars-device-unsigned.ipa')
PY
fi

derived="$(mktemp -d "$RUNNER_TEMP/dars-simulator.XXXXXX")"
(
  cd apps/desktop
  # Keep Tauri's normal Rust build-phase options available to Xcode. Stopping this
  # process ends the session when this single hosted build exits.
  helper_log="$derived/tauri.log"
  node "$cli" ios build --ci --debug --target "$simulator_target" --no-sign --open >"$helper_log" 2>&1 &
  helper=$!
  trap 'kill "$helper" 2>/dev/null || true; wait "$helper" 2>/dev/null || true' EXIT
  for ((i=0; i<180; i++)); do
    if grep -Fq 'Opening Xcode' "$helper_log"; then break; fi
    if ! kill -0 "$helper" 2>/dev/null; then cat "$helper_log" >&2; exit 1; fi
    sleep 1
  done
  grep -Fq 'Opening Xcode' "$helper_log" || { cat "$helper_log" >&2; exit 1; }
  # Archives on Intel Xcode can resolve an ambiguous generic destination to
  # iphoneos. Build a simulator product directly with the simulator SDK and ABI.
  xcodebuild -workspace gen/apple/dars-desktop.xcodeproj/project.xcworkspace \
    -scheme dars-desktop_iOS -configuration debug -sdk iphonesimulator \
    -destination 'generic/platform=iOS Simulator' -derivedDataPath "$derived" \
    SUPPORTED_PLATFORMS=iphonesimulator SDKROOT=iphonesimulator ARCHS="$simulator_arch" \
    ONLY_ACTIVE_ARCH=NO CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO build
)
simulator_app="$(python3 - "$derived/Build/Products" <<'PY'
from pathlib import Path
import plistlib
import sys
apps=[]
for info in Path(sys.argv[1]).glob('*-iphonesimulator/*.app/Info.plist'):
    data=plistlib.loads(info.read_bytes())
    if data.get('CFBundleIdentifier')=='io.github.daniloatila.dars' and data.get('CFBundleSupportedPlatforms')==['iPhoneSimulator']:
        apps.append(info.parent)
if len(apps)!=1: raise RuntimeError(f"Expected one iOS simulator application: {apps}")
print(apps[0])
PY
)"
ditto -c -k --keepParent "$simulator_app" "$out/dars-simulator-app.zip"
python3 scripts/distribution/smoke.py ios "$out" "$simulator_app"
if [[ ${device_build:-0} -ne 0 ]]; then exit "$device_build"; fi
python3 scripts/distribution/package.py manifest ios-simulator-and-arm64-device "$out"
