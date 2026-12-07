# Standard memory and Windows performance

**Open debt.** The original target is under 100 MB of incremental physical RAM in basic mode. The pair uses the approved 0.6.2 and review 0.9.0 executables on the same physical device and WebView2 158.0.4370.61. The table uses MiB (1,048,576 bytes). The JSON retains bytes, sample counts and phase metadata for each run. [Original protocol](../objective-02/revision-02/memory-debt.md) · [Measured pair](windows/physical-benchmark.json)

| Idle median, MiB | 0.6.2 | 0.9.0 |
| --- | ---: | ---: |
| Tree private resident | 115.98 | 115.10 |
| Tree private commit | 256.54 | 255.66 |
| Summed process working sets | 410.29 | 409.50 |
| Sum of shareable resident bytes | 294.30 | 294.41 |
| System physical RAM in use, idle minus ambient | -74.08 | 59.19 |

In this run Standard displayed its first checked result after 820 ms and 764 ms. Median UI latency was 33.09 ms and 33.87 ms. Idle CPU usage was 0.91% and 1.22% of one logical CPU. Both application process trees exited completely.

Summing working sets can count the same shared page more than once. Private commit includes memory that can be paged out. Subtracting ambient from idle system RAM use also measures other applications and system cache activity. This pair covers startup, use, minimization, restore and close. Multi-hour retention, proof/intermediate growth and sustained worker cost remain open. [Benchmarks](benchmarks.json)

## Independent repetition

The three paired sessions used fresh profiles on the same computer. The first two runs used equivalent Windows product inputs. The third followed the serde_json security update. Session variation limits interpretation of small differences. [D8](windows/run-46948675318/physical-benchmark.json) · [C168](windows/run-46953742937/physical-benchmark.json) · [50deaef](windows/physical-benchmark.json) · [Git](provenance/windows-runtime-revisions.json)

| Run | Standard private resident | System physical RAM in use, idle minus ambient |
| --- | ---: | ---: |
| 1 · 0.6.2 | 114.46 MiB | 149.12 MiB |
| 1 · 0.9.0 | 114.21 MiB | 170.99 MiB |
| 2 · 0.6.2 | 115.61 MiB | 216.97 MiB |
| 2 · 0.9.0 | 117.33 MiB | 216.20 MiB |
| 3 · 0.6.2 | 115.98 MiB | -74.08 MiB |
| 3 · 0.9.0 | 115.10 MiB | 59.19 MiB |
