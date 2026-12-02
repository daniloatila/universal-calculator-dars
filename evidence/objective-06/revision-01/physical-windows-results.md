# Physical Windows results

[Português brasileiro](physical-windows-results.pt-BR.md)

The verified x64 executable from run `46886042025` opened and calculated on the physical Windows machine. Both versions used WebView2 158.0.4370.45. [Package identity](windows-artifact.json) · [Method](windows-method.md)

| Metric | 0.6.0 | 0.6.1 |
| --- | ---: | ---: |
| Startup to verified Standard result (ms) | 548.3 | 551.5 |
| Median of 12 recalculations (ms) | 48.45 | 45.81 |
| First notebook execution (ms) | 833.1 | 849.0 |
| Selective recalculation after rate edit (ms) | 830.6 | 845.6 |
| Financial automation execution (ms) | 221.3 | 217.1 |
| Exported flow proof (bytes) | 14052 | 44891 |
| Accumulated bytes charged to the flow budget | 53560 | 257981 |
| Windows executable (bytes) | 25769984 | 25963008 |
| Review ZIP (bytes) | 8337420 | 8381929 |
| Peak concurrent workers during the paired productivity checks | 2 | 2 |
| Idle CPU (% of one logical processor) | 0.31 | 0.00 |
| Private resident memory at idle (MiB) | 112.2 | 117.8 |
| Private commit at idle (MiB) | 253.2 | 260.7 |
| Total working set at idle (MiB) | 389.3 | 394.8 |
| Machine-wide physical use, idle minus ambient (MiB) | 115.3 | 178.6 |
| Processes left after exit | 0 | 0 |

The reviewed application passed the 17 historical Windows checks, five offline finance fixtures and seven science/data workspaces. It reproduced the historical finance comparison. The packaged application registered 25 modules and matched all 22 computational WASM hashes by reading their packaged contents. The three productivity workspaces and disabled Intelligence mode completed their local cases. The native broker also completed the explicitly approved numeric loopback fixture cases. [Historical test](windows-regression.json) · [Candidate](windows-candidate.json) · [Native broker](windows-intelligence-native.json)

The table reports median process-tree samples. Working sets include shared pages. Private commit can include nonresident pages. Machine-wide differences also reflect unrelated activity, and the run includes instrumentation. These measurements leave the target below 100 MB of incremental physical RAM open. No separate AI model server was started. [Phase data in bytes](physical-windows-comparison.json)
