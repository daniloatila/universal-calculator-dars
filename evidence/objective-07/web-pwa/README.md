# Web distribution and PWA

[Português brasileiro](README.pt-BR.md)

## Run the synthetic demo

Open the development calculator with the finance example. Automation Studio displays a synthetic BRL 10,000 principal, two monthly rates and twelve periods. Select **Run** to compare the scenarios locally. **Save proof** exports the Calculation Proof. Opening the link only selects the bundled example. [Development demo](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance) · [Recipe](../../../apps/web/src/automation-examples/finance.json)

The standard entry point opens the navy Standard workspace. Browser installation uses the browser's install command on a secure origin. The installed app starts within its hosting directory and uses that directory as its identity. To remove it, use the browser's app management or uninstall command. Export open work before closing. Clearing site data also clears explicit preferences and prepared public assets. [Manifest](../../../apps/web/public/manifest.webmanifest) · [Manifest identity and scope](https://www.w3.org/TR/appmanifest/)

## Offline use and updating

The live development site served commit `50deaefb61cf`. Installed Chrome ran the synthetic finance workflow, calculated 21 × 2 = 42 and fetched 2 WASM engines from the project origin. The service worker matched CI. A separate test served the 114 published runtime files unchanged and passed all 9 Chrome lifecycle checks. The cold English Standard visit loaded one engine and 278,408 gzip bytes. [Publication](public-publish.json) · [Live browser](public-demo.json) · [Public screenshot](public-demo.png) · [Published bytes tested offline](published-artifact-chrome.json)

Open a workspace and run the operation you need while online. After preparation, its engine and assets are available offline. **Operations → Use cached assets only** restricts static fetches. Standard works after initial preparation. On the separate Windows-built distribution, the English cold visit used 22 distinct application requests and one WASM engine. Each current resource compressed separately with gzip totaled 278,432 bytes. This is a repeatable size estimate from the loopback server, excluding headers. The browser receipt also gives navigation and calculation timings for that run. [Chrome receipt](chrome.json)

**Operations → Check for updates** asks the current origin for an updated service worker when online. A worker stores one build generation and verifies response size and SHA-256 against its embedded inventory. It prepares the shell and the replacements for previously cached workspaces before serving the new generation. A partial rollout keeps the previous runnable build. When an update is ready, finish or export open work, close all DARS tabs and app windows, then reopen. An update never reloads another tab. The cache contains public application assets and an offline preference. Documents, expressions and proofs are absent from the cache. Browser storage eviction or clearing the site may require preparing assets again. The browser trusts its HTTPS origin and service-worker registration. These checks do not establish a separate publisher signing root. [Lifecycle](https://w3c.github.io/ServiceWorker/) · [Worker](../../../apps/web/offline-worker.js)

## Verification

| Browser and test environment | Observed checks |
| --- | --- |
| Installed Google Chrome 158.0.8127.108 | Fresh-profile PWA installation, launching the installed standalone window, Rust result 5 and successful removal. Two-generation offline recovery, export before closing, touch emulation and synthetic example also passed. [Receipt](chrome.json) |
| Installed Microsoft Edge 158.0.4370.45 | Installability diagnostics returned no errors. Update, offline, export, touch and demo checks passed. [Receipt](msedge.json) |
| Playwright Firefox 159.0 | Two open tabs received the update notice. The older tab retained its result and exported a proof. Reopening offline selected the new generation and restored the prepared finance workspace. [Receipt](firefox.json) |
| Playwright WebKit 27.2 | Cache recovery, offline finance, synthetic workflow and an emulated iPad-sized RTL touch viewport passed. [Receipt](webkit.json) |
| Apple Safari 27.2 on hosted Apple Silicon macOS 26.7.2 | Apple WebDriver pressed the visible keypad for 6 × 7 and read 42 from both the result text and the canonical DOM value. The screenshot contains the background and scrollbar. [Safari receipt](../macos/aarch64-apple-darwin.json) · [Screenshot assessment](../macos/safari-visual.json) |

The lifecycle test builds a marked prior generation with the actual bundler, deliberately serves incomplete new HTML, then completes the deployment. Both tabs keep the original version until closing. The browser audit observed zero external application origins during this loopback flow. The synthetic native-bridge test covers startup, authenticated-block UI, offline reopening, exports, saved-work confirmation, the seven locales and RTL. Actual native signatures and installation are covered separately. [Native UI receipt](native-ui.json) · [Native updater](../updater/) · [Screenshots of the demo](chrome-demo.png) and [RTL calculator](webkit-rtl.png)

The bundled Vite configuration resolves build targets Chrome 111, Edge 111, Firefox 114, Safari 16.4 and iOS 16.4. These are syntax targets. The measured browser versions are listed above. Standalone install UI, allowed storage and offline retention depend on the browser and platform. Mobile viewport emulation does not establish physical-device compatibility.

## Reproduction and hosting

1. Follow the locked Rust, WASM and web build in the distribution guide. Use HTTPS or loopback to enable service workers. Serve the full contents of `apps/web/dist` under a single directory with its trailing slash and correct WebAssembly MIME type. [Distribution guide](../../../docs/distribution.md)
2. From `apps/web`, run `node tests/distribution.mjs chrome` for installed Chrome or replace `chrome` with `msedge`, `chromium`, `firefox` or `webkit`. Playwright-managed engines require their corresponding browser builds. The optional second argument saves the JSON receipt. Temporary profiles and servers are isolated. [Browser harness](../../../apps/web/tests/distribution.mjs)
3. Run `node tests/distribution-native.mjs` with a Playwright Chromium build or set `DARS_BROWSER_CHANNEL=chrome` for installed Chrome. Run `npm test` to verify that started multi-step calculations drain while new work is paused. [Admission test](../../../apps/web/tests/update-policy.test.mts)
4. The candidate publisher matches the committed source to the authorized CI frontend artifact and checks its archive digest. It prepares the static `candidate/` tree on the `gh-pages` branch. Preview runs omit `--publish`. The repository Pages source is the root of that branch. The public demo and the native update release channel are separate. GitHub may retain connection logs for visits to its Pages service. [Candidate publisher](../../../scripts/distribution/publish-demo.py) · [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
