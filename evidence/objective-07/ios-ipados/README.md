# iPhone and iPad

The device and simulator archives use the same DARS bundle identifier, `io.github.daniloatila.dars`, and target iOS 17 or later. The simulator and the device use different platform binaries. [Build script](../../../scripts/distribution/ios.sh) · [Package inspection](signing-structure.py)

## Native app and Safari

The December 7 replay installed the original ARM64 simulator package from `c1685da` on iPhone 16e and iPad Air 11-inch (M3), both running the 26.2 simulator on Apple silicon. Both launched, displayed the dark blue calculator, terminated and uninstalled. Vision read Standard, Result, Expression and Decimal on both, and History on iPad. The native frame on each device is independent of its Safari screenshot. [Replay receipt](replay-47831802778/replay.json) · [iPhone app](replay-47831802778/iPhone-simulator.png) · [iPad app](replay-47831802778/iPad-simulator.png)

Safari 26.2 on each simulator loaded the production frontend from loopback. The original WebDriver element click left the input empty and the display at 0 on both. These captures establish that Safari displayed the page. [iPhone Safari](replay-47831802778/safari-iPhone.json) · [iPad Safari](replay-47831802778/safari-iPad.json) · [Apple WebDriver](https://developer.apple.com/documentation/webkit/testing-with-webdriver-in-safari)

## Signing, permissions and local documents

The device IPA contains an ARM64 iPhoneOS executable. The inspected original IPA has no Mach-O code signature and no embedded provisioning profile. The ARM64 simulator executable carries an ad hoc signature. Physical installation, OS trust, TestFlight and App Store distribution require separate signing and device or store evidence. [Original package inspection](signing-structure-46953742937.json) · [Apple distribution requirements](https://v2.tauri.app/distribute/app-store/)

The two original Info.plists declare both device families, no usage-description keys, no App Transport Security override, no registered document type and no enabled file sharing. The application restricts connections to its own origin via its content security policy. Users can select calculation-proof JSON through the web file input and export a proof via a local Blob download. The hosted simulator checks cover neither the system Files picker nor a round-trip through the share sheet. A hardware memory-pressure suspension, device data protection and storage eviction require separate tests. [Tauri configuration](../../../apps/desktop/tauri.conf.json) · [Import and export](../../../apps/web/src/calculation-proof-panel.tsx) · [Browser offline and RTL checks](../web-pwa/README.md)
