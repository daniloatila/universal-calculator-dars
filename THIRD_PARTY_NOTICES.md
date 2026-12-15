# Third-party notices

[Português brasileiro](docs/pt-BR/third-party-notices.md) · [DARS license](LICENSE) · [Complete notice text](evidence/objective-08/security-audit/notices/NOTICES.txt) · [Machine-readable index](evidence/objective-08/security-audit/notices/inventory.json)

The DARS source in the [1.0.0 review build](https://github.com/daniloatila/universal-calculator-dars/tree/11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8) uses Apache-2.0. Third-party software retains its own copyrights and terms. The index maps every [CycloneDX component](evidence/objective-08/security-audit/components.cdx.json) to its role, declared terms when available, and applicable text or a documented gap. Search the text file for a package identifier or a `text_sha256` value. Names and copyright notices follow the upstream files.

## What ships and what helps build it

| Observation on Windows x64 | Scope |
| --- | --- |
| 8 project components | Six DARS Rust packages and two npm project roots. |
| 318 external Rust components on selected normal dependency paths | Union of the desktop and mobile graphs, CLI and Rust SDK on Windows, and the combined WASM feature graph. A target graph can include unused code removed during optimization. |
| 162 other locked Rust components | Includes build scripts, macros, tests, optional dependencies and targets outside the selected set. Generated output can still incorporate upstream material. |
| 4 npm packages associated with runtime code | React 19.3.1, React DOM 19.3.1, Scheduler 0.28.0 and Vite 8.3.8. The local bundle has characteristic strings for all four. Vite generates a preload helper. Its full toolchain is separate. |
| 28 other installed npm packages | Development, accessibility, testing, bundling and packaging tools. |
| 42 optional npm entries absent on this host | The index retains their declared license and the SBOM retains their integrity value. Collect local texts if supplying these tools for another environment. |

The local web build contains 22 WASM binaries, 69 JavaScript and 18 CSS files. No separate font file, CSS `@font-face` rule or CSS `url()` was found. The SVG, two PNGs and manifest match [the public inputs](apps/web/public/). The desktop PNG and ICO use [the project generator](scripts/generate-icons.mjs). The marker scan is an observation of this build. Reconcile each distributed archive independently.

## Source and exceptions

- The archive checks cover 480 Cargo packages by SHA-256 and 32 locally installed npm packages by the digest in the lockfile. The extractor keeps license, copyright and attribution files, including nested notices for OpenSSL, Unicode tables and tracing. It deduplicates plain text after normalizing line endings and whitespace. It retains raw digests alongside normalized text digests. The pinned Rust 1.100.0 standard library index appears as text, with repeated license blocks referenced by digest.
- Twenty-nine Rust packages use [supplementary files](evidence/objective-08/security-audit/notices/upstream.json) from the repository revisions named in their own Cargo archives. The index links the revisions. Upstream Git blob IDs are checked offline. The [objc2 license note](https://github.com/madsmtm/objc2/blob/7b1abfd750a2cacaea71d6a56ecfb83cb7de560b/LICENSE.md) describes the alternatives and flags uncertainty about generated Apple SDK bindings. Review the applicable SDK terms and copyright statements before Apple distribution.
- For each Rust package the `source` URL identifies the exact published source archive. Verify its SHA-256 against the SBOM. This includes the MPL-2.0 sources for cssparser, dtoa-short, option-ext and selectors on the selected normal paths. Both selectors packages carry the MPL header and reference the complete text supplied by cssparser. Preserve the source access information and any changes to covered files under the [Mozilla Public License 2.0](https://www.mozilla.org/en-US/MPL/2.0/). Retain combined terms, including both licenses for dpi and the Unicode terms for unicode-ident.
- The two GNU WinAPI import crates and Windows x64 bindings for Rolldown and the Tauri CLI do not include their own root license files. The cross-references point to the related parent projects for context. Confirm the exact terms before separately redistributing those tools or objects.
- The WebView2 bindings include loader libraries. The pack includes the [Microsoft.Web.WebView2 1.0.3800.47 notice](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3800.47/License) for the SDK specified by the [upstream generator](https://github.com/wravery/webview2-rs/blob/edc2caf886175ccaebe86078c9cfe1ae2a187328/crates/update-bindings/src/main.rs). The upstream version reference alone cannot establish binary identity. Match the actual loader and any separately supplied runtime to the platform terms. The application expects a compatible [WebView2 runtime](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) on the host.

## Before stable distribution

Include the project license, this document, the indexed notices and a durable source location with the relevant downloads and web deployment. Verify the actual packaged files, native libraries, installer payloads, generated mobile projects and platform-specific dependencies, including Gradle and Xcode inputs outside these two package ecosystems. Reconcile local modifications, SDK rights and missing attributions. This review prepared the notice files in the repository. It did not add them to existing builds or establish legal clearance.

## Reproduce

Use the [build setup](docs/en/build.md) and a populated local Windows cache for all targeted Cargo sources, both npm projects and the pinned Rust documentation. Build the release web assets first. Keep [the licensed upstream inputs](evidence/objective-08/security-audit/notices/upstream.json) available. On the audited checkout, run the following from PowerShell.

```powershell
. ./scripts/dev-env.ps1
python -X utf8 -B scripts/objective-08/notices.py --check
```

Use `--npm-cache PATH` for a different cache directory. The [extractor](scripts/objective-08/notices.py) uses locked offline Cargo trees, reads archives in memory and checks both generated files byte for byte. A different installed dependency subset or missing cache entry requires a separate inventory. Review the diff when regenerating without `--check`.

Check mode also accepts the two exact offline source changes in the [web correction](evidence/objective-08/updater/web-fix/README.md) at `a2722b8`. The package inventory and notice file matched byte for byte on this revision. To regenerate files under the package identity use `11c8cfc`.
