# Windows update rehearsal

[Português brasileiro](README.pt-BR.md) · [34 scenarios](tests.json) · [Measured physical result](physical-upgrade.json) · [Build identity](physical-provenance.json)

The review used an isolated DARS application ID, an isolated user WebView profile and two per-user NSIS packages. The installed app and its PE metadata both reported 0.8.99 and then 0.9.0. The native review harness exercised the actual update policy, stream, disk journal and Windows process launcher with signatures from an ephemeral test root. The distributed application contained no review root. A second manager instance read the authenticated restriction while offline. At a post-journal cutpoint, the test damaged only its own staged copy. A new manager rejected that copy offline, reacquired authentic bytes, and launched the checked installer without network access. The package upgrade, uninstall and reinstall preserved all six local document fixtures, including a historical proof from before the dimensional fix, and the selected OLED preference. A synthetic Windows Credential Manager entry also survived the upgrade and was removed after verification.

The packaged app displayed 0.3 for 0.1 + 0.2 on all three launches. Recorded external application requests during these calculations were zero. All observed app and WebView child processes exited. The receipt contains eleven local Tauri status timings for each of the three release WebView launches. These IPC timings measure local status without a production root. The signed rehearsal fetched the manifest and 4.1 MiB package twice through loopback, including the recovery retry. It does not measure public GitHub latency.

The script closed the older application before starting the real NSIS installer. The distributed application reported that its production trust root was unavailable. The Rust rehearsal used the ephemeral root to authenticate the data and launch this installer. A real browser tested export with a simulated native restriction. Recovery restarted the manager after its install intent was saved. A power loss during NSIS and a system-wide network capture remain untested. [Method for each scenario](tests.json)

Build the isolated NSIS pair into an empty artifact folder and run the local review. The wrapper refuses an existing test registration and confines installation to a new Unicode path under the project. It uses no administrator privileges or production signing credential. The file manifest is public evidence; the private test keys exist only in the native test process.

~~~powershell
python scripts/distribution/package.py windows-test x86_64-pc-windows-msvc artifacts/objective-07/nsis-upgrade-pair
python scripts/distribution/updater-review-windows.py
cargo test --locked -p dars-desktop --lib updater::
~~~

![Installed DARS after signed update](updated-dars.png)
