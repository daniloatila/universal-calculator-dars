# Universal Calculator (DARS) 1.0.0 · Candidate notes

[Português brasileiro](release-notes.pt-BR.md) · [Try the development demo](https://daniloatila.github.io/universal-calculator-dars/candidate/) · [Screenshots and quick start](../../../README.md)

**Draft for review.** Package source `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8`. The [web build](../updater/web-fix/README.md) uses `a2722b8`. There is no stable tag, store rollout or official update feed associated with this candidate.

## What to try

- Enter `1/3+1/6` in Standard and inspect the exact result. Open a saved proof and replay it. Compare a fixed-period investment with a scenario in a different time interval after normalizing rates.
- In Probability, the 90th percentile of a Bernoulli variable with success probability 0.1 is 0. The inverse uses the first value meeting the requested probability. Historical risk keeps the submitted decimal thresholds.
- Switch languages without changing numeric meaning. Use the keyboard to search the 25 workspaces. The default dark navy theme is retained. Long histories reuse unchanged rows.
- Import a notebook, formula or workflow with corrupt text. The app rejects invalid UTF-8. Previously loaded automation proofs retain replay checks and required migration steps.
- Use local Rust results through the CLI and SDKs. The shared 191-operation catalog has [separate client tests](../cli-sdk/README.md).

## Upgrade and limitations

Save documents and source data first. Keep original proofs alongside converted copies. Recompute before relying on an older result, especially near distribution boundaries. The signed Windows upgrade rehearsal used an isolated identity. Review packages are temporary and OS protections may reject them. Use the [platform record](../compatibility.md) to distinguish built, exercised and installed targets.

No AI is needed. Trained-model inference has not been demonstrated. Check the [release blockers](../release-blockers.json) before scheduling a stable release.

The first browser installation no longer announces a pending upgrade of itself. The next service worker reads the user's latest offline choice again before activation. See [web update validation](../updater/web-fix/README.md).
