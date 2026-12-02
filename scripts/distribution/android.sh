#!/usr/bin/env bash
set -euo pipefail
: "${ANDROID_HOME:?Android SDK required}"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export NDK_HOME="$ANDROID_HOME/ndk/30.0.16248370"
if [[ ! -f "$NDK_HOME/source.properties" ]]; then sdkmanager 'ndk;30.0.16248370'; fi
test -f "$NDK_HOME/source.properties"
ndk_bin="$NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
test -x "$ndk_bin/llvm-ranlib"
# The NDK ships unprefixed LLVM tools. openssl-src asks cc-rs for a
# target-specific ranlib independently of the linker and archiver.
export RANLIB_aarch64_linux_android="$ndk_bin/llvm-ranlib"
export RANLIB_x86_64_linux_android="$ndk_bin/llvm-ranlib"
root="$(pwd)"
cli="$root/scripts/distribution/node_modules/@tauri-apps/cli/tauri.js"
out="$root/artifacts/native"
mkdir -p "$out"
rustup target add aarch64-linux-android x86_64-linux-android
npm ci --prefix apps/web --ignore-scripts
sdkmanager 'system-images;android-35;google_apis;x86_64' 'emulator' 'platform-tools'
(
  cd apps/desktop
  node "$cli" android init --ci --skip-targets-install
  (
    cd gen/android/gradle/wrapper
    printf '%s  gradle-wrapper.jar\n' '497c8c2a7e5031f6aa847f88104aa80a93532ec32ee17bdb8d1d2f67a194a9c7' | sha256sum -c -
    grep -Fqx 'distributionUrl=https\://services.gradle.org/distributions/gradle-9.9.2-bin.zip' gradle-wrapper.properties
    printf '\ndistributionSha256Sum=971fcd7150ca4ba04852c0b2ca0d2d0ab9468e14b03473eab19528809914c76b\n' >> gradle-wrapper.properties
  )
  node "$cli" icon ../web/public/dars.svg --output icons
  node "$cli" android build --debug --ci --apk --aab --target aarch64 x86_64
)
python3 - "$out" <<'PY'
from pathlib import Path
from shutil import copyfile
from sys import argv
base=Path("apps/desktop/gen/android/app/build/outputs")
for extension in ("aab", "apk"):
    paths=list(base.glob(f"**/*.{extension}"))
    if len(paths) != 1: raise RuntimeError(f"Expected one {extension}: {paths}")
    copyfile(paths[0], Path(argv[1]) / f"dars-review-debug.{extension}")
PY
avdmanager create avd --force --name dars-review --package 'system-images;android-35;google_apis;x86_64' --device pixel <<<no
if [[ -c /dev/kvm && ! -w /dev/kvm ]]; then sudo setfacl -m "u:$(id -un):rw" /dev/kvm; fi
emulator -avd dars-review -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect > "$RUNNER_TEMP/dars-emulator.log" 2>&1 &
emulator_pid=$!
trap 'adb emu kill >/dev/null 2>&1 || kill "$emulator_pid" 2>/dev/null || true' EXIT
timeout 300 adb wait-for-device
for _ in $(seq 1 150); do
  if [[ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]]; then break; fi
  sleep 2
done
test "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1
python3 scripts/distribution/smoke.py android "$out"
python3 scripts/distribution/package.py manifest android-arm64-x86_64 "$out"
