# Interface and accessibility review

[Português brasileiro](README.pt-BR.md) · [Evidence](audit.json) · [Language review](../internationalization/README.md)

Source `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8` passed 75 axe scans with zero reported violations. None of the 525 layout observations showed horizontal page overflow. Chrome 158.0.8127.109 ran the production web build on Windows.

## Scope and findings

The web candidate opens in dark navy, including when the browser requests light mode. An explicit preference still works. The previous narrow layout forced the module selector and lifecycle buttons into one row. The revised layout gives search its own row, preserves the native grouped picker and labels compact controls for assistive technology. The standard keypad fits in the tested [375 × 812 touch viewport](pt-BR-touch.png) and [1280 × 800 desktop viewport](en-standard-1280.png). [Arabic at 320 pixels](ar-standard-320.png) preserves the visual order of the keypad.

The initial checks exposed weak field boundaries and discrepancies between visible labels and accessible names on memory controls, the power and clear keys, history and notebook entries. A review of axe's inconclusive results also found generic spans with unsupported labels for missing chart values. The revised controls use localized verbs or icons. A history action has a separate result description, notebook actions expose their cell identifiers, and missing readings have a text alternative. [Graph Lab](graph-lab.png) uses different stroke patterns in the legend and plotted curves. The keyboard inspector exposes the coordinates of the selected point.

## Checks and interpretation

- The browser inspected all 25 modules in seven languages. Each of the 175 combinations ran at 1280 and 320 CSS pixels with default text and 640 CSS pixels with the root font doubled. In `surfaces`, each tuple contains viewport width, font percentage and horizontal page overflow in pixels. Individual data tables may scroll inside their containers.
- The axe matrix covers every English module and Standard in the six other languages at both endpoint widths, settings and workspace in five theme and operating system combinations, plus a calculation error, history and a two-series plot. The tested tags include WCAG levels A and AA through 2.2 as implemented in axe. Each scan lists inconclusive rules separately.
- Contrast uses relative sRGB luminance. The sampled color pairs include the background gradient endpoints, panels, fields, raised surfaces and keys. Error text uses its panel and display backgrounds. These checks complement the review of gradients and symbol-only controls that axe could not assess. The script also verifies the reduced-motion style and visible focus in forced colors.
- A keyboard journey checks the skip action, settings, Escape, Tab, Ctrl+K, search arrows, text composition, module termination and resumption, recovery from division by zero, history recall and chart point selection. The browser accessibility tree exposes the localized result as a polite live region. The touch journey enters a multiplication, checks 44-pixel minimum heights on the keypad and lifecycle controls and finds modules without Latin accents or exact spacing.

The review uses [WCAG 2.2](https://www.w3.org/TR/WCAG22/) as a reference, including [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [unobscured focus](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) and [minimum target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). The captured screens were inspected visually. Playwright supplied keyboard events, touch emulation and font enlargement. Native screen-reader speech, physical touch devices, full browser zoom and all interactive states still require separate verification. This review does not establish full WCAG conformance.

### Follow-up on inconclusive rules

The lowest sampled ratios were 10.69 for main text, 6.66 for secondary text, 6.80 for errors, 5.85 for focus rings and 3.06 for field borders. See the [light](theme-light-dark.png) and [OLED](theme-oled-light.png) samples. The 15 overlap flags came from the open settings panel and the two module controls underneath it in five theme combinations. Tab moved out of settings and closed the panel in the keyboard test. The remaining flags cover gradients and symbolic labels such as square root and chart arrows. Examples were checked visually and against accessible names. The receipt preserves all inconclusive counts, including repeated observations of the same control.

## Reproduce

Use the repository's installed web dependencies, generated Rust/WASM assets and a local Playwright browser. From the repository root, run `npm --prefix apps/web run build`, then `node scripts/objective-08/ux/audit.mjs`. This run used `DARS_BROWSER_CHANNEL=chrome` and an isolated Vite build in `artifacts/objective-08/ux/dist` selected with `--isolated`. The script starts and closes a loopback preview. It writes the receipts and screenshots under `artifacts/objective-08/ux`. The `--quick` option skips axe and writes a different receipt. Only a complete run supplies this evidence.

Run `node scripts/objective-08/ux/capture.mjs` with the same build options to reproduce the [ten desktop captures](screens.json) using the bundled examples and arithmetic regression cases. Files are written in `artifacts/objective-08/ux/screens`. The reviewed [English](../../../docs/images/objective-08/en/) and [Brazilian Portuguese](../../../docs/images/objective-08/pt-BR/) images preserve the browser output as captured at 1×.

[Short-screen tests](short-screen.md) cover scrolling and coordinate taps. The [web follow-up](../updater/web-fix/ux/README.md) repeated the interface audit after the registration correction.
