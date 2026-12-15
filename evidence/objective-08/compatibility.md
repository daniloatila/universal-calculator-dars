# Platform compatibility and known limits

[Português brasileiro](compatibility.pt-BR.md) · [Collection method](platform-compatibility/distribution/README.md) · [Hosted attempts](platform-compatibility/hosted-attempts.json)

The review covers [DARS 1.0.0 at 11c8cfc](https://github.com/daniloatila/universal-calculator-dars/commit/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8). The development demo is the only public distribution channel observed here. No platform has a declaration of official support.

The matrix binds the native packages and their browser tests to `11c8cfc`. Its web publication row describes [the deployment at 98fe12f](https://github.com/daniloatila/universal-calculator-dars/commit/98fe12f61e3e1b2af279addbc57ca9404a3c7622). Further testing found an update notice on a first installation in WebKit and a missed offline preference when a replacement worker was already waiting. See the [web-only correction and final runtime inventory](updater/web-fix/README.md) for that later build. The record below preserves the packages, browser checks and deployments observed during the native review.

## Reading the results

Each row describes a target or channel. A single package may serve several targets. Building produces executable code. Packaging creates an archive or installer. Testing records an observed execution on the named environment. Installation, update and public distribution each require their own evidence. Temporary GitHub Actions artifacts are review inputs. A dash means the corresponding action was not demonstrated. Configured minimum versions have no independent coverage on the oldest supported OS.

The [machine-readable matrix](platform-compatibility/platform-matrix.json) identifies the environment, architecture, runtime, format, update owner and evidence behind each row. The [primary manifest](platform-compatibility/artifact-manifest.json) contains 21 distinct SHA-256 digests. None matched the 21 hosted digests of 0.9.1. All 19 subjects from the original successful producers were retained across the retry. The second workflow attestation covered all 21 files.

| Target | Built | Packaged | Tested | Installed | Updated | Distributed | Official support |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows x64 | Yes | Yes | Yes | Yes | Yes | — | — |
| Windows ARM64 | Yes | Yes | Yes | Yes | — | — | — |
| Linux x64 | Yes | Yes | Yes | Yes | — | — | — |
| Linux ARM64 | Yes | Yes | Yes | Yes | — | — | — |
| macOS Intel x64 | Yes | Yes | Yes | Yes | — | — | — |
| macOS Apple Silicon ARM64 | Yes | Yes | Yes | Yes | — | — | — |
| Android emulator | Yes | Yes | Yes | Yes | — | — | — |
| Android phone/tablet | Yes | Yes | — | — | — | — | — |
| iOS simulator | Yes | Yes | Yes | Yes | — | — | — |
| iOS device | Yes | Yes | — | — | — | — | — |
| iPadOS simulator | Yes | Yes | Yes | Yes | — | — | — |
| iPadOS device | Yes | Yes | — | — | — | — | — |
| Chrome | Yes | Yes | Yes | — | Yes | — | — |
| Edge | Yes | Yes | Yes | — | Yes | — | — |
| Playwright Firefox | Yes | Yes | Yes | — | Yes | — | — |
| Playwright WebKit | Yes | Yes | Yes | — | Yes | — | — |
| Safari macOS | Yes | Yes | Yes | — | — | — | — |
| Safari iPhone | Yes | Yes | Yes | — | — | — | — |
| Safari iPad | Yes | Yes | Yes | — | — | — | — |
| PWA | Yes | Yes | Yes | Yes | Yes | — | — |
| Mobile/tablet viewport | — | — | Yes | — | — | — | — |
| ChromeOS | — | — | — | — | — | — | — |
| Android mobile browser | — | — | — | — | — | — | — |
| Hybrid / tablet browser | — | — | — | — | — | — | — |
| Public web development demo | Yes | Yes | Yes | — | — | Yes | — |
| Row count | 21 | 21 | 19 | 10 | 6 | 1 | 0 |

## Physical Windows

The [isolated NSIS trial](updater/windows/physical-upgrade.json) used a separate product identity and temporary signing material. The physical x64 machine ran 0.9.1, installed 1.0.0 through the authenticated update path, removed it and reinstalled it. The same offline calculation `0.1 + 0.2 = 0.3` passed before the update, afterwards and following reinstallation. Each calculation made zero external requests. Six documents retained their hashes, including a notebook with a Unicode filename. The [installer provenance](updater/windows/physical-provenance.json) identifies the exact local inputs. These results apply to an isolated current-user installation. Production update roots and an OS-trusted publisher identity remain separate requirements.

The previous [Windows build incident](platform-compatibility/windows-build.json) occurred in the build script before application timing. The exit code was `0xc0000374 STATUS_HEAP_CORRUPTION`. The application log search covered event IDs 1000, 1001 and 1002 within three minutes of the estimated exit on either side. It found no related event. The repeated builds used three Cargo jobs and did not reproduce the failure. No dump was captured. The cause remains unknown.

The [separate Windows CI executable](integrated-audit/windows/hosted-executable.json) passed 17 historical checks on the [physical system](integrated-audit/windows/physical-regression.json), with all 25 workspaces observed. The run covered seven science and five financial modules offline. Its executable SHA-256 differs from the portable ZIP payload. That observation therefore supplies no launch claim for the ZIP.

The historical physical installer and the [hosted baseline](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) have different SHA-256 digests. The hosted workflow rebuilt the isolated 0.9.1 installer from the audited source `e7088da`. Its receipt keeps both digests so the two experiments can be checked independently.

## Hosted desktops

The Windows x64 and ARM64 runners installed the NSIS package in a Unicode path, checked its payload version, launched the process and removed it. The MSI lifecycle covered installation, repair and removal. Inspection of the portable ZIP confirmed the PE architecture and license. Launch from that ZIP remains unverified. The x64 runner observed a live WebView2 process without a debugging endpoint. The hosted update result covers the package transition. The physical experiment above supplies the interactive result.

Ubuntu x64 and ARM64 ran `6*7` through both a DEB installation and an extracted AppImage. The [independent replay](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49388606176) reused those files and the Android APK. Both Linux targets returned `42` in both formats. Fedora 44 containers on the hosted Ubuntu runners installed, verified and removed the RPMs. No graphical test of a standalone Fedora desktop was conducted.

Both macOS runners mounted the DMG read-only, copied the app, checked its identity and started the process. The separate bundle ZIP was inspected. Safari 27.2 on Apple Silicon used the visible keypad and matched `6*7` to the canonical result `42`. The old Mac Intel incident concerned the iOS simulator, a separate target.

The [primary workflow](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574) required a second attempt. GitHub recorded that it could not allocate an Apple Silicon runner for [the first macOS ARM64 job](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574/job/152001206805). [The replacement](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49385708574/job/152014919160) succeeded. The workflow ran attestation again. The [initial inventory](platform-compatibility/retained-attempt-1.json) preserves 19 individually attested subjects across eight successful archive producers. It binds them to the first execution, even where GitHub assigned new display IDs to inherited jobs.

### Linux installer size

The [byte inventory](platform-compatibility/appimage-size.json) uses decimal MB. The candidate goal is under 30 MB, excluding external runtimes. Both AppImages carry the runtime inside the delivered file and exceed that threshold. The DEBs and RPMs stay below it and require compatible system libraries.

| Delivered file or embedded member | x64 (MB) | ARM64 (MB) |
| --- | ---: | ---: |
| AppImage | 86.85 | 84.72 |
| DEB | 8.63 | 8.53 |
| RPM | 8.63 | 8.53 |
| DARS executable in AppImage, uncompressed | 26.51 | 26.05 |
| DARS executable, reported packed size | 7.53 | 7.39 |
| WebKitGTK, reported packed size | 31.16 | 30.53 |
| JavaScriptCoreGTK, reported packed size | 9.94 | 9.29 |
| ICU data, reported packed size | 11.15 | 11.17 |
| GTK 3, reported packed size | 2.76 | 2.73 |

7-Zip 26.02 read the SquashFS/Zstandard directory of each attested file. It reported a WebKitGTK member larger than the threshold in each image. The embedded DARS executable includes its application assets. It has a different hash from the executable extracted in memory from the corresponding DEB. The filesystem can reuse blocks and remove duplicates, so per-member packed sizes cannot be added or subtracted to predict another package's size. No package was modified. For a smaller transfer on a compatible host, the exercised package-manager paths are the DEB and RPM.

## Browsers and offline operation

[Chrome](updater/web-pwa/chrome.json), [Edge](updater/web-pwa/msedge.json), [Playwright Firefox](updater/web-pwa/firefox.json) and [Playwright WebKit](updater/web-pwa/webkit.json) exercised the static candidate on Windows. The receipts bind each test to the same 114 runtime files. They cover an incomplete update, two open tabs, export of a proof, offline reuse of a visited financial engine and an Arabic touch viewport. Chrome also installed, launched and removed the PWA in an isolated profile. The [same-version transition](updater/web-pwa/cache-transition.json) switched from the earlier 1.0.0 worker to the rebuilt worker on loopback. Offline coverage applies to the shell and exercised resources.

The [published tree](updater/web-pwa/public-publish.json) at [98fe12f](https://github.com/daniloatila/universal-calculator-dars/commit/98fe12f61e3e1b2af279addbc57ca9404a3c7622) matched the hosted runtime byte for byte. A [live Chrome probe](updater/web-pwa/public-demo.json) completed a synthetic finance example and returned `42` for `21*2` at the [development demo](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance). This observation reflects the captured deployment. A later deployment can change the live URL.

The [import checks](internationalization/imports.json) cover five paths with valid and corrupted UTF-8. The [interface review](accessibility/README.md) covers keyboard navigation, touch emulation, module suspension and resumption, and the graph inspector. Desktop WebKit runs and mobile viewports have different coverage from Apple Safari and physical touchscreens.

## Android emulator

The x86_64 emulator ran API 35 and Android System WebView 124. It installed the APK, returned `42` for `6*7`, opened and dismissed the keyboard, restored the content area, switched to the home screen, resumed and uninstalled. Sampled status and navigation bar contrast ratios were 18.38 and 15.68. Inspection found ARM64 and x86_64 payloads in both the APK and the AAB. Both carried the same Android Debug certificate. The APK passed v2 signature verification. The AAB content verified with a self-signed certificate warning.

## Historical Intel simulator incident

The [initial Intel trial](../objective-07/revision-01/ios-ipados/intel-supplement/initial.json) returned the iPhone SE to the foreground with the same process identifier. Vision detected zero calculator labels. All 2,304 RGB samples in the central 80% of the retained frame matched a single color. The [second trial](../objective-07/revision-01/distribution/replays/49317655121/ios-ipados/observation.json) used the same simulator archive and web files. It produced four labels and 44 sampled colors. The iPad showed five labels and 29 sampled colors in both runs. The initial fault remains unexplained. A live process alone cannot prove that its view rendered successfully.

### Apple Silicon observations for 11c8cfc

The [initial iOS check](platform-compatibility/ios-ipados/ios-ipados.json) and [independent replay](platform-compatibility/distribution/replays/49390925350/ios-ipados/observation.json) used the iPhone 16e and iPad Air 11-inch (M3) simulators on iOS 26.2. Each switched to Settings for 3, 1 and 8 seconds, then returned to the app. The same process remained alive and Vision detected calculator controls in the first observed frame after all 12 returns. The replay also exercised native and Safari keypad taps on both simulators. All four sequences read back `6`, `6*`, `6*7` and the final accessible result `42`. A frame is sampled after a delay. This test cannot exclude shorter visual interruptions.

Safari returned `42` by activating the visible buttons through the DOM on both devices during the initial run. A separate WebDriver touch action timed out at key 6 in both sessions. During the replay the Safari driver could not create either session. The four successful tap sequences above used XCUITest, which ran independently of those WebDriver sessions.

### Intel observations for 11c8cfc

The [supplemental Intel build](platform-compatibility/intel/artifact-manifest.json) contributes three verified subjects. They cover the x86_64 simulator app, an unsigned ARM64 device IPA and a separate web archive. The [architecture comparison](platform-compatibility/apple-simulators.json) found different archive hashes but identical deployed runtime files. The [package comparison](platform-compatibility/reconciliation.json) keeps these subjects separate from the 21 primary packages.

On [the first run](platform-compatibility/intel/ios-ipados/ios-ipados.json), the iPhone SE and iPad from the historical test returned with their processes intact on all six trials. The iPhone frame had four recognized labels and 70 sampled colors. The iPad had six labels and 29 colors. The [resume measurements](platform-compatibility/apple-resume.json) place the first iPhone observations at 45.20, 49.34 and 10.33 seconds after foregrounding. The timings include delays on the hosted simulator and the cost of obtaining the screenshot. They cannot isolate application latency or rule out a prior transient blank screen. Earlier frames in each trial have hashes and OCR observations. Only the last frame per device is available for independent pixel inspection.

The initial Safari driver could not create an iPhone session. The initial iPad session and both sessions of the second replay attempt returned `42` by DOM activation. Their WebDriver touch checks all timed out at key 6. The [per-device observations](platform-compatibility/apple-simulators.json) separate the DOM result, WebDriver input and XCUITest.

The [first replay attempt](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152060387994) timed out while requesting the artifact list from GitHub. The job stopped before downloading the app. It therefore provided no evidence of simulator behavior.

The [second Intel replay attempt](platform-compatibility/intel/distribution/replays/49403785707/attempt-2.json) retained [seven screenshots and a receipt](platform-compatibility/intel/distribution/replays/49403785707/ios-ipados/observation.json). Both devices preserved their processes and showed calculator labels on each of three returns. Together with the initial observations, this brought the Intel total to 12 verified returns and the combined total to 24 across both architectures.

The [job](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152066238957) succeeded overall, but the iPhone test suite recorded Xcode exit 65. The [test assertion](../../scripts/distribution/ios-xcui/Tests/CalculatorTouchTests.swift#L33) reported that the 6 key was not tappable in Safari. The iPhone native app and both iPad surfaces confirmed the XCUITest sequence. Combined with the four Apple Silicon results, that gives seven of eight surface checks in the first completed replays. The [Safari iPhone frame](platform-compatibility/intel/distribution/replays/49403785707/ios-ipados/safari-iPhone.png) shows `6*7` and `42` after DOM activation. The row containing 6 is dimmed at the lower edge in that image. The frame does not show the exact instant of the failed tap. No Safari XCUITest screenshot for this iPhone was retained in the second attempt.

The [third Intel attempt](platform-compatibility/intel/distribution/replays/49403785707/attempt-3.json) used the same simulator and frontend archives. Its [job](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152101448811) also succeeded overall, with the same Xcode exit 65 and failed assertion for key 6 in iPhone Safari. The [receipt](platform-compatibility/intel/distribution/replays/49403785707/attempt-3/ios-ipados/observation.json) and [Safari frame](platform-compatibility/intel/distribution/replays/49403785707/attempt-3/ios-ipados/safari-iPhone.png) show a separate DOM calculation of `42`. Both WebDriver touch attempts timed out on 6. XCUITest again confirmed the iPhone native app and both iPad surfaces. Across the two architectures seven of eight distinct device and application combinations have a verified tap sequence. The Intel iPhone SE Safari gap recurred in both completed replays. All six additional foreground returns kept their processes and showed labels in the first sampled frame, bringing the total for `11c8cfc` to 30 of 30.

The [short-screen check](accessibility/short-screen.md) tested six viewport conditions in two Windows browsers on each web revision. The Safari DOM activation and XCUITest ran in separate tabs. The local check found an erroneous update notice on five of six first visits in WebKit on `11c8cfc`. The corrected build `a2722b8` had no such prompt in 12 fresh sessions. At 375 × 667 the keypad still required scrolling. This observation does not establish why the hosted Intel tap failed.

The [dedicated Intel Safari retry](accessibility/safari-se.json) on the corrected site completed all taps and showed 42 in the history and in [two](accessibility/dars-first.png) [display frames](accessibility/dars-settled.png). A separate successful readback had a [dark final frame](accessibility/safari-se-readback.png). Its cause remains open. These runs do not change the original package matrix.

## Physical devices and signing

No physical Android, iPhone, iPad, Chromebook or hybrid tablet was available for this review. Android emulator results cover the test APK. Store delivery of an AAB and physical device installation remain unverified. Apple simulator results cover a simulator bundle. A device IPA requires an appropriate identity and provisioning. Device testing, signing, store approvals, notarization and verification of production update keys have distinct owners and evidence requirements. A checksum identifies bytes. A verified build attestation links the bytes to their producer. Only the corresponding signer and operating system checks can establish native publisher trust.
