  East Dubuque Nitrogen Fertilizers: MaxGateway status, Wed 9 Dec 2026

  Status: partial outage. 4 of 21 wireless sensors reporting. The other 17 have sent no tank data since early Sun 6 Dec (about 3:45 AM CT).
  Their gateway (SB6/Lab) is back online, and we changed its software on 9 Dec. We are waiting to see whether the 17 sensors come back.

  Impact
  - 17 sensors show "Missed Readings" on the Airgas dashboard. All 17 stopped within 5 minutes of each other on Sunday morning, which is the
    same pattern as the 17–18 Nov and 29 Nov outages.
  - 4 sensors are reporting normally through the Inlet #1 gateway: 75:9D:7A, plus the 3 that had been silent since 30 Sep (75:9C:3E, 75:9C:4B,
    75:9D:F3), which came back on 7 Dec.
  - Other Dubuque-area customers are reporting normally, so this is limited to this site.

  Gateways

  ┌────────────────────────────┬───────────┬──────────────┬─────────┬───────────────────────────────────────────────────────────────────────┐
  │            Unit            │ Location  │     SIM      │ Sensors │                              Status, 9 Dec                            │
  ├────────────────────────────┼───────────┼──────────────┼─────────┼───────────────────────────────────────────────────────────────────────┤
  │ 00:10:ec:02:22:41          │ SB6/Lab   │ 525-330-0151 │ 17      │ Stopped forwarding early 6 Dec. Back online since 8 Dec, 3:32 PM CT,  │
  │ (old unit)                 │           │              │         │ but sent nothing until we texted it on 9 Dec. Software changed back   │
  │                            │           │              │         │ to the earlier version (1.2.0-4) on 9 Dec, 8:34 AM CT.                │
  ├────────────────────────────┼───────────┼──────────────┼─────────┼───────────────────────────────────────────────────────────────────────┤
  │ 00:10:ec:02:22:5b          │ Inlet #1  │ 544-523-5894 │ 4       │ Working. Reporting to our server every 6 hours, last at 9 Dec,        │
  │                            │           │              │         │ 12:00 AM CT. Signal good (80%). One unbroken AT&T session since 1 Dec.│
  ├────────────────────────────┼───────────┼──────────────┼─────────┼───────────────────────────────────────────────────────────────────────┤
  │ 00:10:ec:02:21:f0          │ not       │ 577-612-0327 │ 0       │ No sensors assigned to it. No signal reports since 21 Nov. Software   │
  │ (replacement)              │ listed    │              │         │ rolled back to an older version (1.1.7-r19) on 8 Dec; not yet         │
  │                            │           │              │         │ confirmed it restarted cleanly.                                       │
  └────────────────────────────┴───────────┴──────────────┴─────────┴───────────────────────────────────────────────────────────────────────┘

  What happened since 30 Nov
  - 1 Dec: antenna raised above the building line and re-oriented; gateways power-cycled. Sensors were reporting again by 2 Dec, 5:52 AM.
  - 2 Dec: SB6/Lab gateway updated to a new software version (1.2.1-3) meant to fix the drop-outs.
  - 6 Dec, about 3:45 AM CT: the 17 sensors on SB6/Lab stopped, about 4 days after that update.
  - 7 Dec, about 2:15 PM CT: on-site check. All sensors solid, gateway status light green (not flashing). Site power-cycled the gateway.
  - 8 Dec: replacement gateway (21:F0) rolled back to an older software version.
  - 9 Dec: SB6/Lab answered our text, and we changed its software back to the version Inlet #1 runs (1.2.0-4).

  What we know
  - The cause is the SB6/Lab gateway, not the cellular link or the sensors. While it was failing it stayed powered and kept connecting to AT&T
    (many short sessions, about 20 MB/day of data), but nothing it sent reached our server. The sensors and the mesh radio looked healthy on site.
  - The new software (1.2.1-3) did not fix it: the outage came back 4 days after the update.
  - Inlet #1 kept working through every outage, on the earlier software (1.2.0-4).
  - The gateway's logs from 6 Dec were lost: this unit keeps its logs in memory, so the 7 Dec power cycle erased them.
  - On our test bench, a gateway on 1.2.1-3 rebooted itself around 3:30 AM, and that turned out to be its own watchdog. A bench test of how
    1.2.1-3 handles a total loss of cellular signal started on 9 Dec.

  Next steps
  1. Remote: check the dashboard for the 17 sensors now that SB6/Lab is on 1.2.0-4.
  2. Remote: watch SB6/Lab's 12:02 AM upload on 10 Dec and its signal reports, to confirm it is sending on its own without being texted.
  3. Remote: move SB6/Lab's logs to permanent storage so that, if it fails again, the logs survive the power cycle.
  4. On site, only if the 17 haven't returned by 10 Dec: check SB6/Lab's status light, power-cycle it, and tell us the time.

  Contact: [name / phone]
