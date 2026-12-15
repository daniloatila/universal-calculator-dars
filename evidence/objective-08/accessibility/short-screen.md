# Touch input with limited visible height

[Português brasileiro](short-screen.pt-BR.md) · [Original web files](short-screen-original.json) · [Corrected web files](short-screen.json) · [Apple evidence](../compatibility.md)

In the [second Intel attempt](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49403785707/job/152066238957), the iPhone SE Safari test stopped at key 6. The Safari WebDriver check had already produced 42 using page handlers. Those two observations use separate tabs. A screenshot taken after calculation cannot locate a key in the other tab at the time of failure.

On Windows, the [runner](../../../scripts/objective-08/ux/short-screen.mjs) served the exact 114 runtime files for each revision on loopback. Chrome and Playwright WebKit used a mobile viewport at 2× pixel density. They tested 375 × 667, the same size with a conservative 88-pixel bottom margin, 375 × 548, 375 × 480, 320 × 460 and 667 × 303. The margin is a test condition. Neither engine simulates the real Safari toolbar here.

The original WebKit run showed a false update notice on five of six first visits. For the 375 × 667 viewport it put the center of key 6 at y = 870 CSS pixels, compared with 694 on the corrected visit. The key still requires scrolling at this height. Chrome scrolls using synthetic touch drags. WebKit scrolls by script. Both engines then check the center with `elementFromPoint`, require at least 44 CSS pixels of key height and tap the actual viewport coordinates without a locator click.

In all 12 corrected sessions the cold page showed no update prompt. Every session read back `6`, `6*` and `6*7` and confirmed both displayed and canonical `42`. No automatic scroll on tap was needed. These trials neither establish the cause of the Intel assertion nor certify touch on a physical iPhone.

From a checkout with both recorded Pages trees in Git, the project's browser dependencies and a Chrome installation, run the two commands below. The tree hashes are checked before serving. A Git checkout with a shallow history may need the published Pages commits first.

```sh
node scripts/objective-08/ux/short-screen.mjs --original
node scripts/objective-08/ux/short-screen.mjs
```

## Dedicated iPhone SE check

The [runner history](safari-attempts.json) separates a compiler error, simulator enumeration timeout and missing XCTest receipt. None yielded a verified touch outcome. The [dedicated collector](../../../scripts/objective-08/ux/safari-page.py) compares the Pages commit and 114 runtime hashes before serving those files in a disposable simulator. It records the button and viewport rectangles, uses smaller vertical drags, requires an accessible hit target and checks each intermediate expression before accepting 42. All recorded attempts are separate from the upgrade and native distribution runs.

The [first complete geometry record](safari-se-tip.json) identified the 6 key at x = 189, y = 691, width 81 and height 44 in a 375 × 667 point viewport. All eight readings were identical. The [captured frame](safari-se-tip.png) shows a Safari bookmarks tip over the lower part of the screen. In this run the gesture began near x = 45, y = 480, at the edge of the tip. The key was never reported as hittable. This identifies an obstruction in that trial. No equivalent failure frame was retained in the earlier native matrix, so it cannot prove a common cause.

The [next run](safari-se-readback.json) dismissed the bookmarks tip through its named close button and started the drags higher on the page. The top of key 6 moved from y = 691 to 491 points. XCTest tapped all four controls and found `6`, `6*`, `6*7` and `42` in the accessibility tree. The [last image](safari-se-readback.png) shows only the dark page background inside Safari. The test allowed an extra downward swipe if the answer was outside the hit area. This run did not log the branch or capture the screen before that decision. Accessible readback does not prove visible output in this frame.

## Timed repeat on the same web files

The first attempt stopped during accessibility initialization. The [simulator frame](safari-se-ax.png) shows the calculator and the Safari tip. No touch assertion ran. A [retry of the same verification commit](safari-se.json) on the Intel simulator with iOS 26.2 completed the four taps. The named close button dismissed the tip. After one drag the top of key 6 moved from y = 691 to y = 491. Another drag exposed Calculate.

| Observation | Result |
| --- | --- |
| [Before scrolling back](dars-readback.png) | The history shows `6*7` and `42`. The main result is above the viewport at y = −56. |
| [First frame after the downward swipe](dars-first.png) | The main result shows `42` at y = 344. |
| [Later sample](dars-settled.png) | The next capture started 4.90 seconds after the preceding capture ended. The display still shows `42`. The [last screenshot](safari-se.png) has the same hash. |

These are discrete observations. Capturing the first image took 4.76 seconds and changed the timing of the test. Neither the dark frame nor the earlier failed taps have a proven cause. This Safari test is distinct from the older native foreground incident and from physical device validation.

For a new run, use a disposable Intel runner with the same simulator model. The first command requires permission to dispatch the workflow. Once it finishes, replace `RUN` in the second command with its numeric ID while the artifact is available. The collector verifies the archive and each frame before saving local copies. The [attempt ledger](safari-attempts.json) and images remain available after artifact expiration.

```sh
gh workflow run ci.yml --ref codex/objective-08-global-audit -f ios_review_run=pages -f ios_intel=true
python -B scripts/objective-08/ux/record-safari-page.py RUN
```
