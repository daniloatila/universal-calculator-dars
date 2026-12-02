# Installing the 0.9.0 development candidate

[Português brasileiro](pt-BR/distribution.md) · [Platform evidence](../evidence/objective-07/platform-matrix.json)

Use the artifact for your operating system, processor and installation channel. Each retained CI package has a manifest with its size, SHA-256 and checkout revision. A maintainer can verify a GitHub build attestation with `gh attestation verify FILE --repo daniloatila/universal-calculator-dars` when one was issued for the file. The [platform matrix](../evidence/objective-07/platform-matrix.json) records actual installation and execution separately.

## Windows

The NSIS `-setup.exe` installs for the current user. Close the application after exporting or saving documents, then open the installer. For unattended deployment, run the installer with `/S`; an optional absolute `/D=…` goes last, including any spaces in the unquoted directory value. The uninstall entry is available in **Settings → Apps → Installed apps**. The installed uninstaller preserves application data by default. A normal reinstall repairs application files. Windows Installer deployments can use `msiexec /i "package.msi"`, `msiexec /fa "package.msi"` and `msiexec /x "package.msi"`. An administrator may be required for an MSI machine installation. The portable ZIP contains the native executable and license. Extract both into a directory writable by the user.

NSIS, MSI and the portable package require an existing compatible WebView2 Runtime. They add zero bytes of bundled WebView2 and their installer configuration skips a runtime download. If WebView2 is missing, obtain the appropriate runtime from Microsoft before taking the machine offline. Standard calculations use the packaged frontend and 22 on-demand WASM engines. No model is included. [Microsoft WebView2 distribution](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) · [Tauri Windows bundles](https://v2.tauri.app/distribute/windows-installer/)

The Windows candidate has no production Authenticode certificate. Production deployment on machines enforcing Smart App Control needs a suitable trusted signature and a test under the target machine policy. [Microsoft signing guidance](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control)

The interactive NSIS language selector offers English, Brazilian Portuguese, Simplified Chinese, Hindi, Spanish, Arabic and French. The managed MSI candidate uses the en-US WiX interface. Its silent deployment path does not display those dialogs.

## Linux

On the tested distribution family, install the appropriate DEB through the package manager with `sudo apt install "./name.deb"`. Get the package ID using `dpkg-deb -f "./name.deb" Package` and uninstall that exact ID with `sudo apt remove PACKAGE_ID`. RPM-managed installations use the native package manager, for example `sudo dnf install "./name.rpm"` and `sudo dnf remove PACKAGE_ID`. Use only a distribution whose libraries satisfy the package's actual requirements. The target jobs build against Ubuntu 24.04 libraries, with GTK 3 and WebKitGTK 4.1. Desktop files integrate native installations with the application menu.

Make an AppImage executable with `chmod u+x "./name.AppImage"` and open it under a compatible desktop session. The running system still supplies kernel, graphics and display services. A host with compatible FUSE can mount the image; extraction mode has separate evidence. Replace an AppImage only after closing the application and verifying the replacement. For managed installations, update and remove packages through the original package manager. Flatpak would require its own manifest, runtime, portals, permissions and a distribution channel; it is outside the validated package set. [Tauri DEB](https://v2.tauri.app/distribute/debian/) · [RPM](https://v2.tauri.app/distribute/rpm/) · [AppImage](https://v2.tauri.app/distribute/appimage/)

## Apple and Android

Use the DMG for the matching Intel or Apple Silicon architecture. Open it, copy the application bundle to a permitted Applications folder, then eject the image. Export documents before replacing the app. Removing the application bundle leaves separately stored documents in place. These candidate builds select macOS 13 as their deployment floor. Ordinary downloaded distribution requires Developer ID signing, notarization and validation under Gatekeeper. The dedicated review build does not establish public distribution trust. A separate bundle per CPU preserves the smaller download; a combined universal binary requires another build and validation. [Apple Developer ID](https://developer.apple.com/help/account/certificates/create-developer-id-certificates) · [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

Android's build selects API 26 as its install floor. Review APKs use a development signing identity. Install a matching review APK on an authorized emulator with `adb install -r FILE.apk`. Android App Bundles are store inputs. Installing an app update requires the expected application ID, version progression and signing lineage. Removing a mobile application may delete its private storage; export documents first. On Apple mobile, the deployment floor is iOS/iPadOS 17. A simulator application is specific to the simulator ABI. An unsigned device IPA requires provisioning and an authorized signing identity before it can be installed on physical devices. Store installations receive executable updates through the store. Android and Apple mobile builds offer no persistent commercial API key store. [Android signing](https://developer.android.com/studio/publish/app-signing) · [Tauri App Store](https://v2.tauri.app/distribute/app-store/) · [Tauri Google Play](https://v2.tauri.app/distribute/google-play/)

## Building and verifying packages

On the Objective 07 review branch, a maintainer can run the complete hosted matrix with `gh workflow run ci.yml --ref codex/objective-07-distribution-updates -f distribution=true`. Regular pushes run verification. A manual candidate run archives review artifacts and their hashes, and attests the available artifacts using the GitHub workflow identity. It has no stable-release publishing step.

Use the Rust toolchain in `rust-toolchain.toml`, Node 24.19 and the project locks. From the repository root, install wasm-bindgen with `node scripts/install-wasm-bindgen.mjs`, run `node scripts/build-wasm.mjs`, then `npm ci --prefix apps/web --ignore-scripts` and `npm run build --prefix apps/web`. Install the locked bundler with `npm ci --prefix scripts/distribution --ignore-scripts`. The wasm-bindgen download helper verifies its pinned platform checksum. On build hosts without a pinned binary use the matching Cargo CLI or restore the same verified frontend produced by the workflow. Package a native target using a fresh output directory, for example:

```text
python scripts/distribution/package.py windows x86_64-pc-windows-msvc artifacts/windows-review
python3 scripts/distribution/package.py linux aarch64-unknown-linux-gnu artifacts/linux-review
python3 scripts/distribution/package.py macos x86_64-apple-darwin artifacts/macos-review
```

The project-local Windows toolchain is available by dot-sourcing `scripts/dev-env.ps1`. Windows requires the matching MSVC C++ tools. Linux requires the development libraries and package utilities listed in the workflow. macOS and iOS need Xcode, Android needs the SDK, NDK and a compatible JDK. Tauri may obtain packaging tools from its documented upstream sources. A build from an empty tool cache requires network access. Mobile review jobs generate native projects from the pinned Tauri templates and render icons from the shared DARS source. The build-only dependencies remain outside the distributed calculator. [Candidate workflow](../.github/workflows/distribution.yml) · [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/) · [Rust target support](https://doc.rust-lang.org/rustc/platform-support.html)
