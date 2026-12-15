# When DARS checks for updates

[Português brasileiro](update-scheduling.pt-BR.md) · [Scheduler constants](../../../apps/web/src/update-schedule.ts) · [Native transport](../../../apps/desktop/src/updater/transport.rs)

An installed native session starts offline. Startup immediately reads the local signed update journal. Turning off **Offline mode** in Operations authorizes this session to check the configured channel. A compatible NSIS installation with a provisioned root checks automatically. Restarting the application requires fresh permission for network access. A portable copy, an externally managed package or an unprovisioned channel reports its local status.

| Event | Expected action |
| --- | --- |
| First online grant | Start one asynchronous check when the transport is available. |
| Online session in use | Check every four hours after success. This bounds background traffic to about six scheduled checks per uninterrupted day. |
| Returning to a visible window | Refresh the local lock immediately. An online check is eligible after 15 minutes since the last one. |
| Connection restored with permission | Consult the schedule. A 60-second minimum between attempts prevents bursts on a flapping connection. |
| Temporary failure | Retry after 1, 2, 4, 8, 16, 32 and then at most 60 minutes. The native transport also bounds connect, read and total request times to 8, 15 and 120 seconds. |
| Manual check during another check | Share the active operation. An automatic check cannot initiate an installation. |
| Offline selected during a check | Revoke the process permit, signal cancellation and drain the active transfer. The next grant receives a new permit. |
| Another running instance verifies a mandatory update | Refresh local status on focus and at 20-second intervals while the application can run. Status reads do not open network connections. |

The native policy verifies the delegation, release, target, size and SHA-256 before persisting a mandatory minimum. The frontend stops admitting new calculations when it learns of the authenticated minimum. Work admitted before the change may finish, and the user can still export the result. Installation requires an explicit action. A cached installer can be installed offline under the signed policy while its metadata is valid. The stock development candidate has no official roots. The acceptance rehearsal uses separate ephemeral keys and a controlled feed. [Trust provisioning](../security.md)

A successful check may retain an installation warning. A network error can also coexist with a verified block. DARS treats these independently, using elapsed time for the check interval and a wall clock for verification of signed expiry dates. See [the scheduler scenarios](web/scheduler.json) and the [HTTP 503 exercise](web/periodic.json).
