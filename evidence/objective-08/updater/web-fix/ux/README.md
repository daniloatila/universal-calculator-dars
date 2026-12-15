# Interface check after the web update fix

[Português brasileiro](README.pt-BR.md) · [Web fix](../README.md) · [Runtime inventory](binding.json)

Windows 11 and Chrome 158.0.8127.109 ran the tests through Playwright 1.65.1 on a loopback server. The [preflight](../pages-preflight.json) identifies [build a2722b8](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49416426242). The test read all 114 files, including 22 WASM modules, before and after execution. Both inventories and the isolated copy matched SHA-256 `b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1`. This review concerns the web interface. The [updater review](../README.md) covers the first installation and update notice. Native packages remain at `11c8cfc`.

- The [audit](audit.json) found no axe violations in 75 scans. It retained 75 inconclusive color contrast observations and 29 inconclusive label and name comparisons. These repeated observations still require human judgment. The 25 modules in seven languages had no page overflow in 525 layout checks. All 15 interaction and display checks passed, including navigation by keyboard, a touch calculation, dark navy on first open, reduced motion and forced colors. See the [method and limits](../../../accessibility/README.md).
- The [seven catalogs](catalogs.json) have 1,927 keys and 29 placeholders each. The [import and decimal checks](imports.json) covered five import routes, five cases of preserving prior work after invalid input, seven localized simulation thresholds and fourteen probability decisions. No external requests occurred during these import checks. See the [language review](../../../internationalization/README.md).
- The [comparison](comparison.json) found identical audit, import and catalog results after excluding the two build identifiers. The [ten new desktop captures](screens/manifest.json) have the same dimensions as the [earlier captures](../../../accessibility/screens.json). Four PNG files were byte-identical. For the other six, decoding both images in Chrome and comparing all RGBA pixels at their original dimensions yielded a maximum absolute difference of 1 on a scale of 0 to 255. See [Graph Lab in Portuguese](screens/pt-BR/graph-lab.png) and [Data Lab in English](screens/en/data-lab.png).

## Reproduce

Use Node 24, the repository's web dependencies and an installed Playwright browser. From the repository root, set `$runtime` to the extracted tree in the preflight inventory. Exclude the Pages marker `.nojekyll`. The scripts use the production files directly and write only to `artifacts/objective-08/ux/web-fix`. The comparison reads the original receipts and screenshots separately. Browsers, fonts and graphics stacks can affect exact pixel values.

```powershell
$env:DARS_BROWSER_CHANNEL = 'chrome'
node scripts/objective-08/ux/web-tree.mjs $runtime a2722b8a5c0390441436f0a4c7748c14be114ad3 b84ac50030317987695ff37e8aa7d8f3c49a4aa1a071c1bfdead146b47faeec1
node scripts/objective-08/ux/compare-web.mjs
```
