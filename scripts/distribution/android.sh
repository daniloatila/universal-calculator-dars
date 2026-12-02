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
(
  cd apps/desktop
  node "$cli" android init --ci --skip-targets-install
  activity=gen/android/app/src/main/java/io/github/daniloatila/dars/MainActivity.kt
  grep -Fxq 'package io.github.daniloatila.dars' "$activity"
  cp mobile/android/MainActivity.kt "$activity"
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
(cd "$out" && sha256sum *.aab *.apk > SHA256SUMS)
