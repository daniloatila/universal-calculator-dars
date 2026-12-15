# Seven-language interface review

[Português brasileiro](README.pt-BR.md) · [Interface and accessibility](../accessibility/README.md)

Run `node scripts/objective-08/ux/audit.mjs` from the repository root after building the web app. The script compares the entire key set with English, verifies placeholder multiplicity, checks NFC, whitespace and replacement characters, and rejects directional embedding, override and isolate controls. It reports direction marks and unchanged multiword English phrases separately for review. See [catalogs.json](catalogs.json) for per-file hashes and counts.

## Editorial checks

The review compared the titles and categories of all 25 modules, search actions and status messages, failure recovery, and labels that share a translation despite different source terms. Each catalog now has localized search feedback, a clear action and a shortcut to the workspace. Module filtering ignores Latin accents and treats consecutive spaces and hyphens alike. It preserves combining marks in other scripts. No normalized search text reaches a calculator input.

| Locale | Review decision |
| --- | --- |
| English | Distinguish an empty result set from the active module retained in the native picker. |
| Brazilian Portuguese | Clarify graph zoom, extraordinary loan principal repayments and how to retry loading. Retain the name DARS Intelligence. |
| Simplified Chinese | Distinguish fees from expenses and net income from net gain. Use the module reload action for recovery. |
| Hindi | Distinguish loan repayments and undefined metrics from generic payments and a single undefined indicator. |
| Spanish | Distinguish extra principal repayments from generic extra payments and clarify the retry action. |
| Arabic | Distinguish the optimization objective from zoom and the minimum value from a lower bound. Retain one right-to-left mark before the year in the IBS/CBS label. |
| French | Distinguish sales revenue and clarify the retry action. |

The browser checks four module groups, 25 distinct options and a matching heading in every language. Arabic uses right-to-left layout. Expressions, the numeric keypad and mathematical output retain their original writing direction. These checks cover catalog structure and selected editorial decisions. They do not certify the entire text with native speakers. Cross-language numerical equivalence requires the separate calculation and Intelligence transition suites.

Each catalog has 1,927 keys and 29 placeholder occurrences. Visual review of the Portuguese graph in `f2cbb57` found the internal value `approximate` displayed in the result header. The key comparison cannot detect text emitted outside a catalog. Source `22526c6` introduced the same translated exactness labels as the proof. The [updated Portuguese graph](../../../docs/images/objective-08/pt-BR/graph-lab.png) displays “Aproximado”. The audit ran the example in all seven languages and checked the rendered text in each one.

## Decimal boundaries and UTF-8 imports

The [targeted browser checks](imports.json) ran against `11c8cfc` after adding 28 simulation labels and 11 probability labels per catalog. Simulation displayed every digit of the input threshold `0.100000000000000001` in all seven locales. This test checks how the interface reports an input. Simulated paths still use binary64. For event probabilities 0.6 and 0.5, the browser reported independence for intersection 0.3 and dependence for 0.300000000000000001 in every language. Each check compared the displayed verdict with the canonical result.

The file importer rejected six classes of malformed UTF-8 while preserving valid Unicode, a literal U+FFFD and an internal byte order mark. A leading UTF-8 byte order mark remains accepted. Chrome rejected corrupted JSON and then accepted a valid copy in five paths covering notebook documents, embedded formulas, Formula Studio, Automation Studio and Intelligence proposals. No request left the loopback server. No AI provider took part.

Earlier builds could detach the active proof from an automation after a rejected file. The new check opens a historical proof, attempts an invalid import and verifies that versions 1 and 2 still require explicit migration. A version 3 fixture with a changed result still triggers a replay mismatch. The last verified flow result remains available for export. An invalid Intelligence file preserves the previous proposal and proof while requiring a fresh validation before another run.

Run `node scripts/objective-08/ux/imports.mjs` from the root using Node 24 and the same production assets as the accessibility test. The `--unit` option runs only the decoder checks. The `--imports-only` option skips the simulation and probability checks. Neither reduced run supplies the complete receipt.
